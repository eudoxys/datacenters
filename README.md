[![Validation](https://github.com/eudoxys/datacenters/actions/workflows/validate.yaml/badge.svg)](https://github.com/eudoxys/datacenters/actions/workflows/validate.yaml)
[![Documentation](https://github.com/eudoxys/datacenters/actions/workflows/deploy-pages.yaml/badge.svg)](https://github.com/eudoxys/datacenters/actions/workflows/deploy-pages.yaml)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fwww.eudoxys.com%2Fdatacenters%2Fcoverage%2Fbadge.json)](https://www.eudoxys.com/datacenters/coverage/)

Data center industrial loads by US county

`datacenters` tracks the location and size of large (over 75 MW) US data
centers and provides their electric load by county and year, in the column
layout of the industrial loads of [`loads`](https://github.com/eudoxys/loads),
which does not include data centers. It is meant for power-system planning
studies that need to add large data center loads to county loads.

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

No credentials are needed. One test calls the US Census Bureau geocoder;
see [`datacenters/_test/README.md`](datacenters/_test/README.md).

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

Nothing is cached.

# Examples

## Command line

    datacenters print -S TX -y 2028 -f csv

outputs

    county,elec_baseload_MW,elec_net_MW,elec_total_MW,nonelec_baseload_MW,nonelec_total_MW,elec_heating_MW,elec_cooling_MW,elec_dg_MW,nonelec_heating_MW,nonelec_cooling_MW
    Armstrong,1006.0,1006.0,1006.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Bell,178.0,178.0,178.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Bexar,128.0,128.0,128.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Denton,282.0,282.0,282.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Ellis,257.0,257.0,257.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Hale,168.0,168.0,168.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Milam,857.0,857.0,857.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Mitchell,207.0,207.0,207.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Motley,132.0,132.0,132.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Shackelford,1400.0,1400.0,1400.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    Taylor,1496.0,1496.0,1496.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

Select by balancing authority (`-B`, a FERC market region from
`fips.Counties` `REGION`) or interconnection (`-I`, `fips.Counties`
`SYSTEM`):

    datacenters print -B PJM -y 2028 -f csv

outputs

    state,county,elec_baseload_MW,elec_net_MW,elec_total_MW,nonelec_baseload_MW,nonelec_total_MW,elec_heating_MW,elec_cooling_MW,elec_dg_MW,nonelec_heating_MW,nonelec_cooling_MW
    OH,Fairfield,137.0,137.0,137.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Franklin,2478.0,2478.0,2478.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Trumbull,214.0,214.0,214.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Wood,422.0,422.0,422.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    PA,Columbia,169.0,169.0,169.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    PA,Lancaster,92.0,92.0,92.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Chesterfield,113.0,113.0,113.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Henrico,658.0,658.0,658.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Loudoun,77.0,77.0,77.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Prince William,586.0,586.0,586.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

Roll out the loads with a load shape from a CSV file (a date/time column
and one column of multipliers); without `-C`, there is one column per
county, named `COUNTY_ST`:

    datacenters print -S VA -B PJM -y 2028 -L shape.csv

## Python

    from datacenters import Datacenters
    print(Datacenters("TN","Shelby",year=2028,load_factor=0.8))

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

    print(Datacenters("TN","Shelby",year=2028,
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
named `COUNTY_ST` (e.g., `Shelby_TN`). The package provides no data center
load shape; the caller supplies it.

## Acknowledgments

- This work was authored in part for the U.S. Department of Energy (DOE) by the National Laboratory of the Rockies under Contract No. DE-AC36-08GO28308 through a grant from the Grid Controls and Communications Devision and by Lawrence Livermore National Laboratory under Contract DE-AC52-07NA27344 through a grant from the Advanced Grid Modeling Program.
