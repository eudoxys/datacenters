Review notebooks
----------------

Notebooks for looking over the inventory and the loads `Datacenters`
produces. They are not tests and are not run by CI.

From the repository root:

	pip install -e . marimo plotly
	marimo run datacenters/_review/review.py

Use `marimo edit` in place of `marimo run` to change the notebook.

## `review.py`

Facilities and their load, selected by balancing area (BA), state, county,
and year.

- **Selectors:** BA, state, and county (each with "All"; state choices
  follow the BA, county choices follow the state), and year from
  `Datacenters.FIRST_YEAR` (2018) to two years after the last
  `Expected Completion Year` (default `Datacenters.VINTAGE`, 2026).
- **Summary:** number of facilities (operational and under construction),
  counties and states; total load in the year and its split between
  operational and under-construction facilities; the largest facility; the
  number of facilities with no load in the year.
- **Data** tab: one row per facility, sorted by load, with owner, category,
  BA, state, county, location, reported current and planned power,
  expected completion year, and `Load MW` (`elec_total_MW` of
  `Datacenters.facilities`).
- **Plot** tab: a pie chart of the load in the year with one segment per
  data center (blue: operational; orange: under construction). Segments of
  at least 4% are labeled; hover a segment for its name, owner, county and
  load. Facilities with no load in the year are left out.

Caveats:

- BA is the `fips.Counties` `REGION` of the facility's county: FERC market
  regions plus the CA balancing authorities `IID` and `LADWP`, assigned by
  majority population (by state outside CA, IL and NV). It is not an
  EIA-930 balancing authority.
- Loads use the default load factor of 1.0 (an assumption; #7).
