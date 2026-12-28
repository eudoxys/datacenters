"""Data center industrial loads

Provides the electric load of large US data centers aggregated by county, in
the column layout of the industrial loads of `loads.industry.Industry`
(github.com/eudoxys/loads), so the two frames can be combined.

The IT load of each facility in a year is its reported IT power in MW
(see `Datacenters.load_MW` for the rule) times the load factor. By default
the facility load is that IT load times an hourly PUE driven by the county's
weather (`datacenters.cooling`): `elec_baseload_MW` holds the IT load plus
fixed overhead, `elec_cooling_MW` the weather-dependent cooling, and
`elec_total_MW` their sum, averaged over the year. To get hourly loads,
or to impose a load shape on the IT load, use the `loadshape` argument of
the `Datacenters` constructor, as for `loads.industry.Industry`. With
`weather=False` the load is the IT load only, as before. The non-electric,
heating, and distributed generation columns are always zero.

The default weather is NSRDB actual weather, which needs an NSRDB key (see
`eudoxys/weather`); the examples below use `weather=False` or the
reference weather (`weather="reference"`), which needs none.

Examples
--------

Get the 2026 data center load of all counties with a data center in the
inventory using the command

    from datacenters import Datacenters
    print(Datacenters(year=2026,weather=False)[["elec_total_MW"]].head())

which outputs the first five of the 74 rows

                      elec_total_MW
    state county                   
    AL    Madison             267.3
          Montgomery          153.0
    AZ    Maricopa            598.6
    GA    Fayette             636.0
          Newton              159.9

Get the 2024 data center load of the Virginia counties, from the inventory
of that year, using the command

    print(Datacenters("VA",year=2024,weather=False)[["elec_total_MW"]])

which outputs the following

                    elec_total_MW
    county                       
    Chesterfield             27.0
    Henrico                 194.0
    Loudoun                 374.7
    Mecklenburg             114.0
    Prince William          172.0

Get the 2028 data center load of the Texas counties using the command

    print(Datacenters("TX",year=2028,weather=False)[["elec_total_MW"]])

which outputs the following

                 elec_total_MW
    county                    
    Armstrong           1006.0
    Bell                 178.0
    Bexar                250.0
    Denton               342.0
    Ellis                257.0
    Hale                 168.0
    Milam                857.0
    Mitchell             207.0
    Motley               132.0
    Shackelford         1400.0
    Tarrant              128.4
    Taylor              1496.0

Get the 2028 data center load of Shelby County TN with a load factor of 0.8
using the command

    print(Datacenters("TN","Shelby",year=2028,load_factor=0.8,weather=False))

which outputs the following

                         Shelby_TN
    elec_baseload_MW        1692.8
    elec_net_MW             1692.8
    elec_total_MW           1692.8
    nonelec_baseload_MW        0.0
    nonelec_total_MW           0.0
    elec_heating_MW            0.0
    elec_cooling_MW            0.0
    elec_dg_MW                 0.0
    nonelec_heating_MW         0.0
    nonelec_cooling_MW         0.0

Roll out the 2028 load of Shelby County TN with a load shape given as a
data frame using the command

    print(Datacenters("TN","Shelby",year=2028,weather=False,
        loadshape=pd.DataFrame(
            data=[0.9,1.0,1.1,1.0],
            index=pd.date_range(
                start="2028-07-01 00:00:00+0000",
                end="2028-07-01 03:00:00+0000",
                freq="1h",
                )))[["elec_baseload_MW","elec_net_MW","elec_total_MW"]])

which outputs the following (the other columns are zero)

                               elec_baseload_MW  elec_net_MW  elec_total_MW
    2028-07-01 00:00:00+00:00            1904.4       1904.4         1904.4
    2028-07-01 01:00:00+00:00            2116.0       2116.0         2116.0
    2028-07-01 02:00:00+00:00            2327.6       2327.6         2327.6
    2028-07-01 03:00:00+00:00            2116.0       2116.0         2116.0

The same load shape can be given as a dict, which repeats `shape` over
the date/time index from `start` to `end` (inclusive) at interval `freq`

    print(Datacenters("TN","Shelby",year=2028,load_factor=0.8,weather=False,
        loadshape={
            "shape": [0.9,1.0,1.1,1.0],
            "start": "2028-07-01 00:00:00+0000",
            "end": "2028-07-02 00:00:00+0000",
            "freq": "1h",
            })[["elec_total_MW"]])

which outputs the following

                               elec_total_MW
    2028-07-01 00:00:00+00:00        1523.52
    2028-07-01 01:00:00+00:00        1692.80
    2028-07-01 02:00:00+00:00        1862.08
    .
    .
    .
    2028-07-01 22:00:00+00:00        1862.08
    2028-07-01 23:00:00+00:00        1692.80
    2028-07-02 00:00:00+00:00        1523.52

Without `county`, a load shape gives one column of `elec_total_MW` per
county, named `COUNTY_ST`; get three of the Texas counties in 2028 using the
command

    print(Datacenters("TX",year=2028,weather=False,
        loadshape={
            "shape": [0.9,1.0,1.1,1.0],
            "start": "2028-07-01 00:00:00+0000",
            "end": "2028-07-01 03:00:00+0000",
            "freq": "1h",
            })[["Armstrong_TX","Milam_TX","Taylor_TX"]])

which outputs the following

                               Armstrong_TX  Milam_TX  Taylor_TX
    2028-07-01 00:00:00+00:00         905.4     771.3     1346.4
    2028-07-01 01:00:00+00:00        1006.0     857.0     1496.0
    2028-07-01 02:00:00+00:00        1106.6     942.7     1645.6
    2028-07-01 03:00:00+00:00        1006.0     857.0     1496.0

Get the 2028 load of Shelby County TN with cooling, using the 2018
reference weather placed on the 2028 calendar, with the command

    print(Datacenters("TN","Shelby",year=2028,weather="reference").round(1))

which outputs the following annual averages: the IT load of 2,116 MW
plus 6% fixed overhead, and 231.3 MW of cooling (an annual PUE of 1.169)

                         Shelby_TN
    elec_baseload_MW        2243.0
    elec_net_MW             2474.2
    elec_total_MW           2474.2
    nonelec_baseload_MW        0.0
    nonelec_total_MW           0.0
    elec_heating_MW            0.0
    elec_cooling_MW          231.3
    elec_dg_MW                 0.0
    nonelec_heating_MW         0.0
    nonelec_cooling_MW         0.0

Get the hourly load of the same county on July 1, 2028 with a flat load
shape using the command

    print(Datacenters("TN","Shelby",year=2028,weather="reference",
        loadshape={
            "shape": [1.0],
            "start": "2028-07-01 00:00:00+0000",
            "end": "2028-07-01 23:00:00+0000",
            "freq": "1h",
            })[["elec_baseload_MW","elec_cooling_MW","elec_total_MW"]]
            .iloc[[0,6,12,18,23]].round(1))

which outputs

                               elec_baseload_MW  elec_cooling_MW  elec_total_MW
    2028-07-01 00:00:00+00:00            2243.0            471.5         2714.5
    2028-07-01 06:00:00+00:00            2243.0            343.9         2586.9
    2028-07-01 12:00:00+00:00            2243.0            388.0         2631.0
    2028-07-01 18:00:00+00:00            2243.0            576.7         2819.6
    2028-07-01 23:00:00+00:00            2243.0            554.1         2797.1

Get the cooling attributes of the Shelby County facilities using the
command

    print(Datacenters.facilities(2028,weather="reference")
        .loc[["Colossus 1","Colossus 2"],
            ["operator","cooling","cooling_from","peak_pue","annual_pue"]]
        .round(3))

which outputs

                operator        cooling cooling_from  peak_pue  annual_pue
    Data Center
    Colossus 1     other  water_chiller                  1.250       1.148
    Colossus 2     other    air_chiller                  1.349       1.173

Cache
-----

The hourly load of each county is kept in the `cache` package
(github.com/eudoxys/cache), one file for each county, load year and weather:

    CACHEDIR/datacenters/VERSION/ST/COUNTY/D_YEAR_W_WEATHERYEAR.csv.gz
    CACHEDIR/datacenters/VERSION/ST/COUNTY/D_YEAR_W.csv.gz

The first name is for NSRDB weather, and the second for reference weather.
For example, the default load of Shelby County TN in 2028 is in
`TN/Shelby/D_2028_W_2024.csv.gz`. `CACHEDIR` is `Datacenters.CACHEDIR`, or by
default the folder of the `cache` package. A file that is not there is
downloaded from the Eudoxys data archive if the archive has it, and then no
weather and no NSRDB key are needed. Otherwise the load is calculated and
saved.

A file holds `elec_baseload_MW` and `elec_cooling_MW` for a load factor of 1.0
and a flat load shape, indexed by `timestamp` (UTC) on the calendar of the
weather year. `load_factor` and `loadshape` are applied after the file is read.

The cache is not used with `weather=False`, with weather from a frame, a file
or a dict, after a change of a parameter of `datacenters.cooling` or of an
inventory path, or by `Datacenters.facilities`. Use `refresh=True` to calculate
the loads again.

Caveats
-------

  - The inventory lists only facilities with more than 40 MW of current or
    planned power; smaller data centers are not included, so county totals
    are lower bounds.

  - Power is IT power, from Epoch AI or from the sources of
    `datacenters/data/supplement.csv`. The facility load adds a
    modeled overhead and cooling load (`datacenters.cooling`), whose
    parameters are assumptions. The peak PUE is Epoch AI's total facility
    power over IT power where the inventory has it (`Facility Power MW`),
    and otherwise Epoch AI's default of 1.2 (hyperscalers) or 1.4.

  - Epoch AI power is a capacity, not an average demand, and so is that of
    the colocation and NSA sites of `supplement.csv`. The default load
    factor of 1.0 is an assumption with no authoritative source; set
    `load_factor` to change it. The power of the Google, Meta, Amazon,
    Microsoft and Apple sites of `supplement.csv` is an average IT load
    instead, to use with a load factor of 1.0.

  - No IT load shape of data centers is provided; the `loadshape`
    argument only multiplies the IT load by a shape supplied by the
    caller, for the single `year` given. Cooling follows the weather of
    each hour, but not workload.

  - Load years after the latest NSRDB year have no actual weather; by
    default that year (`datacenters.cooling.NSRDB_LATEST_YEAR`) is placed on the
    load year's calendar.

  - Cooling types are curated for some facilities (`Cooling` in
    `datacenters/data/facilities.csv`); the others take the type of the
    nearest facility with a curated type (`cooling_from`), which can
    differ from their real design.

  - Years from `Datacenters.FIRST_YEAR` to the year before
    `Datacenters.VINTAGE` use the inventory of that year. The power of
    Epoch AI facilities is that of December 31, which in a year of growth is
    more than the average power of the year. Years before `Datacenters.FIRST_YEAR` are not
    supported.

  - The inventories hold the facilities that Epoch AI tracks and the sites
    with public site-level data in `datacenters/data/supplement.csv`, not all
    US data centers (see `datacenters/data/README.md`).

  - The county of each facility is the curated `FIPS` column of the
    inventory, geocoded from coordinates that locate some facilities only
    to the nearest town (see `datacenters/data/README.md`).

References
----------

  - Epoch AI, 'AI data centers', https://epoch.ai/data/ai-data-centers,
    retrieved 2026-12-28, CC BY 4.0 (facility inventory).

  - EIA-861, operator sustainability data, and SEC filings, for the sites
    that Epoch AI does not track (citations in `datacenters/data/supplement.csv`).

  - US Census Bureau geocoder, https://geocoding.geo.census.gov/geocoder/
    (county assignment).
"""

