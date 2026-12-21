"""Data center industrial loads

Provides the electric load of large US data centers aggregated by county, in
the column layout of the industrial loads of `loads.industry.Industry`
(github.com/eudoxys/loads), so the two frames can be combined.

The load of each facility in a year is its reported power in MW (see
`Datacenters.load_MW` for the rule), times the load factor, applied as a flat
(constant) load. To impose a load shape on the load of one county, use the
`loadshape` argument of the `Datacenters` constructor, as for
`loads.industry.Industry`. The non-electric, heating, cooling, and
distributed generation columns are always zero.

Examples
--------

Get the 2026 data center load of all counties with a data center in the
inventory using the command

    from datacenters import Datacenters
    print(Datacenters(year=2026)[["elec_total_MW"]].head())

which outputs the first five of the 57 rows

                      elec_total_MW
    state county                   
    AL    Madison             146.0
          Montgomery          153.0
    AZ    Maricopa            449.0
    GA    Fayette             636.0
    IA    Linn                  0.0

Get the 2028 data center load of the Texas counties using the command

    print(Datacenters("TX",year=2028)[["elec_total_MW"]])

which outputs the following

                 elec_total_MW
    county
    Armstrong           1006.0
    Bell                 178.0
    Bexar                128.0
    Denton               282.0
    Ellis                257.0
    Hale                 168.0
    Milam                857.0
    Mitchell             207.0
    Motley               132.0
    Shackelford         1400.0
    Taylor              1496.0

Get the 2028 data center load of Shelby County TN with a load factor of 0.8
using the command

    print(Datacenters("TN","Shelby",year=2028,load_factor=0.8))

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

    print(Datacenters("TN","Shelby",year=2028,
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

    print(Datacenters("TN","Shelby",year=2028,load_factor=0.8,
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

    print(Datacenters("TX",year=2028,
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

Caveats
-------

  - The inventory lists only facilities with more than 75 MW of current or
    planned power; smaller data centers are not included, so county totals
    are lower bounds.

  - Power is IT power capacity from Epoch AI; total facility power, which
    includes cooling, is typically 20-50% higher. No conversion is applied.

  - Reported power is a capacity, not an average demand. The default load
    factor of 1.0 is an assumption with no authoritative source; set
    `load_factor` to change it.

  - No hourly load shape of data centers is provided; the `loadshape`
    argument only multiplies the county load by a shape supplied by the
    caller, for the single `year` given. The split of the load into
    computing and weather-dependent cooling load is not modeled (#8).

  - Years before the inventory vintage (`Datacenters.VINTAGE`) are not
    supported. Inventories for 2018-2025 are in `datacenters/data/`, but
    they cover few facilities before 2024 and their planned power uses
    later knowledge (see `datacenters/data/README.md`).

  - The county of each facility is the curated `FIPS` column of the
    inventory, geocoded from coordinates that locate some facilities only
    to the nearest town (see `datacenters/data/README.md`).

References
----------

  - Epoch AI, 'AI data centers', https://epoch.ai/data/ai-data-centers,
    retrieved 2026-12-21, CC BY 4.0 (facility inventory).

  - US Census Bureau geocoder, https://geocoding.geo.census.gov/geocoder/
    (county assignment).
"""

import os
import logging

import pandas as pd

from fips import Counties

_logger = logging.getLogger(__file__)

_DATADIR = os.path.join(os.path.dirname(__file__),"data")

