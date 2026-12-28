"""Data center cooling load

Gives the hourly power usage effectiveness (PUE) of a data center facility
from its cooling type, peak PUE, operator class, and the hourly weather of
its county, as designed in `DESIGN.md` (#8). `datacenters.datacenters.Datacenters`
uses it to split the load of each county into IT load plus fixed overhead
(`elec_baseload_MW`) and weather-dependent cooling (`elec_cooling_MW`).

For IT load $I(t)$, the facility load is $I(t)\\,\\mathrm{PUE}(t)$ with

$$\\mathrm{PUE}(t) = 1 + f + c(t), \\qquad
c(t) = c_{\\min} + (c_{\\mathrm{peak}} - c_{\\min})\\,
\\mathrm{clip}\\!\\left(\\frac{x(t) - x_{\\mathrm{free}}}
{x_{\\mathrm{design}} - x_{\\mathrm{free}}},\\,0,\\,1\\right),$$

where $f$ is the fixed non-cooling overhead and $c_{\\min}$ the minimum
cooling overhead of the operator class (`OVERHEAD_PU`, `COOLING_MIN_PU`),
$c_{\\mathrm{peak}} = \\mathrm{PUE}_{\\mathrm{peak}} - 1 - f$, $x(t)$ is the
driver of the cooling type (dry-bulb or Stull wet-bulb temperature),
$x_{\\mathrm{free}}$ its free-cooling limit (`COOLING_TYPES`), and
$x_{\\mathrm{design}}$ the 99.6th percentile of the driver over the design
weather (`DESIGN_PERCENTILE`).

Examples
--------

Get the wet-bulb temperature at 95 °F and 40% relative humidity using the
command

    from datacenters.cooling import wetbulb_degF
    print(round(float(wetbulb_degF(95,40)),1))

which outputs

    76.1

Get the hourly PUE of an evaporative (cooling tower) facility of an
"other" operator with a peak PUE of 1.4 in Shelby County TN, with the
2018 reference weather placed on the 2028 calendar, using the command

    from datacenters.cooling import Cooling
    data = Cooling("TN","Shelby",2028,weather="reference",
        cooling="water_chiller",peak_pue=1.4,operator="other")
    print(data.describe().loc[["min","mean","max"]].round(3))

which outputs

          driver_degF    pue  cooling_pu  overhead_pu
    min         1.300  1.080       0.020         0.06
    mean       55.982  1.208       0.148         0.06
    max        92.100  1.400       0.340         0.06

(8,784 rows: 2028 is a leap year, so February 29 takes February 28's
weather.) The highest wet-bulb hour comes from a reference weather record
of 100.4 °F at 72% humidity; reference humidity also exceeds 100% in
one hour, which Stull's fit clips to 99%.

Caveats
-------

  - The model is piecewise linear in one weather driver per facility; it
    does not simulate chillers, towers, fans, or controls. The parameters
    other than peak PUE are assumptions with the sources given in
    `OVERHEAD_PU`, `COOLING_MIN_PU`, and `COOLING_TYPES`.

  - The design condition comes from the weather used, or from the default
    NSRDB year when the caller supplies weather (`DESIGN.md` decisions 7
    and 7b), not from an ASHRAE design-day table.

  - Weather is that of one point per county (see `eudoxys/weather`).

References
----------

  - Stull, R. (2011), "Wet-Bulb Temperature from Relative Humidity and Air
    Temperature", J. Appl. Meteor. Climatol. 50, 2267-2269.

  - Coles, H., et al., "Hot" for Warm Water Cooling, LBNL-5128E
    (approach temperatures of liquid-cooling heat rejection).

  - Shehabi, A., et al. (2024), 2024 United States Data Center Energy
    Usage Report, LBNL-2001637 (cooling system types, Table 4.2).

  - ASHRAE 90.1 water-economizer limits (50 °F dry bulb, 45 °F wet bulb).

  - Epoch AI, 'AI data centers', methodology (peak PUE defaults).
"""

import os
import logging

import numpy as np
import pandas as pd

from weather import Weather

_logger = logging.getLogger(__file__)

COOLING_TYPES = {
    "crac": ("dry",None),
    "air_chiller": ("dry",50.0),
    "water_chiller": ("wet",45.0),
    "airside": ("dry",50.0),
    "airside_adiabatic": ("wet",45.0),
    "waterside": ("wet",45.0),
    "dry_cooler": ("dry",50.0),
    "dry_cooler_adiabatic": ("wet",45.0),
    "liquid_dry_cooler": ("dry",103.0),
    "liquid_waterside": ("wet",103.0),
    }
