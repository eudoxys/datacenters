# CLAUDE.md

Guidance for Claude when working in the `eudoxys/datacenters` repository.
General Eudoxys package conventions are in the `eudoxys-package` skill
(github.com/eudoxys/claude); this file records only what is specific to
this package.

## What this is

`datacenters` provides the electric load of large (over 40 MW) US data
centers by county and year (2018 on), from checked-in yearly facility
inventories, in the column layout of `loads.industry.Industry`. Python 3.12,
pre-alpha (version `26.12.0`). Input: the
yearly inventories `datacenters/data/us_2018.csv` to `us_2026.csv`, generated from Epoch
AI's *AI data centers* database (CC BY 4.0) by `datacenters/_history.py`,
plus the sites of the curated `datacenters/data/supplement.csv`.
Output: `Datacenters(state,county,year,load_factor,loadshape,weather,refresh)`, a
`pd.DataFrame`; by default it includes a weather-dependent cooling load
(`datacenters/cooling.py`).

- Docs site: https://www.eudoxys.com/datacenters (pdoc from docstrings)
- Maintainer: David P. Chassin <dchassin@eudoxys.com>
- CLI entry point: `datacenters` -> `datacenters.cli:main`

## Where things are

- `MANIFEST.md`: map of every file, a task index, and what not to read.
  Read it first instead of listing folders.
