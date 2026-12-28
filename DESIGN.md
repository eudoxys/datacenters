# eudoxys/datacenters — package design (draft 6)

Status: implemented; draft 6, 2026-12-28, adds the industrial-billed table
(decision 20, eudoxys/loads#94). Draft 5, 2026-12-28, adds the load years, the sites
that Epoch AI does not track, and the 40 MW cutoff (decisions 14b and 16-18).
Draft 4, 2026-12-21; open questions 1-6 of draft 1 answered by the
maintainer 2026-12-21 (decisions 1, 5b, 5c, 8, 12b, 13, 14); open questions
1-2 of draft 2 answered 2026-12-21 (decisions 1b, 15, liquid-cooling limits
under Cooling types). Agreed (merged in #18) and implemented in
`datacenters/cooling.py`, 2026-12-21, with one deviation noted in the
dependency table: the latest NSRDB year is a constant. The inventories
were regenerated with `Facility Power MW` on 2026-12-25. Load years
2018-2025 were added on 2026-12-28 (decision 16, #6), and sites from
sources other than Epoch AI and the 40 MW cutoff on the same day (decisions
17 and 18, #25). The flat load, the `loadshape` argument and the
`COUNTY_ST` column names (#8 part 1, PR #17) are described in the
docstrings, which are authoritative for what exists.

## Purpose

`datacenters` gives the electric load of large (over 40 MW) US data centers
by county, from yearly facility inventories: the Epoch AI database, and a
curated table of sites that Epoch AI does not track (decision 17). The first
version gave the facilities' IT power times a load factor, flat or multiplied
by a caller-supplied load shape. This design adds the **weather-dependent
facility load** of issue #8 part 2. The load is the IT load plus the power
for cooling and other overhead, driven by the county's hourly weather. It is
reported in the `loads` columns so that computing load (`elec_baseload_MW`)
and cooling load (`elec_cooling_MW`) are separate.

Excluded:
- server utilization and workload shapes (the IT load shape stays the
  caller's `loadshape`);
- on-site generation and storage (`elec_dg_MW` stays zero);
- water use;
- sub-hourly dynamics (thermal storage, chiller staging, ramp limits);
- weather for points other than county centers (that is `eudoxys/weather`'s
  scope);
- data centers that are not in the inventories, which belong in the commercial
  load of `eudoxys/loads` (eudoxys/loads#92). The correction of the industrial
  load of `loads` is made there, with the table of decision 20.

Coverage: the facilities in the yearly inventories (2018-2026), load years
from 2018 on (decision 16), and weather from `eudoxys/weather`. That means NSRDB actual
weather (1998-2024 when this was written) or COMstock AMY2018 reference
weather.

## Decisions settled

Numbers are permanent: add `Nb` rows for related later decisions; edit a
reversed decision in place and note the date.

| # | Decision |
|---|---|
| 1 | The cooling load is on by default, using the county's actual weather for the load `year` (maintainer, 2026-12-21). `weather` selects other weather; `weather=False` turns cooling off and gives today's IT-only output. Revised from draft 1, which had it opt-in. |
| 1b | When the load year has no actual weather (every year from 2026 on, until the NSRDB catches up), the default uses the latest year the NSRDB serves. That year is logged at INFO and recorded in the frame's `attrs["weather_year"]` (maintainer, 2026-12-21). |
| 2 | Facility power is IT load times an hourly PUE, $P(t) = I(t)\,\mathrm{PUE}(t)$, where $I(t)$ is the IT load of today's rule (`Datacenters.load_MW` times `load_factor`, times the `loadshape` value if given). |
| 3 | Columns: `elec_baseload_MW` is $I(t)(1+f)$ (IT plus fixed non-cooling overhead $f$); `elec_cooling_MW` is $I(t)\,c(t)$; `elec_total_MW = elec_net_MW` is their sum. The other columns stay zero. Then `elec_total_MW / IT = PUE(t)`. |
| 4 | The hourly cooling overhead $c(t)$ is piecewise linear in one weather driver $x(t)$: flat at $c_{\min}$ below the cooling type's free-cooling limit, rising linearly to $c_{\mathrm{peak}}$ at the county's design condition, and flat above it (method step 4). |
| 5 | Each cooling type has a driver: dry-bulb temperature for dry heat rejection, wet-bulb temperature for evaporative heat rejection. Wet-bulb comes from dry-bulb and relative humidity with Stull's formula. |
| 5b | Every cooling type found in the inventory is modeled (maintainer, 2026-12-21). The model starts from the nine systems of LBNL 2024 Table 4.2, which include the three types Epoch AI identifies from imagery (air-cooled chillers, cooling towers, air-cooled condensers). Each type has a driver and a free-cooling limit (table under Method). A type found in curation that is not in the table is added to it before it is used; it is not mapped silently. |
| 5c | A facility with no known cooling type takes the type of the nearest facility with a known type, by great-circle distance between inventory coordinates (maintainer, 2026-12-21). `Datacenters.facilities` reports the borrowed type and the facility it came from. If no facility has a known type, raise `RuntimeError`. |
| 6 | The peak PUE of each facility is Epoch AI's total facility power divided by IT power. `_history.py` carries Epoch AI `Power (MW)` into a new `Facility Power MW` column of `us_YYYY.csv`. Where it is missing, the Epoch AI defaults apply: 1.2 for hyperscalers, 1.4 for other operators. |
| 7 | The design condition is computed from the weather used: the 99.6th percentile of the driver over the weather year in that county. This needs no ASHRAE design-day table. It is an assumption. |
| 7b | With weather from a file or frame (decision 15), the design condition still comes from the county's NSRDB weather of the default year (decision 1b). A hotter scenario then raises cooling toward the peak PUE instead of moving the design condition with it. |
| 8 | Weather comes from `eudoxys/weather` (`Weather(state,county,year)`), which downloads and caches it. `weather` is a required dependency (maintainer, 2026-12-21). NSRDB weather needs the key in `~/.nsrdb/credentials.json`, and CI needs it as a secret. This ends the "nothing is downloaded or cached at run time" rule. |
| 9 | Weather from another year is placed on the load year's calendar by month, day and hour (UTC). Feb 29 is taken from Feb 28 when the weather year has none, and dropped when the load year has none. |
| 10 | Hourly output comes from a `loadshape`, as today. Weather is looked up at the load shape's hours on the load-year calendar (decision 9). An index hour with no weather hour is an error. For an hourly frame of a whole year, pass a flat `loadshape` (`{"shape":[1],"start":...,"end":...,"freq":"1h"}`). |
| 10b | Without a `loadshape`, the frames keep today's shapes. They hold annual averages: each value is the year's energy divided by its hours, so `elec_cooling_MW` is the mean cooling load and `elec_total_MW / IT` is the annual PUE. |
| 11 | Selections follow #8 part 1: `state` and `county` give the `Datacenters.COLUMNS`; otherwise one `elec_total_MW` column per county, named `COUNTY_ST` (hourly frames only; annual frames keep the (`state`,`county`) rows). |
| 12 | Cooling parameters other than peak PUE are class attributes, overridable per call. They are labeled as assumptions, with their sources, in the docstrings. They are not fitted to annual PUE targets: the annual PUE that results is reported and checked in validation, not forced. |
| 12b | $f$ and $c_{\min}$ depend on the operator class (hyperscaler or other), like Epoch AI's peak PUE default. The defaults are lower than draft 1's for hyperscalers, with the sources in the defaults table (maintainer, 2026-12-21). |
| 13 | `load_factor` applies to IT power only. Cooling and overhead follow from IT power, so the total scales with it (maintainer, 2026-12-21). |
| 14 | Operator class: Amazon, Google, Meta (including QTS / Meta), Microsoft and Oracle are hyperscalers; all other owners are "other". This follows Epoch AI's hyperscaler default. The list is a class attribute and is reported in `Datacenters.facilities`. |
| 14b | Apple is a hyperscaler too (2026-12-28): it builds and runs its own campuses, and the 40 MW cutoff brings the first Apple sites into the inventory. |
| 15 | `weather` also accepts weather supplied by the user, for weather scenarios (maintainer, 2026-12-21). It can be a `pd.DataFrame`, or a path to a CSV file, with a date/time index and the `eudoxys/weather` columns `temperature_degF` and `humidity_pc`. One frame or file applies to every county selected. A `dict` maps `COUNTY_ST` names to frames or paths, and a selected county missing from the dict is a `ValueError`. The weather is placed on the load-year calendar by decision 9 and must cover every hour of the output index. |
| 16 | Load years 2018-2025 use the inventory of that year (`us_YYYY.csv`), and years from 2026 use the 2026 inventory (#6, 2026-12-28). The power of December 31 applies to the whole year, as the 2026 snapshot does for 2026. This is an assumption that overstates the average load of a year of growth. Years before 2018 are a `ValueError`. Weather follows decisions 1 and 1b: the year's own NSRDB weather through 2024, and 2024 weather for 2025. |
| 17 | Sites that Epoch AI does not track are added by year from the curated `data/supplement.csv`, each with a public site-level source (#25, 2026-12-28). A row counts only in its own `Year`; a value held from another year is a row of its own with that `Data Year`. Where a source gives electricity use, the power is the average IT load of the year, not a capacity. |
| 17b | On a campus where Epoch AI tracks new buildings, the supplement covers the older part. From the first year with IT power in an Epoch AI building, the older part is held at its last value before that year, so that no load is counted twice (#25, 2026-12-28). This understates later growth of the older part. |
| 18 | The listing cutoff is 40 MW of IT power, current or planned (maintainer, 2026-12-28; it was 75 MW). |
| 19 | The hourly load of each county is cached with `eudoxys/cache` (#30, 2026-12-28), as `ST/COUNTY/D_{year}_W_{weather_year}.csv.gz` for NSRDB weather and `ST/COUNTY/D_{year}_W.csv.gz` for reference weather. The weather year is always in the name, because the default changes when the NSRDB adds a year (decision 1b). |
| 19b | A file holds `elec_baseload_MW` and `elec_cooling_MW` at a load factor of 1.0, on the calendar of the weather year. The load factor, the load shape and decision 9 apply after the read, so one file serves every `load_factor` and `loadshape`. |
| 19c | Loads that the name cannot identify are not cached: caller weather (decision 15) and changed parameters (decision 12). `weather=False` is not cached because it needs no weather. |
| 19d | `_version` in `datacenters.py` increases when the format, an inventory, a cooling type or a parameter changes. A test compares a digest of these inputs, and of the `weather` cache version, with a stored value. |
| 20 | The data center energy that utilities report as industrial in EIA-861 is in `data/industrial_datacenters.csv`, by year, state and utility (2018-2025), and `Datacenters.industrial_MWh(year)` gives its sum by state (eudoxys/loads#94, 2026-12-28; the table was in `loads` before). `_industrial.py` builds it from the sales of six utilities, which are also the source of `supplement.csv`, so the two are kept together. A year after the table uses its last year; a year before it gives an empty series with a warning. The energy includes all buildings and cooling of the customer, so it is not the load of the listed sites. `Datacenters` loads and their cache don't use it. `loads` depends on `datacenters`, not the reverse. |

## Conventions inherited

From `eudoxys/loads` (`loads.industry.Industry`, `loads.commercial`):
- column names `{elec|nonelec}_{baseload|cooling|heating|total|dg|net}_MW`,
  `elec_net_MW = elec_total_MW - elec_dg_MW`;
- `loadshape` forms (frame or `shape/start/end/freq` dict);
- tz-aware UTC hourly index; `state`/`county` are `fips.Counties` names.

From `eudoxys/weather`: `temperature_degF`, `humidity_pc`, hourly UTC,
reference weather when no year is given, NSRDB credentials in
`~/.nsrdb/credentials.json`, caching through `eudoxys/cache`.

From this package: `ValueError` for invalid arguments; empty or zero
results for places without data centers; `COUNTY_ST` column names.

## Module layout

```
datacenters/
  datacenters.py    Datacenters: county loads, Datacenters(state,county,year,load_factor,loadshape,weather,refresh)
  cli.py            datacenters print|facilities
  _history.py       yearly inventories from Epoch AI and data/supplement.csv (decisions 6, 17, 18)
  _geocode.py       county FIPS of each facility
  _industrial.py    data center energy in EIA-861 industrial sales (decision 20)
  cooling.py        Cooling: hourly PUE and cooling overhead of one facility in one county,
                    Cooling(state,county,year,weather,cooling,peak_pue,operator)
                    COOLING_TYPES: driver and free-cooling limit of each cooling type
                    wetbulb_degF(temperature_degF,humidity_pc): Stull wet-bulb
  _cooling.py       maintenance: check Cooling and Cooling Source in data/facilities.csv
  _validate/        cooling.py: Google campus PUE comparison (marimo), README.md
```

`Datacenters.__init__` gets one new argument, after `loadshape`:

```python
Datacenters(state=None,county=None,year=2026,load_factor=1.0,
    loadshape=None,weather=None)
```

- `weather:int|str|bool|pd.DataFrame|dict|None`:
  - `None` (default): actual weather of `year`, or the latest year with
    actual weather (decision 1b);
  - an `int`: actual weather of that year;
  - `"reference"`: COMstock AMY2018;
  - a `pd.DataFrame`, or a `str` path to a CSV file: user weather for
    every county selected (decision 15);
  - a `dict` of `COUNTY_ST` to frame or path: user weather by county;
  - `False`: no cooling (IT only, today's output).

The CLI gets `-W|--weather {YEAR,reference,none,FILE}` for `print`, with
the same default; `FILE` is a CSV file as in decision 15.

### Contracts

| object | index | columns |
|---|---|---|
| `Datacenters(state,county)` | column names | one column `COUNTY_ST`; `elec_total_MW = elec_baseload_MW + elec_cooling_MW` (annual averages) |
| `Datacenters(state)`, `Datacenters()` | `county`, or (`state`,`county`) | `Datacenters.COLUMNS` (annual averages) |
| `Datacenters(state,county,loadshape=L)` | hourly UTC (decision 10) | `Datacenters.COLUMNS`; `elec_cooling_MW >= 0` |
| `Datacenters(state,loadshape=L)`, `Datacenters(loadshape=L)` | hourly UTC | one `elec_total_MW` column per county, `COUNTY_ST` |
| `Cooling(state,county,year,weather,cooling,peak_pue,operator)` | hourly UTC | `driver_degF`, `pue`, `cooling_pu` ($c(t)$), `overhead_pu` ($f$) |
| `Datacenters.industrial_MWh(year)` | `state` | a `pd.Series` of annual MWh (decision 20) |
| `Datacenters.facilities(year,load_factor,weather)` | `Data Center` | today's columns plus `operator`, `cooling`, `cooling_from`, `peak_pue`, `annual_pue` |

With `weather=False`, every frame is exactly today's output.

A county's load is the sum over its facilities. Each facility has its own
peak PUE, cooling type and operator class, and shares the county's
weather.

## Sources

| quantity | primary source | fallback | anchor / check |
|---|---|---|---|
| IT power, Epoch AI facilities | Epoch AI `IT power (MW)` | none | none |
| IT power, other sites (decision 17) | `data/supplement.csv`: operator electricity use, EIA-861 utility sales, or published capacity | a value held from another year (`Data Year`) | checks in `data/README.md` |
| peak PUE | Epoch AI `Power (MW)` / `IT power (MW)` | Epoch AI defaults 1.2 (hyperscaler) / 1.4 (other) | none |
| cooling type | curated `Cooling` in `facilities.csv`, from Epoch AI imagery notes, permits and operator statements (`Cooling Source`) | type of the nearest facility with a known type (decision 5c) | none |
| weather | `eudoxys/weather` NSRDB actual weather | latest NSRDB year (decision 1b); `"reference"` or a user file or frame on request (decision 15) | none |
| $f$, $c_{\min}$, free-cooling limits | see defaults table | none | Google campus quarterly and TTM PUE; LBNL AI-specialized annual PUE 1.14 (2023) |

## Method

For facility $i$ in county $k$ and hour $t$:

1. **Cooling type.** Read `Cooling` from `facilities.csv`; if empty, use
   the nearest facility with a known type (decision 5c).
2. **Weather.** Get $T(t)$ (°F) and $\phi(t)$ (%) for county $k$ from
   `Weather(state,county,year=Y)`, with $Y$ from decision 1 or 1b, or from
   the user's weather (decision 15), on the load-year calendar (decision
   9). For a wet-bulb type the driver is
   Stull's (2011) wet-bulb temperature, converted between °F and °C.
   Stull's fit is valid for 5-99% RH and −20 to 50 °C, so inputs outside
   that range are clipped and the clipping is logged. For a dry-bulb type
   the driver is $T(t)$.
3. **Design condition.** $x_{\mathrm{design},k}$ is the 99.6th percentile of
   the driver over the weather year (decision 7), or over the default
   year's NSRDB weather when the user supplies weather (decision 7b).
4. **Cooling overhead.**
   $$c_i(t) = c_{\min} + (c_{\mathrm{peak},i} - c_{\min})\,
     \mathrm{clip}\!\left(\frac{x(t) - x_{\mathrm{free}}}
     {x_{\mathrm{design},k} - x_{\mathrm{free}}},\,0,\,1\right),
   \qquad c_{\mathrm{peak},i} = \mathrm{PUE}_{\mathrm{peak},i} - 1 - f.$$
   If $x_{\mathrm{design},k} \le x_{\mathrm{free}}$ (free cooling all year),
   $c_i(t) = c_{\min}$ for all hours. If $c_{\mathrm{peak},i} < c_{\min}$,
   raise `RuntimeError` naming the facility, because the peak PUE is then
   inconsistent with the defaults.
5. **Hourly PUE.** $\mathrm{PUE}_i(t) = 1 + f + c_i(t)$, so
   $1 + f + c_{\min} \le \mathrm{PUE}_i(t) \le \mathrm{PUE}_{\mathrm{peak},i}$.
6. **Loads.** $I_i(t)$ by today's rule, `load_factor` applied to IT only
   (decision 13), times `loadshape`. `elec_baseload_MW`
   $= \sum_i I_i(t)(1+f)$; `elec_cooling_MW` $= \sum_i I_i(t)\,c_i(t)$.
   Without a `loadshape`, these are averaged over the hours of the weather
   year (decision 10b).
7. **Report.** `Datacenters.facilities` adds `operator`, `cooling`,
   `cooling_from`, `peak_pue`, and `annual_pue` (the energy-weighted mean
   of $\mathrm{PUE}_i(t)$). The annual PUE is reported, not forced to a
   target (decision 12).

### Cooling types (decision 5b)

Free-cooling limit $x_{\mathrm{free}}$: the driver at or below which the
plant needs no compressor cooling. Conventional limits follow ASHRAE 90.1
(full water-economizer cooling at 50 °F dry bulb / 45 °F wet bulb).

The liquid-cooled limits are the ASHRAE W45 facility supply water limit
(45 °C, 113 °F), which LBNL's 2024 model uses for AI liquid cooling, minus
the approaches of the heat-rejection path. The approaches come from Coles
et al. (LBNL-5128E, Table 2): open cooling tower 7 °F to wet bulb, dry
cooler 10 °F to dry bulb, and plate-and-frame heat exchanger 3 °F. The
coolant distribution unit (CDU) is on the IT side of the facility water
interface, so its approach (5 °F) is not subtracted. This is the same
convention LBNL-5128E uses. The 7 °F tower approach agrees with the FEMP
data center best-practices guidance of 5-7 °F.

| `Cooling` | LBNL Table 4.2 system | driver | $x_{\mathrm{free}}$ | basis |
|---|---|---|---|---|
| `crac` | direct expansion (CRAC) | dry-bulb | none (no economizer; $c(t)$ rises from the lowest hour) | no free cooling |
| `air_chiller` | air-cooled chiller | dry-bulb | 50 °F | ASHRAE 90.1 |
| `water_chiller` | water-cooled chiller (cooling towers) | wet-bulb | 45 °F | ASHRAE 90.1 |
| `airside` | airside economizer, chiller backup | dry-bulb | 50 °F | ASHRAE 90.1 |
| `airside_adiabatic` | airside economizer with adiabatic cooling | wet-bulb | 45 °F | ASHRAE 90.1 |
| `waterside` | waterside economizer | wet-bulb | 45 °F | ASHRAE 90.1 |
| `dry_cooler` | dry cooler | dry-bulb | 50 °F | ASHRAE 90.1 |
| `dry_cooler_adiabatic` | dry cooler with adiabatic assist | wet-bulb | 45 °F | ASHRAE 90.1 |
| `liquid_dry_cooler` | IT liquid cooling, dry cooler | dry-bulb | 103 °F | W45 113 °F − dry cooler 10 °F (LBNL-5128E) |
| `liquid_waterside` | IT liquid cooling, waterside economizer | wet-bulb | 103 °F | W45 113 °F − tower 7 °F − plate exchanger 3 °F (LBNL-5128E) |

A wet-bulb of 103 °F does not occur in US weather, so `liquid_waterside`
facilities run at $c_{\min}$ in every hour. Their cooling load then varies
with IT load only. For a facility whose liquid loop is a lower class
(W32 or W40), `Cooling Source` records the class, and the limit is that
class's temperature minus the same approaches. These are added as
`liquid_dry_cooler_w32` and so on when curation finds them (decision 5b).

Epoch AI's imagery types map as: cooling towers → `water_chiller`,
air-cooled chillers → `air_chiller`, air-cooled condensers → `crac`.
Operator statements of "closed-loop" or "water-free" designs (for example
QTS's standard for new greenfield sites) map to `air_chiller` or
`dry_cooler` as the source says.

### Defaults (decision 12b; assumptions, class attributes, overridable)

| parameter | hyperscaler | other | basis |
|---|---|---|---|
| $f$ (`OVERHEAD_PU`) | 0.03 | 0.06 | Medium- and low-voltage distribution loses 2-3% and the online UPS 2-4%; LBNL's model uses UPS efficiency 90-99%. Hyperscalers sit at the low end (distribution only, UPS in eco/bypass). Others take distribution plus UPS losses at mid-range. |
| $c_{\min}$ (`COOLING_MIN_PU`) | 0.01 | 0.02 | Google reports trailing-twelve-month PUE of 1.04-1.06 at its Central Ohio campuses, so $f + c_{\min} \le 0.04$ for the best hyperscale sites. For other operators, double the hyperscaler value. That is an assumption with no direct source, to be checked in validation. |

Draft 1 proposed $f = 0.05$, $c_{\min} = 0.03$ for all operators. With a
hyperscaler peak PUE of 1.2 that gave PUE 1.08-1.20, a floor almost at
Google's reported 1.09 fleet annual average, so modeled annual PUE would
exceed Google's everywhere. The new defaults give
1.04-1.20 for hyperscalers and 1.08-1.40 for others.

## Outputs

### `Datacenters(state,county,year,loadshape=L)`

Key: hourly UTC timestamp.

| column | dtype | notes |
|---|---|---|
| `elec_baseload_MW` | float | IT load plus fixed overhead, $I(t)(1+f)$ |
| `elec_cooling_MW` | float | weather-dependent cooling, $I(t)c(t)$, $\ge 0$ |
| `elec_total_MW` | float | baseload plus cooling |
| `elec_net_MW` | float | equals `elec_total_MW` (no DG) |
| others | float | zero |

Example rows for Shelby County TN in 2028 (2,116 MW IT, one "other"
operator; values are illustrative only):

```
                           elec_baseload_MW  elec_net_MW  elec_total_MW  ...  elec_cooling_MW
2028-07-01 20:00:00+00:00           2243.0       2560.4         2560.4  ...            317.4
2028-07-02 08:00:00+00:00           2243.0       2341.4         2341.4  ...             98.4
```

## Files and formats

- `datacenters/data/us_YYYY.csv`: with `Facility Power MW` (Epoch AI
  `Power (MW)` on the snapshot date, and planned facility power with the
  planned IT power). It is regenerated by `_history.py`, and the data
  README is updated.
- `datacenters/data/supplement.csv`: one row per site and year, with the
  basis, the data year, the values and the source (decision 17).
- `datacenters/data/industrial_datacenters.csv`: one row per utility and year,
  generated by `_industrial.py` (decision 20).
- `datacenters/data/facilities.csv`: with curated `Cooling` (a key of
  `COOLING_TYPES`, or empty) and `Cooling Source` (the citation), filled
  by hand with `_cooling.py` as a checker.
- No weather is checked in; `eudoxys/weather` caches it outside the repo.
  A year of hourly weather for the 74 counties of the 2026 inventory is
  about 74 × 8,760 rows (an estimate).

## Dependencies and gaps in sibling packages

| need | status |
|---|---|
| hourly county temperature and humidity, UTC | `weather.Weather` ✔ |
| actual weather for a year | `weather.Weather(state,county,year)` ✔ (NSRDB; key required) |
| actual weather for load years 2026+ | none (NSRDB ends 2024); decision 1b uses the latest NSRDB year |
| latest year the NSRDB serves | none; `datacenters.cooling.NSRDB_LATEST_YEAR` constant (2024), not probed, so a missing year costs no failed NSRDB request; `weather` could expose it (eudoxys/weather issue to open) |
| cache of the county loads | `cache.Cache` ✔ (decision 19); `eudoxys/archive` handles only `weather` and `loads` |
| EIA-861 sales by utility | `eia.Form861Sales` ✔ (decision 20; only to build the table) |
| required dependency | `weather` in `requirements.txt` (decision 8); it brings `matplotlib`, `marimo`, `pvlib` |
| wet-bulb temperature | none; new `cooling.wetbulb_degF` (could move to `weather` later) |
| facility power from Epoch AI | `_history.py` writes `Facility Power MW` (decision 6), overlaps #5; regenerated 2026-12-28 |

## Known issues to handle

- Epoch AI's facility power is IT power times a *peak* PUE, by default
  1.2 or 1.4 unless Epoch AI has site evidence. For most facilities, the
  peak PUE is therefore a default, not a measurement.
- Epoch AI identifies cooling from satellite imagery, but the download may
  not carry it as a field, and some methods leave little visible
  footprint. The curated `Cooling` column fills the gap; nearest-neighbor
  borrowing (decision 5c) can give a facility its neighbor's design when
  the two differ.
- One driver and one free-cooling limit per facility cannot represent
  mixed air- and liquid-cooled halls on one campus; such a campus takes
  the type of its larger load, as recorded in `Cooling Source`.
- Weather is one point per county; a facility far from the county
  center, or in a large county, sees different weather.
- The default weather for 2026+ load years is a past year (decision 1b),
  so that year's anomalies are carried into the load year, and results
  change when the NSRDB adds a year.
- Default calls now need network access and an NSRDB key on first use.
  Tests that need weather are marked `network`, and fast tests use
  `weather=False` or a small checked-in weather fixture in
  `_test/data/`.
- The Eudoxys data archive has no versions. After an increase of `_version`,
  an archived file of the old version is still used, until the archive is
  rebuilt. `eudoxys/archive` does not have `datacenters` files yet.
- The sites of `supplement.csv` have no facility power, so their peak PUE is
  the default of their operator class. Their IT power is an average load or a
  capacity (`Basis`), and some values are held from another year.
- Some listed sites are also in EIA-861 industrial sales. `eudoxys/loads` takes
  the energy of decision 20 out of them. That energy is a lower limit, so other
  sites may still be counted twice.
- The IT load is still flat, or the caller's `loadshape`; cooling then
  follows weather but not workload.
- The design condition computed from the weather (decision 7) shifts with
  the weather year. A hot weather year lowers the PUE of its hot hours
  relative to a fixed ASHRAE design day.
- The approaches are LBNL-5128E's design values. Tower approach shrinks
  at part load (Trane reports 9.0 °F at design load and 2.8 °F at 29%
  load, both at 60 °F wet bulb), so using design approaches understates
  free cooling slightly.
- User weather (decision 15) is used as given: no gap filling or range
  check beyond Stull's clipping; a missing hour is an error.

## Validation plan

`datacenters/_validate/` (run by hand, not in CI):

1. For the Google campuses that Epoch AI tracks (19 facilities, including
   Council Bluffs IA, The Dalles OR, Pryor OK, Papillion NE, New Albany
   and Columbus OH, Midlothian TX and Mesa AZ), compute the modeled
   quarterly and annual PUE with NSRDB weather for the reported years.
   Compare them with Google's published quarterly and TTM campus PUE.
   The Central Ohio TTM values also set $f + c_{\min}$ (defaults table),
   so the Ohio comparison is not independent.
2. Compare the modeled annual PUE across all facilities with LBNL's
   AI-specialized average (1.14, 2023) and Uptime Institute's
   industry-wide average (1.52, 2026 survey). These are context, not
   targets.
3. Report bias and range of the seasonal (quarterly) swing. There is no
   pass/fail threshold until the results are reviewed.

## References

- Epoch AI, *AI data centers*, methodology: https://epoch.ai/data/data-centers-documentation/methodology
- Shehabi, A. et al. (2024), *2024 United States Data Center Energy Usage
  Report*, LBNL-2001637: https://eta-publications.lbl.gov/sites/default/files/2024-12/us_data_center_energy_usage_report_lbnl-2001637.pdf
- Coles, H., Ellsworth, M., Martinez, D. J., Bailey, A.-M., *"Hot" for
  Warm Water Cooling*, LBNL-5128E: https://eta-publications.lbl.gov/sites/default/files/lbnl-5128e.pdf
- FEMP, *Best Practices Guide for Energy-Efficient Data Center Design*
  (cooling tower approach 5-7 °F): https://corpora.tika.apache.org/base/docs/govdocs1/127/127435.pdf
- Schwedler, M., *Effect of Heat Rejection Load and Wet Bulb on Cooling
  Tower Performance*, ASHRAE Journal (Trane reprint): https://Www.Trane.com/content/dam/Trane/Commercial/global/learning-center/ashrae-articles/Schwedler-012014--02262015feature.pdf
- *AI Data Centers Meet Electrical Grids: A Review of Power Challenges and
  Coordinated Solutions* (distribution and UPS losses): https://arxiv.org/pdf/2610.09060
- Google, data center efficiency (campus PUE): https://www.datacenters.google/efficiency
- Data Centre Magazine, February 2026, p. 46 (Google Central Ohio TTM PUE): https://publication.datacentremagazine.com/data-centre-magazine-february-2026-issue-38/0739753001769685783/p46
- Uptime Institute (2026), *The growing PUE advantage of larger data
  centers*: https://intelligence.uptimeinstitute.com/pdf-download/node/156402
- ASHRAE 90.1 economizer requirements, summarized in *HVAC for Data
  Centers*: https://www.slideshare.net/slideshow/hvac-for-data-centers/33333995
- Stull, R. (2011), "Wet-Bulb Temperature from Relative Humidity and Air
  Temperature", *J. Appl. Meteor. Climatol.* 50, 2267-2269.

## Open questions

None at this time.
