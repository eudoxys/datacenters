Testing
-------

From the repository root:

	python3.12 -m venv .venv
	. .venv/bin/activate
	python3 -m pip install --upgrade pip
	pip install -e . pytest
	pytest

Coverage (settings in `pyproject.toml` under `[tool.coverage.*]`):

	pip install pytest-cov
	pytest --cov --cov-report=term --cov-report=html   # report in htmlcov/

CI runs the tests with coverage; the report for `main` is published at
https://www.eudoxys.com/datacenters/coverage/. Coverage is informational.

Fast tests need no credentials: `conftest.py` replaces
`datacenters.cooling.get_weather` with synthetic weather (a seasonal and
daily temperature cycle) for every test not marked `network`, and gives these
tests a temporary cache folder and no archive. Set `DATACENTERS_CACHEDIR` to
the cache folder of the `network` tests (default: the folder of the `cache`
package). All tests but one use the
checked-in inventory and run in a few seconds. `test_geocode.py` calls the
US Census Bureau geocoder once and is marked `network`; skip it offline
with

	pytest -m "not network"

test_datacenters.py
-------------------

Fast, offline. Checks the `Datacenters` contract on the checked-in
inventory: index and columns for all, state, and county selections; state
and county names match `fips.Counties`; electric columns equal and
nonnegative and the others zero; county totals add up to the facility
loads; facility balancing authority and interconnection match the
`fips` county; the inventory of each past year (2018-2025) and its weather
year; the completion-year rule and the load factor; empty or zero results
for places without data centers; the sites of `supplement.csv` in every
year, the value of The Dalles, and the 40 MW cutoff; the `COUNTY_ST` column name of a single county;
`loadshape` rollout from a frame and a dict (index, columns, repetition
and truncation of `shape`) for one county and as one column per county; `ValueError` for invalid arguments; and
`RuntimeError` for a missing or unknown `FIPS` code; with weather, the
cooling invariants (total = net = baseload + cooling), unchanged frame
shapes, baseload as IT load plus overhead, county totals equal to the
IT-weighted annual PUE, the load factor applied to IT load, hourly loads
whose mean is the annual average, per-county hourly columns, the load
shape multiplying IT load, caller weather (frame, file, dict), the weather
year in `attrs`, invalid weather, no weather read for places without data
centers, curated and borrowed cooling types, and peak PUE from facility
power or the defaults; and a `FIPS` code
from `fips.Counties` on every row of `us_2018.csv` to `us_2026.csv`.

	pytest datacenters/_test/test_datacenters.py

test_cache.py
-------------

Fast, offline. Checks the cache of the county loads: file names, content on
the calendar of the weather year, the same result with an empty cache, a full
cache and a refresh, no weather read with a full cache, one file for all load
factors and load shapes, replacement of damaged files, `Datacenters.CACHEDIR`,
and no file for loads that the name cannot identify. `test_version` fails when
an input of the cached loads changes: increase
`datacenters.datacenters._version`, then update `INPUTS`.

	pytest datacenters/_test/test_cache.py

test_cooling.py
---------------

Fast, offline (synthetic weather), except two tests marked `network`.
Checks Stull's wet-bulb fit (check value, wet bulb below dry bulb,
clipping), the operator classes, the cooling-type table, placing weather on
another calendar (February 29, naive times, missing hours), the bounds of
the cooling overhead (minimum, peak, free cooling all year, no economizer),
errors for an inconsistent peak PUE or unknown type, the `Cooling` frame
(columns, leap year, PUE = 1 + overhead + cooling, weather year), and
caller weather (frame, CSV file, errors; the design condition stays on the
NSRDB year). The `network` tests download reference weather for Shelby
County TN (OEDI, a few seconds), and, only with `~/.nsrdb/credentials.json`,
the latest NSRDB year.

	pytest datacenters/_test/test_cooling.py

test_history.py
---------------

Fast, offline. Runs `datacenters._history` on a synthetic Epoch AI folder
and checks the `Facility Power MW` and `Planned Facility Power MW` columns
(and blanks when Epoch AI gives no `Power (MW)`), and runs the
`datacenters._cooling` check of the curated cooling types. Also checks
`data/supplement.csv` handling: average and capacity rows, errors, and
overlap with Epoch AI.

	pytest datacenters/_test/test_history.py

test_industrial.py
------------------

Fast, offline, except one test marked `network`. Checks
`Datacenters.industrial_MWh` (sum by state, the last year after the table, an
empty series and a warning before it, states with no row), the build of the
table from synthetic EIA-861 sales, and that the checked-in table agrees with
`UTILITIES`. The `network` test builds the 2022 rows from EIA-861 (one file,
a few seconds) and compares them with the table.

	pytest datacenters/_test/test_industrial.py

test_cli.py
-----------

Fast, offline. Checks the `print` and `facilities` commands, the
`-B|--balancing-authority` and `-I|--interconnection` selections, the
`-L|--loadshape` file (one county, one column per county, region
selection of columns, bad files), the `-W|--weather`
option (`none`, `reference`, a year, a CSV file, the default, a missing
file), the `annual_pue` of `facilities`, `-r|--refresh`, the CSV and table formats, and the one-line error message and exit code.

	pytest datacenters/_test/test_cli.py

test_geocode.py
---------------

Networked (`network` marker). Checks that the Census geocoder puts Memphis
TN in Shelby County (`47157`).

	pytest datacenters/_test/test_geocode.py