- `DESIGN.md`: design of the weather-dependent cooling load (#8 part 2),
  the load years, and the inventory sources and cutoff; draft 6, agreed and
  implemented (decisions 16-20 are of 2026-12-28).
  Read it before working on
  cooling, weather or PUE, follow its decisions once agreed, and ask
  before departing from one. What exists is described by the docstrings.

Sibling Eudoxys dependencies: `cache` (`Cache`, files of the county loads),
`fips` (`Counties()` for county names and
FIPS codes) and `weather` (`Weather(state,county,year)` for hourly county
temperature and humidity; NSRDB years need `~/.nsrdb/credentials.json`), and
`eia` (`Form861Sales`, only to build `data/industrial_datacenters.csv`). The output is meant to align with `loads` frames, but `loads`
is not a dependency.

## Core conventions

- `Datacenters` subclasses `pd.DataFrame` and does its work in `__init__`,
  like `loads.industry.Industry`: no selection → index (`state`,`county`);
  `state` → index `county`; `state` and `county` → one column named
  `COUNTY_ST` (`Datacenters.column_name`, e.g. `Shelby_TN`) indexed by the
  column names. Any frame with one column per county names them
  `COUNTY_ST`.
- Columns are `Datacenters.COLUMNS`, the `loads` names
  `{elec|nonelec}_{baseload|cooling|heating|total|dg|net}_MW`. Only
  `elec_baseload/cooling/net/total_MW` are nonzero:
  `elec_total_MW == elec_net_MW == elec_baseload_MW + elec_cooling_MW`.
  With `weather=False`, `elec_cooling_MW` is zero and the other three are
  equal (the IT load).
- `state`/`county` are `fips.Counties` `ST`/`COUNTY` values; validate
  against `fips` and raise `ValueError` for unknown names. A valid place with
  no data center returns an empty frame or zero load, not an error.
- `Datacenters.facilities` adds `balancing_authority` and
  `interconnection` from the county's `fips.Counties` `REGION` and
  `SYSTEM`. `REGION` is a FERC market region, not an EIA-930 balancing
  authority; say so wherever it is called a balancing authority.
- `Datacenters.inventory_path(year)` selects the inventory: `us_YYYY.csv`
  of the year for 2018-2025 (`FIRST_YEAR` to `VINTAGE - 1`), and
  `INVENTORY` (`us_2026.csv`) from `VINTAGE` on. Earlier years raise
  `ValueError`.
- The load of a facility in a year is `Datacenters.load_MW`: current power,
  or planned power from the completion year on (a step; an assumption).
- Without `loadshape`, values are annual averages (no time index). A
  `loadshape` (forms as in `loads.industry.Industry`) multiplies the IT
  load of `year`, and cooling follows each hour's weather: one county
  gives the `Datacenters.COLUMNS`; otherwise one `elec_total_MW` column
  per county (`COUNTY_ST`). The CLI reads it from a CSV file
  (`-L|--loadshape`). Invalid `loadshape` raises `ValueError` (not
  `assert`, unlike `loads`).
- Cooling: facility load is IT load times an hourly PUE
  (`datacenters.cooling`). `weather=None` (default) is the NSRDB weather
  of `year`, or of `cooling.NSRDB_LATEST_YEAR` for later years; a year,
  `"reference"`, a frame, a CSV path, or a `COUNTY_ST` dict select other
  weather; `False` gives IT only. CLI `-W|--weather`. `load_factor`
  scales IT load only. Weather is downloaded and cached by `weather`,
  only for counties with facilities.
- Cache: the hourly load of each county (load factor 1.0, weather calendar) is
  in `ST/COUNTY/D_{year}_W_{weather_year}.csv.gz` (NSRDB) or
  `D_{year}_W.csv.gz` (reference), package `datacenters`, version
  `datacenters.datacenters._version` (`DESIGN.md` decisions 19-19d).
  `weather=False`, caller weather and changed parameters are not cached.
  A new model input that the name does not identify goes in
  `Datacenters._model`.
- `Datacenters.industrial_MWh(year)` gives the data center energy in EIA-861
  industrial sales by state (`DESIGN.md` decision 20). `eudoxys/loads` uses it:
  don't change its name, index or units without a change there. It is not an
  input of the loads or their cache.
- Fast tests never download weather: `_test/conftest.py` replaces
  `cooling.get_weather` with synthetic weather unless a test is marked
  `network`. New tests that need the IT-only invariants pass
  `weather=False`.

## Style

4-space indent, no space after commas in argument lists, f-string logging
(as in `loads`).

## Build, test, docs

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip && pip install -e . pytest
pytest                     # under a minute; one test calls the Census geocoder
pytest -m "not network"    # offline
pytest --cov      # with coverage (pip install pytest-cov; config in pyproject.toml)
make docs
```

CI (`validate.yaml`) installs non-editable and runs all tests with coverage.

## Known rough edges (don't "fix" silently; mention or ask)

- The inventories cover facilities tracked by Epoch AI and the sites of
  `supplement.csv`; planned power in past years uses data retrieved
  2026-12-28 (hindsight). Both are stated in the package docstring.
- Two facilities geocode to a county other than the one reported (Meta
  Hyperion, CoreWeave Helios); `facilities.csv` keeps the geocoded county
  (#4).
- Power is IT power. The facility load is modeled from a peak PUE: Epoch
  AI's `Facility Power MW` over IT power (regenerated 2026-12-28), else
  Epoch AI's default (1.2 hyperscaler, 1.4 other). `epoch.ai` was
  reachable with `curl` from Claude sessions on 2026-12-25 and 2026-12-28, but
  not before; if it is not, the maintainer runs `_history.py` locally.
  CoreWeave Chester VA's planned peak PUE (1.74) looks like an
  Epoch AI inconsistency, kept as published (data README) (#5).
- The default `load_factor` of 1.0 and the step at the completion year are
  assumptions with no authoritative source (#7).
- Cooling types are curated for 44 of 109 facilities, including all 22 of
  Google's (#21); the others borrow the nearest curated type. 40 of them
  now borrow from a Google site, which puts most Ohio and Virginia sites on
  `water_chiller` whatever their operator's design.
- `cooling.NSRDB_LATEST_YEAR` (2024) is a constant, not probed; update it
  when the NSRDB adds a year.
- The modeled seasonal PUE swing of cooling-tower sites is several times
  Google's reported swing (`_validate/README.md`); parameters are not
  fitted (`DESIGN.md` decision 12).
- Epoch AI facilities use December 31 power for the whole year in
  2018-2025, which
  overstates the average load of a year of growth (#6).
- `supplement.csv` mixes bases: average IT load (Google, Meta, Amazon,
  Microsoft, Apple) and IT capacity (Digital Realty, CyrusOne, Switch, NSA).
  Google, Amazon and Microsoft values are estimates from utility sales
  (EIA-861). The data README lists the held values and the known gaps.
- On campuses with Epoch AI buildings, the supplement holds the older part
  at its last value before those buildings had power (`DESIGN.md` 17b).
- Some listed sites are also in EIA-861 industrial sales. `eudoxys/loads` takes
  out the energy in `data/industrial_datacenters.csv`, a lower limit. Unlisted
  data centers belong in its commercial load (eudoxys/loads#92). The
  boundary is the list, not a size.
- Most sites of `supplement.csv` have no curated `Cooling`: a type there
  would be borrowed by facilities nearby and change their loads.
- Core42 Lake Mariner has equal IT and facility power in Epoch AI (58 MW), so
  its facility power is left blank and the default peak PUE applies.

## Working rules

- `datacenters/data/us_YYYY.csv` are generated by
  `python3 -m datacenters._history`, with a `FIPS` column copied from
  `facilities.csv`. `facilities.csv` (names, owners, locations,
  coordinates, county FIPS) is curated; `python3 -m datacenters._geocode`
  fills only its empty `FIPS` cells (`--refresh` redoes all and overwrites
  hand corrections). Sites that Epoch AI does not track go in
  `supplement.csv` with a public site-level source. Regenerate the yearly files and update the data README
  whenever `facilities.csv` or the Epoch AI download changes. Credit Epoch AI and keep
  the CC BY 4.0 notice in `datacenters/data/README.md`.
- `datacenters/data/industrial_datacenters.csv` is generated by
  `python3 -m datacenters._industrial` from the same EIA-861 sales as
  `supplement.csv`. Update both together, and the table in the data README.
- When an inventory, a cooling type, a cooling parameter or the cache file
  format changes, increase `_version` in `datacenters/datacenters.py` and
  update `INPUTS` in `_test/test_cache.py` (its `test_version` fails until
  then).
- When a public signature, column, or output changes, update the module
  docstring example, the package docstring, and `README.md` in the same PR.
- Update `MANIFEST.md` when adding, moving, or deleting files, and run
  `python .github/check_manifest.py`.
- Conventional small test case: `Datacenters("TN","Shelby",year=2028)`.
