[![Validation](https://github.com/eudoxys/datacenters/actions/workflows/validate.yaml/badge.svg)](https://github.com/eudoxys/datacenters/actions/workflows/validate.yaml)
[![Documentation](https://github.com/eudoxys/datacenters/actions/workflows/deploy-pages.yaml/badge.svg)](https://github.com/eudoxys/datacenters/actions/workflows/deploy-pages.yaml)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fwww.eudoxys.com%2Fdatacenters%2Fcoverage%2Fbadge.json)](https://www.eudoxys.com/datacenters/coverage/)

Data center industrial loads by US county

`datacenters` tracks the location and size of large (over 40 MW) US data
centers and provides their electric load by county and year, in the column
layout of the industrial loads of [`loads`](https://github.com/eudoxys/loads),
which does not include data centers. It is meant for power-system planning
studies that need to add large data center loads to county loads.

Load years start in 2018. Each year from 2018 to 2025 uses the inventory of
that year (power on December 31), and 2026 and later years use the 2026
inventory. The inventories contain the facilities with more
than 40 MW of IT power that Epoch AI tracks and, from other public sources,
large sites that it does not track, such as Google at The Dalles. They are
not a census.
The total IT load is 1,602 MW for 2018, 1,849 MW for 2019, 2,372 MW for 2020,
2,815 MW for 2021, 3,277 MW for 2022, 4,092 MW for 2023, 6,009 MW for 2024,
and 10,817 MW for 2025.

By default the load includes a weather-dependent cooling load: the IT load
times an hourly PUE driven by the county's weather from
[`weather`](https://github.com/eudoxys/weather), reported as
`elec_baseload_MW` (IT plus fixed overhead) and `elec_cooling_MW`. The
default weather is NSRDB actual weather, which needs an NSRDB key in
`~/.nsrdb/credentials.json` (run `weather register`). Use `-W reference`
(`weather="reference"`) for reference weather with no key, or `-W none`
(`weather=False`) for the IT load only. The model is described in
[`DESIGN.md`](DESIGN.md) and `datacenters.cooling`.

## Cache

The hourly county loads are kept in the
[`cache`](https://github.com/eudoxys/cache) package, in
`datacenters/VERSION/ST/COUNTY/`:

- `D_YEAR_W_WEATHERYEAR.csv.gz` for NSRDB weather, e.g.,
  `TN/Shelby/D_2028_W_2024.csv.gz`
- `D_YEAR_W.csv.gz` for reference weather

A file that is not in the cache folder is downloaded from the Eudoxys data
archive if the archive has it. In that case no NSRDB key is needed. Otherwise
the load is calculated and saved. Use `-r` (`refresh=True`) to calculate the
loads again. Loads with `-W none` or with your own weather are not cached.

## Use with `loads`

`loads` adds the data centers listed here as its `datacenter` sector. Two parts
of its other sectors also have data center load (eudoxys/loads#92):

- **Industrial.** Some utilities report data centers as industrial customers
  in EIA-861, and `loads` scales its industrial load to those sales. In 2018
  this is 5.2 TWh or more, at Google and Amazon sites in Oregon, Google sites
  in Oklahoma and South Carolina, and the Microsoft site in Wyoming.
  `Datacenters.industrial_MWh(year)` gives this energy by state, and `loads`
  takes it out of the sales. It is a lower limit, because other utilities can
  have data centers in the same class.
- **Commercial.** `loads` contains server rooms in offices, and some data
  centers in the CBECS "other" buildings. Data centers that are not listed
  here belong in the commercial load. The boundary is the list, not a size.

If the sum is calibrated to utility sales or to balancing authority demand,
hold the data center load fixed.

# Documentation

See https://www.eudoxys.com/datacenters

# Installation

Install using Eudoxys Package Manager:

    pip install --upgrade eudoxys
    epm install datacenters

Install using `pip`:

    pip install git+https://github.com/eudoxys/datacenters

# Maintenance

## Update docs

    make docs

## Run tests

    pip install -e . pytest
    pytest

Fast tests use synthetic weather and need no credentials. Tests marked
`network` call the US Census Bureau geocoder and download reference weather;
the NSRDB test runs only with an NSRDB key. See
[`datacenters/_test/README.md`](datacenters/_test/README.md).

## Test coverage

    pip install pytest-cov
    pytest --cov --cov-report=html   # report in htmlcov/

CI measures coverage on every push and pull request to `main` (job summary
and `coverage-report` artifact of the Validation workflow). The report for
`main` is published at https://www.eudoxys.com/datacenters/coverage/ and feeds
the Coverage badge above.

## Update the inventory

The yearly inventories `datacenters/data/us_YYYY.csv` are generated from the
Epoch AI *AI data centers* download. Regenerate them and update
[`datacenters/data/README.md`](datacenters/data/README.md):

    python3 -m datacenters._history --retrieved YYYY-MM-DD

If it names a facility that is not yet in `datacenters/data/facilities.csv`,
add a row for it with the `FIPS` cell empty, fill in the county code from
the coordinates, and run the first command again:

    python3 -m datacenters._geocode

Sites that Epoch AI does not track are in
`datacenters/data/supplement.csv`, one row per site and year. Update it each
year when the EIA-861 data and the operators' reports are published.

The cooling types of the facilities are curated in the `Cooling` and
`Cooling Source` columns of `facilities.csv`; check them with

    python3 -m datacenters._cooling

Weather is downloaded and cached by the `weather` package.

If an inventory, a cooling type or a cooling parameter changes, the cached
loads change too. Then increase `_version` in `datacenters/datacenters.py` and
update `INPUTS` in `datacenters/_test/test_cache.py`, which fails until this is
done. If the Eudoxys data archive has `datacenters` files, rebuild them for the
release, because the archive has no versions.

## Validate the cooling model

    python3 datacenters/_validate/cooling.py [reference|YEAR]

compares the modeled PUE of Google's US campuses with Google's published
values; see [`datacenters/_validate/README.md`](datacenters/_validate/README.md).

# Examples

## Command line

    datacenters print -S TX -y 2028 -W none -f csv

outputs

    county,elec_baseload_MW,elec_net_MW,elec_total_MW,nonelec_baseload_MW,nonelec_total_MW,elec_heating_MW,elec_cooling_MW,elec_dg_MW,nonelec_heating_MW,nonelec_cooling_MW
    Armstrong,1006.0,1006.0,1006.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Bell,178.0,178.0,178.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Bexar,250.0,250.0,250.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Denton,342.0,342.0,342.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Ellis,257.0,257.0,257.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Hale,168.0,168.0,168.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Milam,857.0,857.0,857.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Mitchell,207.0,207.0,207.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Motley,132.0,132.0,132.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Shackelford,1400.0,1400.0,1400.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Tarrant,128.4,128.4,128.4,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Taylor,1496.0,1496.0,1496.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

Get a past year from the inventory of that year:

    datacenters print -S VA -y 2024 -W none -f csv

outputs

    county,elec_baseload_MW,elec_net_MW,elec_total_MW,nonelec_baseload_MW,nonelec_total_MW,elec_heating_MW,elec_cooling_MW,elec_dg_MW,nonelec_heating_MW,nonelec_cooling_MW
    Chesterfield,27.0,27.0,27.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Henrico,194.0,194.0,194.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Loudoun,374.7,374.7,374.7,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Mecklenburg,114.0,114.0,114.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Prince William,172.0,172.0,172.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

Select by balancing authority (`-B`, a FERC market region from
`fips.Counties` `REGION`) or interconnection (`-I`, `fips.Counties`
`SYSTEM`):

    datacenters print -B PJM -y 2028 -W none -f csv

outputs

    state,county,elec_baseload_MW,elec_net_MW,elec_total_MW,nonelec_baseload_MW,nonelec_total_MW,elec_heating_MW,elec_cooling_MW,elec_dg_MW,nonelec_heating_MW,nonelec_cooling_MW
    IL,Cook,93.8,93.8,93.8,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    IL,DeKalb,62.5,62.5,62.5,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    IL,DuPage,68.0,68.0,68.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    NJ,Cumberland,50.0,50.0,50.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Fairfield,137.0,137.0,137.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Franklin,2532.9,2532.9,2532.9,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Trumbull,214.0,214.0,214.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Wood,422.0,422.0,422.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    PA,Columbia,169.0,169.0,169.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    PA,Lancaster,92.0,92.0,92.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Chesterfield,113.0,113.0,113.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Henrico,787.3,787.3,787.3,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Loudoun,451.7,451.7,451.7,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Mecklenburg,205.4,205.4,205.4,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Prince William,586.0,586.0,586.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

Roll out the loads with a load shape from a CSV file (a date/time column
and one column of multipliers); without `-C`, there is one column per
county, named `COUNTY_ST`:

    datacenters print -S VA -B PJM -y 2028 -L shape.csv -W none

## Python

    from datacenters import Datacenters
    print(Datacenters("TN","Shelby",year=2028,load_factor=0.8,weather=False))

outputs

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

Roll out the load of one county with a load shape (a one-column frame with
a date/time index, or a dict of `shape`, `start`, `end`, and `freq`, as in
`loads.industry.Industry`):

    print(Datacenters("TN","Shelby",year=2028,weather=False,
        loadshape=pd.DataFrame(
            data=[0.9,1.0,1.1,1.0],
            index=pd.date_range(
                start="2028-07-01 00:00:00+0000",
                end="2028-07-01 03:00:00+0000",
                freq="1h",
                )))[["elec_baseload_MW","elec_net_MW","elec_total_MW"]])

outputs

                               elec_baseload_MW  elec_net_MW  elec_total_MW
    2028-07-01 00:00:00+00:00            1904.4       1904.4         1904.4
    2028-07-01 01:00:00+00:00            2116.0       2116.0         2116.0
    2028-07-01 02:00:00+00:00            2327.6       2327.6         2327.6
    2028-07-01 03:00:00+00:00            2116.0       2116.0         2116.0

Without a county, the result has one `elec_total_MW` column per county,
named `COUNTY_ST` (e.g., `Shelby_TN`). The package provides no IT load
shape; the caller supplies it.

With the cooling load, using reference weather:

    print(Datacenters("TN","Shelby",year=2028,weather="reference").round(1))

outputs the annual averages (IT load 2,116 MW, annual PUE 1.169)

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

The hourly load of each county is cached (see [Cache](#cache)).

A flat `loadshape` over the hours of the year gives the hourly load, with
cooling following each hour's weather.

## Acknowledgments

- This work was authored in part for the U.S. Department of Energy (DOE) by the National Laboratory of the Rockies under Contract No. DE-AC36-08GO28308 through a grant from the Grid Controls and Communications Devision and by Lawrence Livermore National Laboratory under Contract DE-AC52-07NA27344 through a grant from the Advanced Grid Modeling Program.