class Datacenters(pd.DataFrame):
    """Data center industrial loads data"""

    # pylint: disable=invalid-name
    VINTAGE = 2026
    """Year of the inventory; `Current Power MW` is the power in this year"""

    INVENTORY = os.path.join(_DATADIR,"us_2026.csv")
    """Facility inventory (generated by `datacenters._history`; see `datacenters/data/README.md`)"""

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
        ):
        """Construct a data center load data frame

        Arguments
        ---------

          - `state`: state abbreviation, e.g., `"TX"` (default all states)

          - `county`: county name as in `fips.Counties`, e.g., `"Shelby"`
            (default all counties of `state`); requires `state`

          - `year`: year of the load (default `Datacenters.VINTAGE`); must
            not be earlier than `Datacenters.VINTAGE`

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

        A state or county with no data center in the inventory is not an
        error: it returns an empty frame (`state` only, with no `loadshape`
        rows or columns) or zero load (`state` and `county`), and logs at
        DEBUG.

        Exceptions
        ----------

          - `ValueError`: `county` without `state`, `year` before
            `Datacenters.VINTAGE`, `load_factor` outside $(0,1]$, a
            `state`/`county` that is not in `fips.Counties`, or a `loadshape` that is not a
            one-column frame with a date/time index or a dict with
            nonempty `shape`, `start`, `end`, and `freq`, or that has
            negative or missing values

        Caveats
        -------

          - The load shape multiplies the county load of `year` in every
            row, whatever the year of the date/time index; the load does
            not step at a facility's completion year within the index.

          - The load shape should average 1.0 for the energy of the shaped
            load to equal that of the flat load; this is not checked.
        """
        if county is not None and state is None:
            raise ValueError("county requires state")
        shape = None if loadshape is None else self._shape(loadshape)
        if int(year) != year or year < self.VINTAGE:
            raise ValueError(f"year must be an integer no earlier than {self.VINTAGE}, got {year}")
        if not 0 < load_factor <= 1:
            raise ValueError(f"load_factor must be in (0,1], got {load_factor}")

        counties = Counties()[["FIPS","ST","COUNTY"]]
        if state is not None and state not in set(counties.ST):
            raise ValueError(f"state '{state}' not found")
        if county is not None and \
                counties[(counties.ST==state)&(counties.COUNTY==county)].empty:
            raise ValueError(f"county '{county}' not found in state '{state}'")

        facilities = self.facilities(year,load_factor)
        data = facilities.groupby(["state","county"])[["elec_total_MW"]].sum()
        data["elec_baseload_MW"] = data["elec_total_MW"]
        data["elec_net_MW"] = data["elec_total_MW"]
        for column in self.COLUMNS:
            if column not in data.columns:
                data[column] = 0.0
        data = data[self.COLUMNS]

        if shape is not None and county is None:
            super().__init__(self._rollout(data,state,shape))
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
            else:
                super().__init__(pd.DataFrame(
                    data={column:shape*load[column] for column in self.COLUMNS},
                    index=shape.index,
                    ))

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
    def _rollout(cls,data:pd.DataFrame,state:str|None,shape:pd.Series) -> pd.DataFrame:
        """@private Get the load of each county times the load shape, one column per county"""
        if state is not None:
            data = data[data.index.get_level_values("state")==state]
            if data.empty:
                _logger.debug(f"{state=}: no data centers")
        return pd.DataFrame(
            data={cls.column_name(st,county):shape*load
                for (st,county),load in data["elec_total_MW"].items()},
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
    def load_MW(cls,
        current_MW:float,
        planned_MW:float,
        completion:float,
        year:int,
        ) -> float:
        """Get the reported power of one facility in a year

        Arguments
        ---------

          - `current_MW`: power in `Datacenters.VINTAGE` (`Current Power MW`)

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
            between the vintage and completion is modeled.
        """
        if pd.notna(planned_MW) and pd.notna(completion) and year >= completion:
            return float(planned_MW)
        return float(current_MW)

    @classmethod
    def facilities(cls,
        year:int=VINTAGE,
        load_factor:float=1.0,
        ) -> pd.DataFrame:
        """Get the inventory with the county and load of each facility

        Arguments
        ---------

          - `year`: year of the load (default `Datacenters.VINTAGE`)

          - `load_factor`: ratio of average load to reported power
            (default 1.0)

        Returns
        -------

          - `pd.DataFrame`: one row per inventory row, indexed by `Data
            Center`, with the inventory columns (including the county
            `FIPS` code) plus `state`, `county`, `balancing_authority`
            (`fips.Counties` `REGION` of the county), `interconnection`
            (`fips.Counties` `SYSTEM` of the county), and `elec_total_MW`
            (reported power in `year` times `load_factor`)

        Exceptions
        ----------

          - `RuntimeError`: a facility has no `FIPS` code, or one that is
            not in `fips.Counties`

        Caveats
        -------

          - `balancing_authority` is a FERC market region (plus the
            California balancing authorities `IID` and `LADWP`) assigned to
            the county by majority population, not an EIA-930 balancing
            authority; see `fips.counties.REGIONS`.
        """
        inventory = pd.read_csv(cls.INVENTORY,dtype={"FIPS":str})
        if inventory["FIPS"].isna().any():
            missing = inventory.loc[inventory["FIPS"].isna(),"Data Center"].tolist()
            raise RuntimeError(f"no FIPS code for {missing} in {cls.INVENTORY}")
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
        return data.set_index("Data Center")
