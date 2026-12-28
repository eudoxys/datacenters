# MANIFEST

Map of the `eudoxys/datacenters` repository. Every tracked file is covered by
one row or glob below; check with `python .github/check_manifest.py`.
Update this file in the same PR that adds, moves, or deletes a file.

## Start here

1. `CLAUDE.md` — conventions and working rules
2. `datacenters/__init__.py` — package docs and public API
3. `datacenters/datacenters.py` — the `Datacenters` class
4. `datacenters/cooling.py` — the cooling load model (`DESIGN.md` has the decisions)
5. `datacenters/data/README.md` — inventory provenance and known issues

## Task index

- Change the load rule or columns: `datacenters/datacenters.py`; its docstring example, `datacenters/__init__.py` Description and Data sections, `README.md`; test in `datacenters/_test/test_datacenters.py`
- Add a CLI option: `datacenters/cli.py`, `datacenters/__init__.py` Syntax section; test in `datacenters/_test/test_cli.py`
- Update the inventories: run `python3 -m datacenters._history --retrieved YYYY-MM-DD` (add new facilities to `datacenters/data/facilities.csv` and fill their `FIPS` with `python3 -m datacenters._geocode` first), update `datacenters/data/README.md`
- Add or update a site that Epoch AI does not track: `datacenters/data/supplement.csv` and `datacenters/data/facilities.csv`, then run `datacenters._history` for that year
- Update the data center energy in EIA-861 industrial sales (used by `eudoxys/loads`): `UTILITIES` in `datacenters/_industrial.py`, run `python3 -m datacenters._industrial`, update `datacenters/data/README.md`, and the same utilities in `datacenters/data/supplement.csv`
- Review results by BA, state, county, and year: `marimo run datacenters/_review/review.py`
- Work on the cooling load, weather, or PUE: `DESIGN.md` first, then `datacenters/cooling.py`; tests in `datacenters/_test/test_cooling.py` (synthetic weather from `datacenters/_test/conftest.py`)
- Curate cooling types: `Cooling` and `Cooling Source` in `datacenters/data/facilities.csv`, check with `python3 -m datacenters._cooling`
- Change the cache file name or format, or an input of the cached loads: `datacenters/datacenters.py` (`_version`, `_cache_name`, `_cached_load`, `_model`); `DESIGN.md` decision 19; test in `datacenters/_test/test_cache.py`
- Validate the cooling model: `python3 datacenters/_validate/cooling.py [reference|YEAR]`, update `datacenters/_validate/README.md`
- Release: `pyproject.toml` version; see the eudoxys-package skill checklist

## Package

| Path | Purpose | Notes |
|---|---|---|
| `datacenters/__init__.py` | package docs, re-exports | pdoc landing page |
| `datacenters/cli.py` | CLI `main()` | entry point `datacenters`; tested by `_test/test_cli.py` |
| `datacenters/datacenters.py` | `Datacenters` county loads and their cache | tested by `_test/test_datacenters.py`, `_test/test_cache.py` |
| `datacenters/cooling.py` | `Cooling` hourly PUE, cooling types, wet bulb, weather | reads `eudoxys/weather`; tested by `_test/test_cooling.py` |
| `datacenters/_cooling.py` | check of curated cooling types | maintenance `__main__`; tested by `_test/test_history.py` |
| `datacenters/_history.py` | yearly inventories from Epoch AI | maintenance `__main__`; generates `data/us_YYYY.csv`; tested by `_test/test_history.py` |
| `datacenters/_geocode.py` | county FIPS of each facility | maintenance `__main__`; fills `FIPS` in `data/facilities.csv`; tested by `_test/test_geocode.py` |
| `datacenters/_industrial.py` | data centers in EIA-861 industrial sales of six utilities | maintenance `__main__` (EIA-861 downloads); generates `data/industrial_datacenters.csv`; read by `Datacenters.industrial_MWh`; tested by `_test/test_industrial.py` |
| `datacenters/.gitignore` | generated-output ignores | |

