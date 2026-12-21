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

No credentials are needed and nothing is cached. All tests but one use the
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
`fips` county; the completion-year rule and the load factor; empty or zero results
for places without data centers; the `COUNTY_ST` column name of a single county;
`loadshape` rollout from a frame and a dict (index, columns, repetition
and truncation of `shape`) for one county and as one column per county; `ValueError` for invalid arguments; and
`RuntimeError` for a missing or unknown `FIPS` code; and a `FIPS` code
from `fips.Counties` on every row of `us_2018.csv` to `us_2026.csv`.

	pytest datacenters/_test/test_datacenters.py

test_cli.py
-----------

Fast, offline. Checks the `print` and `facilities` commands, the
`-B|--balancing-authority` and `-I|--interconnection` selections, the
`-L|--loadshape` file (one county, one column per county, region
selection of columns, bad files), the CSV
and table formats, and the one-line error message and exit code.

	pytest datacenters/_test/test_cli.py

test_geocode.py
---------------

Networked (`network` marker). Checks that the Census geocoder puts Memphis
TN in Shelby County (`47157`).

	pytest datacenters/_test/test_geocode.py