import os
import logging

import numpy as np
import pandas as pd

from cache import Cache
from fips import Counties

from datacenters import cooling as _cooling

_logger = logging.getLogger(__file__)

_DATADIR = os.path.join(os.path.dirname(__file__),"data")

# Cache schema version. Increase it when the file format, an inventory, a cooling
# type, or a cooling parameter changes (_test/test_cache.py checks the inputs).
_version = 0

_CACHE_COLUMNS = ["elec_baseload_MW","elec_cooling_MW"]

class Datacenters(pd.DataFrame):
    """Data center industrial loads data"""

    # pylint: disable=invalid-name
    VINTAGE = 2026
    """Year of the latest inventory, which is used for this year and later years"""

    FIRST_YEAR = 2018
    """Year of the earliest inventory, which is the first load year supported"""

    INVENTORY = os.path.join(_DATADIR,"us_2026.csv")
    """Facility inventory of `VINTAGE` (generated by `datacenters._history`; see `datacenters/data/README.md`)"""

    HISTORY = os.path.join(_DATADIR,"us_{year}.csv")
    """Facility inventories of the years from `FIRST_YEAR` to the year before `VINTAGE`"""

    FACILITIES = os.path.join(_DATADIR,"facilities.csv")
    """Curated facility list, with the `Cooling` type of each facility (see `datacenters/data/README.md`)"""

    CACHEDIR = None
    """Folder of the cache files (default `None`, the folder of the `cache` package)"""

    COLUMNS = [
        "elec_baseload_MW",
        "elec_net_MW",
        "elec_total_MW",
        "nonelec_baseload_MW",
        "nonelec_total_MW",
        "elec_heating_MW",
        "elec_cooling_MW",
        "elec_dg_MW",
        "nonelec_heating_MW",
        "nonelec_cooling_MW",
        ]
    """Output columns, as in `loads.industry.Industry`"""

    def __init__(self,
        state:str|None=None,
        county:str|None=None,
        year:int=VINTAGE,
        load_factor:float=1.0,
        loadshape:pd.DataFrame|dict|None=None,
        weather:int|str|bool|pd.DataFrame|dict|None=None,
        refresh:bool=False,
        ):
        """Construct a data center load data frame

        Arguments
        ---------

          - `state`: state abbreviation, e.g., `"TX"` (default all states)

          - `county`: county name as in `fips.Counties`, e.g., `"Shelby"`
            (default all counties of `state`); requires `state`

          - `year`: year of the load (default `Datacenters.VINTAGE`); must
            not be earlier than `Datacenters.FIRST_YEAR`. The inventory is
            that of the year (`Datacenters.inventory_path`)

          - `load_factor`: ratio of average load to reported power, in
            $(0,1]$ (default 1.0, an assumption)

          - `loadshape`: load shape to roll out the county loads (default
            none, a flat load), in the forms of `loads.industry.Industry`:
            either a `pd.DataFrame` with one column and a
            `pd.DatetimeIndex`, or a `dict` with the keys

              - `shape`: list of load multipliers, repeated and truncated
                to fit the date/time index

              - `start`: first date/time of the index

              - `end`: last date/time of the index (inclusive)

              - `freq`: interval of the index, e.g., `"1h"`

          - `weather`: weather of the cooling load (see
            `datacenters.cooling`):

              - `None` (default): NSRDB actual weather of `year`, or of
                `datacenters.cooling.NSRDB_LATEST_YEAR` when `year` is
                later (needs an NSRDB key, see `eudoxys/weather`);

              - an `int`: NSRDB actual weather of that year;

              - `"reference"`: COMstock AMY2018 reference weather (no key);

              - a `pd.DataFrame`, or the path of a CSV file, with a
                date/time index and the columns `temperature_degF` and
                `humidity_pc`: weather for every county selected;

              - a `dict` of `COUNTY_ST` names to such frames or paths:
                weather by county;

              - `False`: no cooling load (IT load only).

          - `refresh`: calculate the county loads again and replace their
            cache files (default `False`). It does not download the weather
            again

        Returns
        -------

        With neither `state` nor `county`, a frame indexed by
        (`state`,`county`) with one row for each county that has a data
        center in the inventory. With `state` only, the rows of that state
        indexed by `county`. With both, a one-column frame whose index is
        the column names, as `loads.industry.Industry` returns, with the
        column named `COUNTY_ST` (`Datacenters.column_name`, e.g.,
        `Shelby_TN`).

        With `loadshape`, a frame indexed by the date/time index of the load
        shape, whose rows are the county loads times the load shape. With
        `state` and `county`, its columns are `Datacenters.COLUMNS`, as
        `loads.industry.Industry` returns. Otherwise it has one column of
        `elec_total_MW` for each county with a data center in the
        inventory (of `state`, if given), named `COUNTY_ST`, in the order
        of the frame without `loadshape`.

        Unless `weather` is `False`, the load of each facility is its IT
        load times its hourly PUE (`datacenters.cooling`):
        `elec_baseload_MW` is the IT load plus fixed overhead,
        `elec_cooling_MW` the weather-dependent cooling, and
        `elec_total_MW` and `elec_net_MW` their sum. Without `loadshape`,
        values are averages over the hours of `year`, so `elec_total_MW`
        is the annual-average load. `attrs["weather_year"]` is the NSRDB
        year used (`None` for reference or caller weather). With
        `weather=False`, `elec_baseload_MW`, `elec_net_MW` and
        `elec_total_MW` are equal and are the IT load.

        A state or county with no data center in the inventory is not an
        error: it returns an empty frame (`state` only, with no `loadshape`
        rows or columns) or zero load (`state` and `county`), and logs at
        DEBUG; no weather is read for it.

        Exceptions
        ----------

          - `ValueError`: `county` without `state`, `year` before
            `Datacenters.FIRST_YEAR`, `load_factor` outside $(0,1]$, a
            `state`/`county` that is not in `fips.Counties`, or a `loadshape` that is not a
            one-column frame with a date/time index or a dict with
            nonempty `shape`, `start`, `end`, and `freq`, or that has
            negative or missing values, an invalid `weather`, a `weather`
            dict without a selected county, or weather that does not
            cover the hours of the result

          - `RuntimeError`: weather download failure (from
            `eudoxys/weather`, e.g., no NSRDB key), or a facility whose
            peak PUE is below its overhead and minimum cooling

        Caveats
        -------

          - The load shape multiplies the county load of `year` in every
            row, whatever the year of the date/time index; the load does
            not step at a facility's completion year within the index.

          - The load shape should average 1.0 for the energy of the shaped
            load to equal that of the flat load; this is not checked.

          - The load shape multiplies the IT load; the cooling of each
            hour follows that hour's weather (the weather is placed on the
            calendar of the load shape's index by month, day, and hour).
        """
        if county is not None and state is None:
            raise ValueError("county requires state")
        shape = None if loadshape is None else self._shape(loadshape)
        self.inventory_path(year) # validates year
        if not 0 < load_factor <= 1:
            raise ValueError(f"load_factor must be in (0,1], got {load_factor}")

        counties = Counties()[["FIPS","ST","COUNTY"]]
        if state is not None and state not in set(counties.ST):
            raise ValueError(f"state '{state}' not found")
        if county is not None and \
                counties[(counties.ST==state)&(counties.COUNTY==county)].empty:
            raise ValueError(f"county '{county}' not found in state '{state}'")

        self._check_weather(weather)
        # with weather, the load factor applies to the cached loads
        facilities = self.facilities(year,load_factor if weather is False else 1.0,weather=False)
        if state is not None:
            facilities = facilities[facilities["state"]==state]
        if county is not None:
            facilities = facilities[facilities["county"]==county]
        if weather is False:
            data = facilities.groupby(["state","county"])[["elec_total_MW"]].sum()
            data["elec_baseload_MW"] = data["elec_total_MW"]
            data["elec_net_MW"] = data["elec_total_MW"]
            hourly = None
        else:
            index = _cooling.year_index(year) if shape is None else shape.index
            data,hourly = self._cooling_load(facilities,year,weather,index,load_factor,refresh)
        for column in self.COLUMNS:
            if column not in data.columns:
                data[column] = 0.0
        data = data[self.COLUMNS]

        if shape is not None and county is None:
            super().__init__(self._rollout(data,state,shape,hourly))
        elif state is None:
            super().__init__(data)
        elif county is None:
            if state not in data.index.get_level_values("state"):
                _logger.debug(f"{state=}: no data centers")
                super().__init__(pd.DataFrame(
                    columns=self.COLUMNS,
                    index=pd.Index([],name="county"),
                    dtype=float))
            else:
                super().__init__(data.loc[state])
        else:
            if (state,county) in data.index:
                load = data.loc[(state,county)].rename(self.column_name(state,county))
            else:
                _logger.debug(f"{state=}, {county=}: no data centers")
                load = pd.Series(0.0,index=self.COLUMNS,name=self.column_name(state,county))
            if shape is None:
                super().__init__(load)
            elif hourly is None:
                super().__init__(pd.DataFrame(
                    data={column:shape*load[column] for column in self.COLUMNS},
                    index=shape.index,
                    ))
            else:
                super().__init__(self._hourly(hourly,(state,county),shape))
        self.attrs["weather_year"] = None if weather is False \
            else self._weather_year(year,weather)

    @staticmethod
    def _check_weather(weather):
        """@private Validate the type of the `weather` argument"""
        if weather is False or weather is None or isinstance(weather,(str,pd.DataFrame,dict)):
            return
        if isinstance(weather,(int,np.integer)) and not isinstance(weather,bool):
            return
        raise ValueError("weather must be None, a year, 'reference', a frame, "
            f"a path, a dict, or False, got {weather!r}")

    @staticmethod
    def _weather_year(year:int,weather) -> int|None:
        """@private Get the NSRDB year of the weather used"""
        if weather is None:
            return _cooling.default_year(year)
        if isinstance(weather,(int,np.integer)):
            return int(weather)
        return None

    @classmethod
    def _model(cls) -> dict:
        """@private Get the inputs of the county loads that cache names do not identify"""
        return {
            "COOLING_TYPES":dict(_cooling.COOLING_TYPES),
            "HYPERSCALERS":tuple(_cooling.HYPERSCALERS),
            "PEAK_PUE":dict(_cooling.PEAK_PUE),
            "OVERHEAD_PU":dict(_cooling.OVERHEAD_PU),
            "COOLING_MIN_PU":dict(_cooling.COOLING_MIN_PU),
            "DESIGN_PERCENTILE":_cooling.DESIGN_PERCENTILE,
            "VINTAGE":cls.VINTAGE,
            "INVENTORY":cls.INVENTORY,
            "HISTORY":cls.HISTORY,
            "FACILITIES":cls.FACILITIES,
            }

    @classmethod
    def _cache_name(cls,year:int,weather) -> str|None:
        """@private Get the cache file name of a county load

        Returns `None` if the load must not be cached, because the name
        cannot identify the weather or the model parameters.
        """
        if cls._model() != _MODEL:
            _logger.debug("model inputs are not the defaults: cache not used")
            return None
        if isinstance(weather,str) and weather == "reference":
            return f"D_{int(year)}_W.csv.gz"
        weather_year = cls._weather_year(year,weather)
        if weather_year is None:
            return None
        return f"D_{int(year)}_W_{weather_year}.csv.gz"

    @classmethod
    def _county_load(cls,facilities:pd.DataFrame,state:str,county:str,
            year:int,weather) -> pd.DataFrame:
        """@private Calculate the hourly load of one county on the calendar of the weather"""
        source,design,_ = _cooling.load_weather(state,county,year,weather)
        baseload = 0.0
        cooling = pd.Series(0.0,index=source.index)
        for name,row in facilities.iterrows():
            load = float(row["elec_total_MW"])
            if load == 0:
                continue
            operator = row["operator"]
            value = _cooling.cooling_pu(
                _cooling.driver_degF(source,row["cooling"]),
                _cooling.driver_degF(design,row["cooling"]),
                row["cooling"],float(row["peak_pue"]),operator)
            _logger.debug(f"{name}: mean cooling {value.mean():.3f} pu")
            baseload += load * (1 + _cooling.OVERHEAD_PU[operator])
            cooling = cooling + load * value
        return pd.DataFrame({
            "elec_baseload_MW":baseload,
            "elec_cooling_MW":cooling,
            },index=source.index)

    @classmethod
    def _cached_load(cls,facilities:pd.DataFrame,state:str,county:str,
            year:int,weather,refresh:bool) -> pd.DataFrame:
        """@private Get the hourly load of one county from the cache, or calculate it"""
        name = cls._cache_name(year,weather)
        if name is None:
            return cls._county_load(facilities,state,county,year,weather)
        if cls.CACHEDIR:
            Cache.CACHEDIR = cls.CACHEDIR
        cache = Cache([state,county,name],package="datacenters",version=_version)

        # read from cache, downloading it from the archive if it's not local
        if not refresh and cache.download():
            try:
                data = pd.read_csv(cache.pathname,index_col=["timestamp"],
                    parse_dates=["timestamp"])
                if data.empty or list(data.columns) != _CACHE_COLUMNS \
                        or not isinstance(data.index,pd.DatetimeIndex):
                    raise ValueError("unexpected content")
                _logger.debug(f"{cache.pathname} ok")
                if weather is None and _cooling.default_year(year) != year:
                    _logger.info(f"{state} {county}: no actual weather for {year}; "
                        f"using NSRDB {_cooling.default_year(year)}")
                return data
            except Exception as err: # pylint: disable=broad-exception-caught
                _logger.debug(f"{cache.pathname} error ({err})")
                cache.delete()

        _logger.debug(f"{cache.pathname} (re)generation needed")
        data = cls._county_load(facilities,state,county,year,weather)
        data.to_csv(cache.pathname,index_label="timestamp",header=True)
        return data

    @classmethod
    def _cooling_load(cls,facilities:pd.DataFrame,year:int,weather,
            index:pd.DatetimeIndex,load_factor:float=1.0,
            refresh:bool=False) -> tuple[pd.DataFrame,dict]:
        """@private Get the county loads with cooling

        `facilities` holds the loads at a load factor of 1.0. Returns the
        annual-average county frame (`elec_baseload_MW`, `elec_cooling_MW`,
        `elec_total_MW`, `elec_net_MW`) and a dict of (`state`,`county`) to
        hourly (`baseload`, `cooling`) series per unit of the load shape.
        """
        rows = {}
        hourly = {}
        for (state,county),group in facilities.groupby(["state","county"]):
            if isinstance(weather,dict):
                name = cls.column_name(state,county)
                if name not in weather:
                    raise ValueError(f"weather dict has no entry for '{name}'")
                county_weather = weather[name]
            else:
                county_weather = weather
            load = _cooling.on_calendar(cls._cached_load(group,state,county,
                year,county_weather,refresh),index) * load_factor
            baseload = float(load["elec_baseload_MW"].iloc[0]) if len(load) else 0.0
            cooling = load["elec_cooling_MW"]
            hourly[(state,county)] = (baseload,cooling)
            rows[(state,county)] = {
                "elec_baseload_MW":baseload,
                "elec_cooling_MW":float(cooling.mean()),
                }
        data = pd.DataFrame.from_dict(rows,orient="index",
            columns=["elec_baseload_MW","elec_cooling_MW"],dtype=float)
        data.index = pd.MultiIndex.from_tuples(data.index,names=["state","county"]) \
            if rows else pd.MultiIndex.from_tuples([],names=["state","county"])
        data["elec_total_MW"] = data["elec_baseload_MW"] + data["elec_cooling_MW"]
        data["elec_net_MW"] = data["elec_total_MW"]
        return data,hourly

    @classmethod
    def _hourly(cls,hourly:dict,place:tuple,shape:pd.Series) -> pd.DataFrame:
        """@private Get the hourly load of one county with cooling"""
        index = shape.index
        if place in hourly:
            baseload,cooling = hourly[place]
            baseload = shape * baseload
            cooling = shape * cooling.values
        else:
            baseload = cooling = pd.Series(0.0,index=index)
        data = pd.DataFrame({column:0.0 for column in cls.COLUMNS},index=index)
        data["elec_baseload_MW"] = baseload.values
        data["elec_cooling_MW"] = cooling.values
        data["elec_total_MW"] = data["elec_baseload_MW"] + data["elec_cooling_MW"]
        data["elec_net_MW"] = data["elec_total_MW"]
        return data

    @staticmethod
    def column_name(state:str,county:str) -> str:
        """Get the column name of a county in a frame with one column per county

        Arguments
        ---------

          - `state`: state abbreviation, e.g., `"TN"`

          - `county`: county name as in `fips.Counties`, e.g., `"Shelby"`

        Returns
        -------

          - `str`: `COUNTY_ST`, e.g., `"Shelby_TN"`
        """
        return f"{county}_{state}"

    @classmethod
    def _rollout(cls,data:pd.DataFrame,state:str|None,shape:pd.Series,
            hourly:dict|None=None) -> pd.DataFrame:
        """@private Get the load of each county times the load shape, one column per county"""
        if state is not None:
            data = data[data.index.get_level_values("state")==state]
            if data.empty:
                _logger.debug(f"{state=}: no data centers")
        def column(place,load):
            if hourly is None:
                return shape * load
            baseload,cooling = hourly[place]
            return shape * baseload + shape * cooling.values
        return pd.DataFrame(
            data={cls.column_name(*place):column(place,load)
                for place,load in data["elec_total_MW"].items()},
            index=shape.index,
            columns=[cls.column_name(st,county) for st,county in data.index],
            dtype=float,
            )

    @staticmethod
    def _shape(loadshape:pd.DataFrame|dict) -> pd.Series:
        """@private Get the load shape multipliers as a series indexed by date/time"""
        if isinstance(loadshape,pd.DataFrame):
            if len(loadshape.columns) != 1:
                raise ValueError("loadshape must have only one column")
            if not isinstance(loadshape.index,pd.DatetimeIndex):
                raise ValueError("loadshape index must be a pd.DatetimeIndex")
            shape = loadshape.iloc[:,0].astype(float)
        elif isinstance(loadshape,dict):
            for key in ("shape","start","end","freq"):
                if key not in loadshape:
                    raise ValueError(f"'{key}' required in loadshape")
            values = list(loadshape["shape"])
            if not values:
                raise ValueError("loadshape 'shape' must not be empty")
            index = pd.date_range(
                start=loadshape["start"],
                end=loadshape["end"],
                freq=loadshape["freq"],
                )
            shape = pd.Series(
                [float(values[n % len(values)]) for n in range(len(index))],
                index=index,
                )
        else:
            raise ValueError(f"loadshape must be a pd.DataFrame or a dict, got {type(loadshape).__name__}")
        if shape.isna().any() or (shape < 0).any():
            raise ValueError("loadshape values must be nonnegative numbers")
        return shape.rename(None)

    @classmethod
    def inventory_path(cls,year:int) -> str:
        """Get the path of the facility inventory used for a load year

        Arguments
        ---------

          - `year`: year of the load

        Returns
        -------

          - `str`: `Datacenters.HISTORY` of `year` for the years before
            `Datacenters.VINTAGE`, otherwise `Datacenters.INVENTORY`

        Exceptions
        ----------

          - `ValueError`: `year` is not an integer, or is before
            `Datacenters.FIRST_YEAR`
        """
        if int(year) != year or year < cls.FIRST_YEAR:
            raise ValueError(f"year must be an integer no earlier than {cls.FIRST_YEAR}, got {year}")
        return cls.INVENTORY if year >= cls.VINTAGE else cls.HISTORY.format(year=int(year))

    @staticmethod
    def industrial_MWh(year:int) -> pd.Series:
        """Get the data center energy in the EIA-861 industrial sales by state

        Some utilities report data centers as industrial customers in EIA-861.
        Take this energy out of a state's industrial sales before you add
        `Datacenters` to a load that is scaled to those sales, or the same
        load is counted twice.

        Arguments
        ---------

          - `year`: year of the industrial sales. A year after the last one in
            the table uses the last year (2025). A year before the first one
            (2018) gives an empty series, with a warning in the log.

        Returns
        -------

          - `pd.Series`: annual energy (MWh), named `industrial_MWh` and
            indexed by `state`. A state that is not in the index has none
            that is known.

        Examples
        --------

        Get the energy in the 2018 industrial sales using the command

            print(Datacenters.industrial_MWh(2018))

        which outputs the following

            state
            OK    1400245.0
            OR    1964639.0
            SC    1252681.0
            WY     622725.0
            Name: industrial_MWh, dtype: float64

        Caveats
        -------

          - This is all the energy of the customer, with cooling and all
            buildings. It is not the load of the listed facilities in
            `Datacenters`, and is not equal to it.

          - Only data centers found from the sales of six utilities are
            included, so the energy is a lower limit.
        """
        # imported here so that `python3 -m datacenters._industrial` runs without a warning
        from datacenters import _industrial # pylint: disable=import-outside-toplevel
        table = _industrial.read()
        first,last = table["year"].min(),table["year"].max()
        if year < first:
            _logger.warning(f"{year=}: no table of industrial-billed data centers before {first}")
        elif year > last:
            _logger.debug(f"{year=}: using the industrial-billed data centers of {last}")
        table = table[table["year"] == min(year,last)]
        return table.groupby("state")["industrial_MWh"].sum().astype(float)

    @classmethod
    def load_MW(cls,
        current_MW:float,
        planned_MW:float,
        completion:float,
        year:int,
        ) -> float:
        """Get the reported power of one facility in a year

        Arguments
        ---------

          - `current_MW`: power on the snapshot date of the inventory of
            `year` (`Current Power MW`)

          - `planned_MW`: planned final power (`Planned Final Power MW`), or
            NaN if not reported

          - `completion`: year the planned power is reached (`Expected
            Completion Year`), or NaN if not reported

          - `year`: year of the load

        Returns
        -------

          - `float`: `planned_MW` if both `planned_MW` and `completion` are
            reported and `year >= completion`; otherwise `current_MW`. The
            step change at the completion year is an assumption; no ramp
            between the vintage and completion is modeled. In the
            inventories before `Datacenters.VINTAGE`, every completion year
            is later than the inventory year, so the load is `current_MW`.
        """
        if pd.notna(planned_MW) and pd.notna(completion) and year >= completion:
            return float(planned_MW)
        return float(current_MW)

    @classmethod
    def facilities(cls,
        year:int=VINTAGE,
        load_factor:float=1.0,
        weather:int|str|bool|pd.DataFrame|dict|None=None,
        ) -> pd.DataFrame:
        """Get the inventory with the county and load of each facility

        Arguments
        ---------

          - `year`: year of the load (default `Datacenters.VINTAGE`), which
            selects the inventory (`Datacenters.inventory_path`)

          - `load_factor`: ratio of average load to reported power
            (default 1.0); applies to IT power only

          - `weather`: weather for `annual_pue`, as for `Datacenters`
            (default NSRDB weather of `year` or of the latest NSRDB year);
            `False` leaves out `annual_pue`

        Returns
        -------

          - `pd.DataFrame`: one row per inventory row, indexed by `Data
            Center`, with the inventory columns (including the county
            `FIPS` code) plus

              - `state`, `county`;

              - `balancing_authority` (`fips.Counties` `REGION` of the
                county) and `interconnection` (`fips.Counties` `SYSTEM`);

              - `elec_total_MW`: reported IT power in `year` times
                `load_factor`;

              - `operator`: `hyperscaler` or `other`
                (`datacenters.cooling.operator_class`);

              - `cooling`: cooling type (`datacenters.cooling.COOLING_TYPES`)
                from `Datacenters.FACILITIES`, or that of the nearest
                facility with a known type;

              - `cooling_from`: the facility the type was taken from, or
                empty for the facility's own type;

              - `peak_pue`: total facility power over IT power from the
                inventory (`Facility Power MW`, or `Planned Facility Power
                MW` from the completion year on), or
                `datacenters.cooling.PEAK_PUE` of the operator class where
                the inventory has none;

              - `annual_pue` (unless `weather` is `False`): mean hourly PUE
                over the hours of `year` with a flat IT load.

        Exceptions
        ----------

          - `RuntimeError`: a facility has no `FIPS` code, or one that is
            not in `fips.Counties`; no facility has a known cooling type;
            or a cooling type is not in `datacenters.cooling.COOLING_TYPES`

          - `ValueError`: `year` is not an integer, or is before
            `Datacenters.FIRST_YEAR`

          - `ValueError`, `RuntimeError`: weather errors, as for
            `Datacenters`

        Caveats
        -------

          - `balancing_authority` is a FERC market region (plus the
            California balancing authorities `IID` and `LADWP`) assigned to
            the county by majority population, not an EIA-930 balancing
            authority; see `fips.counties.REGIONS`.
        """
        path = cls.inventory_path(year)
        inventory = pd.read_csv(path,dtype={"FIPS":str})
        if inventory["FIPS"].isna().any():
            missing = inventory.loc[inventory["FIPS"].isna(),"Data Center"].tolist()
            raise RuntimeError(f"no FIPS code for {missing} in {path}")
        counties = Counties()[["FIPS","ST","COUNTY","REGION","SYSTEM"]]\
            .rename({"ST":"state","COUNTY":"county",
                "REGION":"balancing_authority","SYSTEM":"interconnection"},axis=1)
        data = inventory.merge(counties,on="FIPS",how="left",validate="many_to_one")
        if data["state"].isna().any():
            missing = data.loc[data["state"].isna(),"Data Center"].tolist()
            raise RuntimeError(f"FIPS code not found in fips.Counties for {missing}")
        data["elec_total_MW"] = [
            cls.load_MW(x,y,z,year) * load_factor
            for x,y,z in data[["Current Power MW",
                "Planned Final Power MW","Expected Completion Year"]]\
                    .itertuples(index=False)
            ]
        data["operator"] = [_cooling.operator_class(x) for x in data["Owner"]]
        data["cooling"],data["cooling_from"] = cls._cooling_types(data)
        data["peak_pue"] = [cls._peak_pue(row,year) for _,row in data.iterrows()]
        data = data.set_index("Data Center")
        if weather is not False:
            cls._check_weather(weather)
            data["annual_pue"] = cls._annual_pue(data,year,weather)
        return data

    @classmethod
    def _cooling_types(cls,data:pd.DataFrame) -> tuple[list,list]:
        """@private Get the cooling type of each facility and where it came from"""
        curated = pd.read_csv(cls.FACILITIES,dtype=str,keep_default_na=False)
        if "Cooling" not in curated.columns:
            curated["Cooling"] = ""
        unknown = sorted(set(curated["Cooling"]) - set(_cooling.COOLING_TYPES) - {""})
        if unknown:
            raise RuntimeError(f"cooling type(s) {unknown} in {cls.FACILITIES} "
                f"are not in datacenters.cooling.COOLING_TYPES")
        known = curated[curated["Cooling"]!=""]
        if known.empty:
            raise RuntimeError(f"no facility in {cls.FACILITIES} has a known cooling type")
        types = dict(zip(curated["Data Center"],curated["Cooling"]))
        lat = np.radians(known["Latitude"].astype(float).values)
        lon = np.radians(known["Longitude"].astype(float).values)
        cooling,source = [],[]
        for name,y,x in data[["Data Center","Latitude","Longitude"]].itertuples(index=False):
            if types.get(name,""):
                cooling.append(types[name])
                source.append("")
                continue
            y,x = np.radians(float(y)),np.radians(float(x))
            distance = np.arccos(np.clip(np.sin(y)*np.sin(lat)
                + np.cos(y)*np.cos(lat)*np.cos(lon-x),-1,1))
            nearest = known.iloc[int(np.argmin(distance))]
            cooling.append(nearest["Cooling"])
            source.append(nearest["Data Center"])
        return cooling,source

    @staticmethod
    def _peak_pue(row:pd.Series,year:int) -> float:
        """@private Get the peak PUE of one facility in a year"""
        planned = pd.notna(row.get("Planned Final Power MW")) \
            and pd.notna(row.get("Expected Completion Year")) \
            and year >= row.get("Expected Completion Year")
        it,facility = (row.get("Planned Final Power MW"),row.get("Planned Facility Power MW")) \
            if planned else (row.get("Current Power MW"),row.get("Facility Power MW"))
        if pd.notna(it) and pd.notna(facility) and float(it) > 0:
            return float(facility) / float(it)
        return _cooling.PEAK_PUE[row["operator"]]

    @classmethod
    def _annual_pue(cls,data:pd.DataFrame,year:int,weather) -> list:
        """@private Get the mean hourly PUE of each facility over `year`"""
        index = _cooling.year_index(year)
        result = {}
        for (state,county),group in data.groupby(["state","county"]):
            if isinstance(weather,dict):
                name = cls.column_name(state,county)
                if name not in weather:
                    raise ValueError(f"weather dict has no entry for '{name}'")
                county_weather = weather[name]
            else:
                county_weather = weather
            source,design,_ = _cooling.load_weather(state,county,year,county_weather)
            source = _cooling.on_calendar(source,index)
            for name,row in group.iterrows():
                value = _cooling.cooling_pu(
                    _cooling.driver_degF(source,row["cooling"]),
                    _cooling.driver_degF(design,row["cooling"]),
                    row["cooling"],float(row["peak_pue"]),row["operator"])
                result[name] = 1 + _cooling.OVERHEAD_PU[row["operator"]] + float(value.mean())
        return [result[x] for x in data.index]

_MODEL = Datacenters._model() # pylint: disable=protected-access