"""Cooling types: driver (`"dry"` dry-bulb or `"wet"` wet-bulb temperature)
and free-cooling limit in °F (`None`: no economizer, so cooling rises from
the lowest hour of the design weather). The types are the nine systems of
LBNL 2024 Table 4.2 (`crac` is direct expansion). Conventional limits are
the ASHRAE 90.1 water-economizer condition (50 °F dry bulb, 45 °F wet
bulb). The liquid limits are the ASHRAE W45 facility water limit (113 °F)
minus the LBNL-5128E approaches: dry cooler 10 °F, or cooling tower 7 °F
plus plate heat exchanger 3 °F."""

HYPERSCALERS = ("Amazon","Apple","Google","Meta","Microsoft","Oracle")
"""Owners treated as hyperscalers (an owner naming one of them, e.g.
`QTS / Meta`, counts); all other owners are `other` (`DESIGN.md` decisions
14 and 14b)"""

PEAK_PUE = {"hyperscaler":1.2,"other":1.4}
"""Default peak PUE by operator class, Epoch AI's defaults, used where the
inventory has no total facility power"""

OVERHEAD_PU = {"hyperscaler":0.03,"other":0.06}
"""Fixed non-cooling overhead $f$ per unit IT load (an assumption):
medium- and low-voltage distribution losses of 2-3% for hyperscalers, plus
online UPS losses of 2-4% at mid-range for others (AI data center power
review, arXiv 2610.09060; LBNL 2024 UPS efficiency 90-99%)"""

COOLING_MIN_PU = {"hyperscaler":0.01,"other":0.02}
"""Minimum cooling overhead $c_{\\min}$ per unit IT load (an assumption):
for hyperscalers, bounded by Google's Central Ohio trailing-twelve-month
PUE of 1.04-1.06 ($f + c_{\\min} \\le 0.04$); for others, twice that, with
no direct source"""

DESIGN_PERCENTILE = 99.6
"""Percentile of the driver over the design weather taken as the design
condition (an assumption, after the ASHRAE 99.6% design values)"""

NSRDB_LATEST_YEAR = 2024
"""Latest year of NSRDB actual weather (as of 2026-12-21), used by default
for load years with no actual weather (`DESIGN.md` decision 1b); update
when the NSRDB adds a year"""

WEATHER_COLUMNS = ["temperature_degF","humidity_pc"]
"""Weather columns used, as in `eudoxys/weather`"""

def operator_class(owner:str) -> str:
    """Get the operator class of an owner

    Arguments
    ---------

      - `owner`: inventory `Owner`, e.g., `"QTS / Meta"`

    Returns
    -------

      - `str`: `"hyperscaler"` if the owner names one of `HYPERSCALERS`,
        otherwise `"other"`
    """
    names = [x.strip().split(" (")[0] for x in str(owner).split("/")]
    return "hyperscaler" if any(x in HYPERSCALERS for x in names) else "other"

def wetbulb_degF(temperature_degF,humidity_pc):
    """Get the wet-bulb temperature from dry-bulb temperature and humidity

    Arguments
    ---------

      - `temperature_degF`: dry-bulb temperature (°F), scalar or array

      - `humidity_pc`: relative humidity (%), scalar or array

    Returns
    -------

      - wet-bulb temperature (°F), by Stull's (2011) fit. The fit is valid
        for 5-99% relative humidity and -20 to 50 °C, so inputs are clipped
        to that range first.
    """
    temp = np.clip((np.asarray(temperature_degF,dtype=float) - 32) / 1.8,-20,50)
    rh = np.clip(np.asarray(humidity_pc,dtype=float),5,99)
    wetbulb = temp * np.arctan(0.151977 * np.sqrt(rh + 8.313659)) \
        + np.arctan(temp + rh) - np.arctan(rh - 1.676331) \
        + 0.00391838 * rh**1.5 * np.arctan(0.023101 * rh) - 4.686035
    return wetbulb * 1.8 + 32

def get_weather(state:str,county:str,year:int|None) -> pd.DataFrame:
    """@private Get the weather of a county from `eudoxys/weather`

    `year=None` gives reference weather. Tests replace this function to run
    offline.
    """
    return Weather(state,county,year)[WEATHER_COLUMNS]

