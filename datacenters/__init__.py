"""Data center industrial loads by US county

Syntax
------

    datacenters COMMAND [-h] [-d] [-w] [-S STATE] [-C COUNTY]
                [-B BALANCING_AUTHORITY] [-I INTERCONNECTION] [-y YEAR]
                [-l LOAD_FACTOR] [-L LOADSHAPE] [-W WEATHER] [-r]
                [-f {table,csv}]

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

  - `-L|--loadshape LOADSHAPE`: CSV file of a load shape (`print`
    only; default none, a flat load): a header row, then a date/time
    column and one column of load multipliers, passed to `Datacenters` as
    `loadshape`. With `--county` the output has one row per date/time and
    the columns `Datacenters.COLUMNS`; otherwise one `elec_total_MW`
    column per county, named `COUNTY_ST` (e.g., `Shelby_TN`), which `-B`
    and `-I` select.

  - `-r|--refresh`: calculate the county loads again and replace their cache
    files (`print` only). It does not download the weather again.

  - `-S|--state STATE`: state abbreviation, e.g., `TX` (default all states)

  - `-W|--weather WEATHER`: weather of the cooling load (`print` and
    `facilities`): a year (NSRDB actual weather), `reference` (COMstock
    AMY2018, no key needed), `none` (no cooling: the IT load only), or a
    CSV file with a date/time column and the columns `temperature_degF`
    and `humidity_pc`. The default is the NSRDB weather of the year, or
    of the latest NSRDB year for later years (needs an NSRDB key, see
    `eudoxys/weather`). With `facilities`, it sets the `annual_pue`
    column, which `none` leaves out.

  - `-w|--warning`: enable warning messages from python

  - `-y|--year YEAR`: year of the load, 2018 or later (default 2026, the
    inventory vintage)

Errors are reported as a one-line message on stderr with exit code 1; use
`-d|--debug` to get the full traceback instead.

Description
-----------

`datacenters` tracks the location and size of large US data centers and
provides their electric load by county, in the column layout of the
industrial loads of `loads.industry.Industry` (github.com/eudoxys/loads),
which does not include data centers.

Given a year no earlier than 2018, `datacenters.datacenters.Datacenters`
returns a frame that is expected to satisfy:

  1. **Shape.** With no `state`, one row per county that has a data
     center in the inventory of the year, indexed by (`state`,`county`); with `state`,
     that state's rows indexed by `county`; with `state` and `county`, a
     single column named `COUNTY_ST` (e.g., `Shelby_TN`) indexed by the
     column names. Otherwise the columns are `Datacenters.COLUMNS`. With
     `loadshape`, one row per date/time of the load shape, indexed by that
     date/time index; the columns are `Datacenters.COLUMNS` with `state`
     and `county`, and otherwise one `elec_total_MW` column per county
     with a data center, named `COUNTY_ST`.

  2. **Names.** `state` and `county` are the `ST` and `COUNTY` values of
     `fips.Counties`, so the frame aligns with `loads` frames.

  3. **Invariants.**
     `elec_total_MW == elec_net_MW == elec_baseload_MW + elec_cooling_MW`,
     with `elec_cooling_MW >= 0`; the other columns are zero. With `weather=False`, `elec_cooling_MW` is zero, so
     `elec_baseload_MW == elec_net_MW == elec_total_MW`.

  4. **Totals.** Let $I$ be the sum over a county's facilities of
     `Datacenters.load_MW` times `load_factor` (the IT load). Then
     `elec_baseload_MW` is $\\sum_i I_i (1 + f_i)$ and `elec_total_MW` is
     $\\sum_i I_i\\,\\mathrm{PUE}_i$, the annual PUE of each facility
     (`Datacenters.facilities` `annual_pue`) over the hours of `year`
     (`datacenters.cooling`). With `weather=False`, `elec_total_MW` is $I$.
     With a `loadshape`, each row multiplies the IT load by the load shape
     value of that row, and cooling uses the weather of that hour.

  5. **Repeatability.** The result depends only on the arguments, the
     checked-in inventories, and the weather from `eudoxys/weather`, which
     is downloaded and cached by that package (nothing is downloaded with
     `weather=False`, or for counties with no data center). The county loads
     are also cached, or downloaded from the Eudoxys data archive
     (`datacenters.datacenters`, Cache section).

### Power usage effectiveness (PUE)

PUE is the power that a whole data center uses, divided by the power that
its IT equipment (servers, storage and network) uses:

$$\\mathrm{PUE} = \\frac{\\text{facility power}}{\\text{IT power}}$$

A PUE of 1.0 means that all the power goes to the IT equipment. The part
above 1.0 is cooling, and losses in power distribution and backup power
(UPS). For example, a data center with 100 MW of IT load and a PUE of 1.2
draws 120 MW from the grid. A lower PUE means less overhead, not less load.

The inventories give IT power, but the grid supplies facility power, so
`Datacenters` multiplies the IT load by a PUE that it calculates for each
hour:

$$\\mathrm{PUE}(t) = 1 + f + c(t)$$

  - $f$ is the fixed overhead that is not cooling. It is part of
    `elec_baseload_MW`.

  - $c(t)$ is the cooling. It is `elec_cooling_MW`, per MW of IT load. For
    most cooling types it is at its minimum in weather that is cool enough
    for cooling without compressors, and rises to its peak at the hottest hours of the county's
    weather (or the most humid ones, if the cooling type evaporates water).

| Operator class | Fixed overhead $f$ | Minimum $c$ | Lowest PUE | Default peak PUE |
| -------------- | -----------------: | ----------: | ---------: | ---------------: |
| Hyperscaler (Amazon, Apple, Google, Meta, Microsoft, Oracle) | 0.03 | 0.01 | 1.04 | 1.2 |
| Other | 0.06 | 0.02 | 1.08 | 1.4 |

The **peak PUE** is the PUE at the hottest conditions. It sizes the grid
connection. It is Epoch AI's facility power over IT power where the inventory
has both, and otherwise the default above. The **annual PUE** is the average
over the year, weighted by IT load, and it sets the annual energy. It is
lower than the peak PUE, because most hours are cooler. Operators usually
publish an annual PUE, so do not compare it with a peak PUE.
`Datacenters.facilities` gives both, as `peak_pue` and `annual_pue`. For
example, Colossus 1 in 2028 has a peak PUE of 1.25 and an annual PUE of 1.148
with reference weather.

With `weather=False` no PUE is applied, and the loads are the IT load only.
See `datacenters.cooling` for the full model, its parameters and their
sources.

What is not promised
--------------------

  - **Coverage**: the inventories list facilities with more than 40 MW of
    current or planned IT power, from Epoch AI's *AI data centers* database,
    which tracks large AI data centers only, and from public site-level sources
    for sites that Epoch AI does not track (`supplement.csv`). Sites with no
    such source are missing, for example most Amazon and Microsoft campuses and
    Google's Council Bluffs and Lenoir campuses. County totals are lower bounds,
    not a census of US data center load.

  - **Totals by year**: the IT load of all counties (`load_factor` 1.0) is
    1,602 MW for 2018, 1,849 MW for 2019, 2,372 MW for 2020, 2,815 MW for 2021,
    3,277 MW for 2022, 4,092 MW for 2023, 6,009 MW for 2024, and 10,817 MW
    for 2025. Part of the growth is better coverage of recent years. A zero
    load means that no listed facility had IT power, not that the county had
    no data center load.

  - **Hindsight**: in the inventories for past years,
    `Planned Final Power MW` and `Expected Completion Year` come from Epoch
    AI's records and projections as retrieved (2026-12-28), not from what
    was announced in that year, and a facility appears only from its first
    Epoch AI record, which can be later than the start of the site. For the sites of
    `supplement.csv` they are the highest IT power found for a later year.

  - **Basis**: power is IT power capacity and a capacity, not an average
    demand, except for the sites of `supplement.csv` with Basis
    `average` (Google, Meta, Amazon, Microsoft and Apple), whose power is the
    average IT load of a year, so a `load_factor` below 1.0 understates them.
    The default `load_factor` of 1.0 is an assumption, and it
    scales the IT load only (cooling follows from the IT load). The
    facility load adds modeled overhead and cooling: a piecewise-linear
    function of one weather driver per cooling type, anchored to a peak
    PUE (Epoch AI's total facility power over IT power where the inventory
    has it, else Epoch AI's defaults of 1.2 for hyperscalers and 1.4
    otherwise), with assumed fixed overhead, minimum cooling, and
    free-cooling limits (see `datacenters.cooling` for the values and
    their sources). The model is not fitted to measured PUE; see
    `datacenters/_validate/README.md` for a comparison with Google's
    published campus PUE.

  - **Cooling types**: curated for some facilities only (`Cooling` in
    `datacenters/data/facilities.csv`, with citations); the others take
    the type of the nearest facility with a curated type, which can differ
    from their real design.

  - **Time**: load years 2018-2025 use the inventory of that year. The
    power of Epoch AI facilities is that of December 31, so a year of growth
    gets more than its average load. Some values of `supplement.csv` are held
    from another year (`Notes` in the inventory names it). Years before 2018
    are rejected. Years from 2026 use the 2026 inventory (snapshot
    2026-12-28); the planned power is assumed to be reached as a step in the expected completion year, and facilities
    with no completion year stay at their 2026 power.

  - **Shape**: without a `loadshape`, the frames hold annual averages.
    The `loadshape` argument (in the forms of `loads.industry.Industry`)
    multiplies the IT load by a shape the caller supplies; the package
    provides no IT load shape, does not check that a shape averages 1.0,
    and applies the load of the single `year` given to every row.

  - **Weather**: one point per county (`eudoxys/weather`). Load years
    after the latest NSRDB year (2024) have no actual weather, so the
    default places that year (`datacenters.cooling.NSRDB_LATEST_YEAR`) on the load year's
    calendar by month, day, and hour; reference weather is AMY2018. With
    weather supplied by the caller, the design condition still comes from
    the default NSRDB year.

  - **Regions**: the balancing authority and interconnection of a
    facility are those of its county, so a facility in a county served by
    several regions gets the county's one region; the balancing authority
    is a FERC market region, not an EIA-930 balancing authority.

  - **Location**: counties are assigned from the inventory coordinates,
    which locate many facilities only to the nearest town (see
    `datacenters/data/README.md`).

  - **Provenance**: Epoch AI, *AI data centers*
    (https://epoch.ai/data/ai-data-centers, CC BY 4.0), retrieved
    2026-12-28, and, for the sites of `supplement.csv`, EIA-861, operator
    sustainability reports, SEC filings and published statements of site
    power; see `datacenters/data/README.md` for the sources, the method and
    the attribution.

  - **Overlap with `loads`**: some utilities report data centers as
    industrial in EIA-861, to which the industrial load of `loads` is scaled
    (5.2 TWh or more in 2018). `Datacenters.industrial_MWh` gives this energy
    by state and year, and `loads` takes it out of the sales
    (eudoxys/loads#92). It is a lower limit: it has only the data centers found
    in the sales of six utilities. Data centers that are not listed here
    belong in the commercial load of `loads`.

Data
----

  - `elec_baseload_MW`: IT load (reported IT power in the given year times
    `load_factor`, times the load shape value of the row with `loadshape`)
    plus fixed overhead (power distribution and UPS losses) (MW).

  - `elec_cooling_MW`: weather-dependent cooling load (MW); zero with
    `weather=False`.

  - `elec_total_MW`, `elec_net_MW`: `elec_baseload_MW` plus
    `elec_cooling_MW` (no distributed generation is modeled) (MW).

  - `elec_heating_MW`, `elec_dg_MW`, `nonelec_baseload_MW`,
    `nonelec_total_MW`, `nonelec_heating_MW`, `nonelec_cooling_MW`: always
    zero.

```mermaid
flowchart LR
    epoch[("Epoch AI download")] -.->|"python3 -m datacenters._history"| inventory[("data/us_YYYY.csv")]
    geocoder[("Census geocoder")] -.->|"python3 -m datacenters._geocode"| facilitiescsv[("data/facilities.csv")]
    facilitiescsv -.-> inventory
    supplement[("data/supplement.csv")] -.-> inventory
    eia[("EIA-861 sales")] -.->|"python3 -m datacenters._industrial"| industrialcsv[("data/industrial_datacenters.csv")]
    industrialcsv --> industrial["Datacenters.industrial_MWh"]
    inventory --> facilities["Datacenters.facilities"]
    facilitiescsv -->|"Cooling"| facilities
    counties[("fips.Counties")] --> facilities
    weather[("eudoxys/weather")] --> cooling["datacenters.cooling"]
    Datacenters <--> loadcache[("eudoxys/cache")]
    facilities --> Datacenters --> output["County loads"]
    cooling --> Datacenters
```
"""

try:
    import importlib.metadata
    __version__ = importlib.metadata.version("datacenters")
except Exception: # pylint: disable=broad-exception-caught
    __version__ = "dev"

# re-export the public API
from datacenters.datacenters import Datacenters
from datacenters.cooling import Cooling
from datacenters.cli import main