## Tests

| Path | Purpose | Notes |
|---|---|---|
| `datacenters/_test/README.md` | how to run tests | |
| `datacenters/_test/conftest.py` | synthetic weather and temporary cache for tests not marked `network` | |
| `datacenters/_test/test_datacenters.py` | `Datacenters` contract | fast, offline |
| `datacenters/_test/test_cache.py` | cache of the county loads | fast, offline; stores the digest of the cached inputs |
| `datacenters/_test/test_cooling.py` | `datacenters.cooling` | fast, offline; two tests marked `network` |
| `datacenters/_test/test_history.py` | `_history.py` facility power, `_cooling.py` check | fast, offline |
| `datacenters/_test/test_industrial.py` | `Datacenters.industrial_MWh`, `_industrial.py` and its table | fast, offline; one test marked `network` |
| `datacenters/_test/test_cli.py` | CLI | fast, offline |
| `datacenters/_test/test_geocode.py` | Census geocoder | marked `network` |

## Review

| Path | Purpose | Notes |
|---|---|---|
| `datacenters/_review/README.md` | how to run the review notebooks | |
| `datacenters/_review/review.py` | marimo notebook: facilities and loads by BA, state, county, year | needs `marimo`, `plotly`; not run by CI |

## Validation

| Path | Purpose | Notes |
|---|---|---|
| `datacenters/_validate/README.md` | cooling model validation: inputs, procedure, results | |
| `datacenters/_validate/cooling.py` | marimo notebook and script: modeled vs Google campus PUE | writes gitignored `cooling_results.csv`; not run by CI |
| `datacenters/_validate/google_pue_2025.csv` | Google 2025 US campus quarterly and TTM PUE | curated from datacenters.google/efficiency |

## Data

| Path | Purpose | Notes |
|---|---|---|
| `datacenters/data/README.md` | sources, license, columns, method, summary, known issues | |
| `datacenters/data/facilities.csv` | name, owner, location, coordinates, county FIPS, cooling type of each facility | curated (`FIPS` filled by `datacenters/_geocode.py`; `Cooling` checked by `datacenters/_cooling.py`); 109 rows |
| `datacenters/data/supplement.csv` | sites that Epoch AI does not track, by year, with sources | curated; read by `datacenters/_history.py` |
| `datacenters/data/industrial_datacenters.csv` | data center energy (MWh) in EIA-861 industrial sales by year, state and utility, 2018-2025 | generated by `datacenters/_industrial.py`; read by `Datacenters.industrial_MWh`, which `eudoxys/loads` uses |
| `datacenters/data/us_20*.csv` | yearly facility inventories, 2018-2026 | generated by `datacenters/_history.py`; 24-109 rows; read by `Datacenters`, selected by `Datacenters.inventory_path` |

## Repository

| Path | Purpose | Notes |
|---|---|---|
| `README.md` | user overview | |
| `CLAUDE.md` | assistant guidance | |
| `DESIGN.md` | cooling-load design (#8 part 2), load years, inventory sources and cutoff, industrial-billed table | implemented |
| `MANIFEST.md` | this file | |
| `CONTRIBUTING.md` | contributor guide | approved-issue rule |
| `TODO.md` | roadmap | |
| `pyproject.toml` | packaging | version here |
| `requirements.txt` | dependencies | |
| `Makefile` | `make docs`, `make test` | |
| `LICENSE` | MIT | |
| `COPYRIGHT.md` | copyright holders | |
| `.gitignore` | GitHub Python template | |
| `.gitattributes` | line endings | |
| `.github/workflows/*.yaml` | CI: tests, docs, approved-issue check, issue assignment | |
| `.github/check_manifest.py` | checks this file | |

## Don't read

`docs/` (generated), `.venv/`, `htmlcov/`, `__marimo__/` (notebook session files).