def read_weather(weather:pd.DataFrame|str) -> pd.DataFrame:
    """Read weather supplied by the caller

    Arguments
    ---------

      - `weather`: a `pd.DataFrame`, or the path of a CSV file whose first
        column is the date/time, with the columns `temperature_degF` and
        `humidity_pc` (others are ignored); a date/time without a time
        zone is taken as UTC

    Returns
    -------

      - `pd.DataFrame`: the two weather columns, indexed by UTC date/time

    Exceptions
    ----------

      - `ValueError`: the file or frame has no date/time index, lacks a
        column, or has missing values
    """
    name = "weather frame"
    if isinstance(weather,str):
        name = f"weather file '{weather}'"
        if not os.path.exists(weather):
            raise ValueError(f"{name} not found")
        weather = pd.read_csv(weather,index_col=0)
        try:
            weather.index = pd.to_datetime(weather.index)
        except (ValueError,TypeError) as err:
            raise ValueError(f"{name} first column is not a date/time: {err}") from err
    if not isinstance(weather,pd.DataFrame):
        raise ValueError(f"weather must be a pd.DataFrame or a path, got {type(weather).__name__}")
    if not isinstance(weather.index,pd.DatetimeIndex):
        raise ValueError(f"{name} index must be a pd.DatetimeIndex")
    missing = [x for x in WEATHER_COLUMNS if x not in weather.columns]
    if missing:
        raise ValueError(f"{name} lacks column(s) {missing}")
    weather = weather[WEATHER_COLUMNS].astype(float)
    if weather.isna().any().any():
        raise ValueError(f"{name} has missing values")
    index = weather.index
    weather.index = index.tz_localize("UTC") if index.tz is None else index.tz_convert("UTC")
    return weather

def on_calendar(weather:pd.DataFrame,index:pd.DatetimeIndex) -> pd.DataFrame:
    """Place weather on the hours of another calendar

    Arguments
    ---------

      - `weather`: hourly weather indexed by UTC date/time

      - `index`: date/time index to place it on (a time without a time
        zone is taken as UTC)

    Returns
    -------

      - `pd.DataFrame`: the weather at the same month, day, and hour (UTC)
        of each row of `index`, indexed by `index`. February 29 takes
        February 28 when the weather has none (`DESIGN.md` decision 9).

    Exceptions
    ----------

      - `ValueError`: an hour of `index` has no weather
    """
    utc = index.tz_localize("UTC") if index.tz is None else index.tz_convert("UTC")
    source = weather.copy()
    source.index = pd.MultiIndex.from_arrays([source.index.month,
        source.index.day,source.index.hour])
    source = source[~source.index.duplicated()]
    day = np.asarray(utc.day)
    if not ((source.index.get_level_values(0) == 2)
            & (source.index.get_level_values(1) == 29)).any():
        day = np.where((utc.month == 2) & (utc.day == 29),28,day)
    keys = pd.MultiIndex.from_arrays([utc.month,day,utc.hour])
    result = source.reindex(keys)
    if result.isna().any().any():
        missing = index[result.isna().any(axis=1).values]
        raise ValueError(f"no weather for {len(missing)} hour(s), first {missing[0]}")
    result.index = index
    return result

def year_index(year:int) -> pd.DatetimeIndex:
    """@private Get the hours of a year in UTC"""
    return pd.date_range(f"{year}-01-01 00:00:00+00:00",
        f"{year}-12-31 23:00:00+00:00",freq="1h")

def driver_degF(weather:pd.DataFrame,cooling:str) -> pd.Series:
    """@private Get the driver of a cooling type from weather"""
    if COOLING_TYPES[cooling][0] == "wet":
        return pd.Series(wetbulb_degF(weather["temperature_degF"],
            weather["humidity_pc"]),index=weather.index)
    return weather["temperature_degF"].astype(float)

def cooling_pu(driver:pd.Series,design:pd.Series,cooling:str,
        peak_pue:float,operator:str) -> pd.Series:
    """Get the cooling overhead $c(t)$ per unit IT load

    Arguments
    ---------

      - `driver`: driver of the cooling type (°F) at the hours wanted

      - `design`: driver over the design weather (°F)

      - `cooling`: key of `COOLING_TYPES`

      - `peak_pue`: peak PUE of the facility

      - `operator`: `"hyperscaler"` or `"other"`

    Returns
    -------

      - `pd.Series`: $c(t)$, indexed as `driver`

    Exceptions
    ----------

      - `ValueError`: unknown cooling type or operator class

      - `RuntimeError`: the peak PUE is below $1 + f + c_{\\min}$
    """
    if cooling not in COOLING_TYPES:
        raise ValueError(f"cooling type '{cooling}' is not one of {sorted(COOLING_TYPES)}")
    if operator not in OVERHEAD_PU:
        raise ValueError(f"operator class '{operator}' is not one of {sorted(OVERHEAD_PU)}")
    overhead,minimum = OVERHEAD_PU[operator],COOLING_MIN_PU[operator]
    peak = peak_pue - 1 - overhead
    if peak < minimum:
        raise RuntimeError(f"peak PUE {peak_pue} is below 1 + overhead {overhead} "
            f"+ minimum cooling {minimum}")
    free = COOLING_TYPES[cooling][1]
    if free is None:
        free = float(design.min())
    high = float(np.percentile(design,DESIGN_PERCENTILE))
    if high <= free:
        return pd.Series(minimum,index=driver.index)
    fraction = ((driver - free) / (high - free)).clip(0,1)
    return minimum + (peak - minimum) * fraction

