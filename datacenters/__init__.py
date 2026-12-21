"""Data center industrial loads by US county

Syntax
------

    datacenters COMMAND [-h] [-d] [-w] [-S STATE] [-C COUNTY]
                [-B BALANCING_AUTHORITY] [-I INTERCONNECTION] [-y YEAR]
                [-l LOAD_FACTOR] [-f {table,csv}]

Positional arguments
--------------------

  - `COMMAND`: `print` prints the county loads (`Datacenters`);
    `facilities` prints the facility inventory with the county and load of
    each facility (`Datacenters.facilities`)

Optional arguments
------------------

  - `-B|--balancing-authority BALANCING_AUTHORITY`: keep only the counties
    (`print`) or facilities (`facilities`) in this balancing authority, a
    `fips.Counties` `REGION` value, e.g., `PJM` (case-insensitive; default
    all). These are FERC market regions plus the California balancing
    authorities `IID` and `LADWP`, assigned to each county by majority
    population; they are not EIA-930 balancing authorities. Cannot be
    combined with `-C|--county` for `print`.

  - `-C|--county COUNTY`: county name as in `fips.Counties`, e.g., `Shelby`
    (requires `--state`; default all counties)

  - `-d|--debug`: enable debug logging and traceback on exceptions

  - `-f|--format {table,csv}`: output format (default `table`)

  - `-h|--help`: show this help message and exit

  - `-I|--interconnection INTERCONNECTION`: keep only the counties
    (`print`) or facilities (`facilities`) in this interconnection, a
    `fips.Counties` `SYSTEM` value (`EAST`, `WECC`, `ERCOT`, `AK`, `HI`;
    case-insensitive; default all). Cannot be combined with `-C|--county`
    for `print`.

  - `-l|--load_factor LOAD_FACTOR`: ratio of average load to reported power
    (default 1.0)

  - `-S|--state STATE`: state abbreviation, e.g., `TX` (default all states)

  - `-w|--warning`: enable warning messages from python

  - `-y|--year YEAR`: year of the load (default 2026, the inventory vintage)

Errors are reported as a one-line message on stderr with exit code 1; use
`-d|--debug` to get the full traceback instead.

Description
-----------

`datacenters` tracks the location and size of large US data centers and
provides their electric load by county, in the column layout of the
industrial loads of `loads.industry.Industry` (github.com/eudoxys/loads),
which does not include data centers.

Given a year no earlier than 2026, `datacenters.datacenters.Datacenters`
returns a frame that is expected to satisfy:

  1. **Shape.** With no `state`, one row per county that has a data
     center in the inventory, indexed by (`state`,`county`); with `state`,
     that state's rows indexed by `county`; with `state` and `county`, a
     single column indexed by the column names. The columns are
     `Datacenters.COLUMNS`.

  2. **Names.** `state` and `county` are the `ST` and `COUNTY` values of
     `fips.Counties`, so the frame aligns with `loads` frames.

  3. **Invariants.** `elec_baseload_MW == elec_net_MW == elec_total_MW >=
     0`; all other columns are zero.

  4. **Totals.** The sum of `elec_total_MW` over all counties equals the sum
     over facilities of `Datacenters.load_MW` times `load_factor`.

  5. **Repeatability.** The result depends only on the arguments and the
     checked-in inventory; nothing is downloaded or cached.

What is not promised
--------------------

  - **Coverage**: only facilities with more than 75 MW of current or
    planned power are listed; county totals are lower bounds.

  - **Basis**: reported power mixes IT load and total facility power and is
    a capacity, not an average demand; the default `load_factor` of 1.0 is
    an assumption.

  - **Time**: years before 2026 are rejected; the planned power is assumed
    to be reached as a step in the expected completion year, and facilities
    with no completion year stay at their 2026 power.

  - **Shape**: the load is flat over the year; there is no hourly shape.

  - **Regions**: the balancing authority and interconnection of a
    facility are those of its county, so a facility in a county served by
    several regions gets the county's one region; the balancing authority
    is a FERC market region, not an EIA-930 balancing authority.

  - **Location**: counties are assigned from the inventory coordinates,
    which locate some facilities only to the nearest town (see
    `datacenters/data/README.md`).

  - **Provenance**: the source of the inventory is not yet recorded.

Data
----

  - `elec_total_MW`: data center electric load (MW), the reported power of
    the facilities in the county in the given year times `load_factor`.

  - `elec_baseload_MW`, `elec_net_MW`: equal to `elec_total_MW` (no
    weather-sensitive load or distributed generation is modeled).

  - `elec_heating_MW`, `elec_cooling_MW`, `elec_dg_MW`,
    `nonelec_baseload_MW`, `nonelec_total_MW`, `nonelec_heating_MW`,
    `nonelec_cooling_MW`: always zero.

```mermaid
flowchart LR
    inventory[("data/us_2026.csv")] --> facilities["Datacenters.facilities"]
    geocoder[("Census geocoder")] -.->|"python3 -m datacenters._geocode"| fipscsv[("data/us_2026_fips.csv")]
    fipscsv --> facilities
    counties[("fips.Counties")] --> facilities
    facilities --> Datacenters --> output["County loads"]
```
"""

try:
    import importlib.metadata
    __version__ = importlib.metadata.version("datacenters")
except Exception: # pylint: disable=broad-exception-caught
    __version__ = "dev"

# re-export the public API
from datacenters.datacenters import Datacenters
from datacenters.cli import main