class Cooling(pd.DataFrame):
    """Hourly PUE of one facility in one county"""

    def __init__(self,
        state:str,
        county:str,
        year:int,
        weather:int|str|pd.DataFrame|None=None,
        cooling:str="water_chiller",
        peak_pue:float|None=None,
        operator:str="other",
        index:pd.DatetimeIndex|None=None,
        ):
        """Construct the hourly PUE of a facility

        Arguments
        ---------

          - `state`, `county`: county of the facility, as in `fips.Counties`

          - `year`: year of the load; its hours are the default index

          - `weather`: `None` (NSRDB weather of `year`, or of
            `NSRDB_LATEST_YEAR` when `year` is later), a year (NSRDB weather
            of that year), `"reference"` (COMstock AMY2018), or a frame or
            CSV path for `read_weather`

          - `cooling`: key of `COOLING_TYPES` (default `water_chiller`)

          - `peak_pue`: peak PUE (default `PEAK_PUE[operator]`)

          - `operator`: `"hyperscaler"` or `"other"` (default `"other"`)

          - `index`: date/time index of the result (default the hours of
            `year`, UTC)

        Returns
        -------

        A frame indexed by `index` with the columns `driver_degF` (the
        driver of the cooling type), `pue`, `cooling_pu` ($c(t)$), and
        `overhead_pu` ($f$). `attrs["weather_year"]` is the weather year
        used (`None` for reference or caller weather).

        Exceptions
        ----------

          - `ValueError`: an unknown cooling type, operator class, or
            weather, or weather that does not cover `index`

          - `RuntimeError`: weather download failure (from
            `eudoxys/weather`), or a peak PUE below $1 + f + c_{\\min}$
        """
        weather_data,design_data,weather_year = load_weather(state,county,year,weather)
        if index is None:
            index = year_index(year)
        if peak_pue is None:
            peak_pue = PEAK_PUE[operator] if operator in PEAK_PUE else float("nan")
        if cooling not in COOLING_TYPES:
            raise ValueError(f"cooling type '{cooling}' is not one of {sorted(COOLING_TYPES)}")
        driver = driver_degF(on_calendar(weather_data,index),cooling)
        design = driver_degF(design_data,cooling)
        value = cooling_pu(driver,design,cooling,peak_pue,operator)
        overhead = OVERHEAD_PU[operator]
        super().__init__({
            "driver_degF":driver.round(1),
            "pue":1 + overhead + value,
            "cooling_pu":value,
            "overhead_pu":overhead,
            },index=index)
        self.attrs["weather_year"] = weather_year

def default_year(year:int) -> int:
    """@private Get the NSRDB year used for a load year by default"""
    return min(year,NSRDB_LATEST_YEAR)

def load_weather(state:str,county:str,year:int,
        weather:int|str|pd.DataFrame|None) -> tuple[pd.DataFrame,pd.DataFrame,int|None]:
    """@private Get the weather, the design weather, and the weather year

    Returns (weather, design weather, NSRDB year or None).
    """
    if weather is None or (isinstance(weather,(int,np.integer)) and not isinstance(weather,bool)):
        weather_year = default_year(year) if weather is None else int(weather)
        if weather is None and weather_year != year:
            _logger.info(f"{state} {county}: no actual weather for {year}; "
                f"using NSRDB {weather_year}")
        data = get_weather(state,county,weather_year)
        return data,data,weather_year
    if isinstance(weather,str) and weather == "reference":
        data = get_weather(state,county,None)
        return data,data,None
    if isinstance(weather,(str,pd.DataFrame)):
        data = read_weather(weather)
        design = get_weather(state,county,default_year(year))
        return data,design,None
    raise ValueError(f"weather must be None, a year, 'reference', a frame, or a path, "
        f"got {weather!r}")
