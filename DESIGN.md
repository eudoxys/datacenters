# eudoxys/datacenters — package design (draft 1)

Status: draft, 2026-12-21; proposes the weather-dependent cooling load of
issue #8 (part 2). Not yet agreed with the maintainer; nothing in it is
implemented. The flat load, the `loadshape` argument and the `COUNTY_ST`
column names (#8 part 1, PR #17) are described in the docstrings, which
are authoritative for what exists.

## Purpose

`datacenters` gives the electric load of large (over 75 MW) US data centers
by county, from the Epoch AI facility inventory. Today that load is the
facilities' IT power times a load factor, flat or multiplied by a
caller-supplied load shape. This design adds an **hourly, weather-dependent
facility load**: the IT load plus the power for cooling and other overhead,
driven by the county's hourly weather, and reported in the `loads` columns
so that computing load (`elec_baseload_MW`) and cooling load
(`elec_cooling_MW`) are separate.

Excluded:
- server utilization and workload shapes (the IT load shape stays the
  caller's `loadshape`);
- on-site generation and storage (`elec_dg_MW` stays zero);
- water use;
- sub-hourly dynamics (thermal storage, chiller staging, ramp limits);
- weather for points other than county centers (that is `eudoxys/weather`'s
  scope).

Coverage: the facilities in the inventory (2026 vintage), load years from
2026 on, and weather from `eudoxys/weather`. That means COMstock AMY2018
reference weather, or NSRDB actual weather for 1998-2024.

## Decisions settled

Numbers are permanent: add `Nb` rows for related later decisions; edit a
reversed decision in place and note the date.

These are **proposed** until the maintainer agrees to this draft.

| # | Decision |
|---|---|
| 1 | The cooling model is opt-in through a new `weather` argument. With `weather=None` (the default), the output is unchanged: IT load only, `elec_cooling_MW` zero. |
| 2 | Facility power is IT load times an hourly PUE, $P(t) = I(t)\,\mathrm{PUE}(t)$, where $I(t)$ is the IT load of today's rule (`Datacenters.load_MW` times `load_factor`, times the `loadshape` value if given). |
| 3 | Columns: `elec_baseload_MW` is $I(t)(1+f)$ (IT plus fixed non-cooling overhead $f$); `elec_cooling_MW` is $I(t)\,c(t)$; `elec_total_MW = elec_net_MW` is their sum. The other columns stay zero. Then `elec_total_MW / IT = PUE(t)`. |
| 4 | The hourly cooling overhead $c(t)$ is piecewise linear in one weather driver $x(t)$: flat at $c_{\min}$ below the free-cooling limit, rising linearly to $c_{\mathrm{peak}}$ at the county's design condition, and flat above it (method step 3). |
| 5 | The driver is the wet-bulb temperature for evaporative cooling (cooling towers, adiabatic assist) and the dry-bulb temperature for air-cooled systems (air-cooled chillers, dry coolers). Wet-bulb comes from dry-bulb and relative humidity with Stull's formula. |
| 6 | The peak PUE of each facility is Epoch AI's total facility power divided by IT power. `_history.py` carries Epoch AI `Power (MW)` into a new `Facility Power MW` column of `us_YYYY.csv`. Where it is missing, the Epoch AI defaults apply: 1.2 for hyperscalers, 1.4 for other operators. |
| 7 | The design condition is computed from the weather used: the 99.6th percentile of the driver over the weather year in that county. This needs no ASHRAE design-day table. It is an assumption. |
| 8 | Weather comes from `eudoxys/weather` (`Weather(state,county,year)`): `year=None` gives reference weather, otherwise NSRDB (NSRDB key in `~/.nsrdb`). It is downloaded and cached by that package. This ends the "nothing is downloaded or cached at run time" rule, but only when `weather` is given. |
| 9 | Because load years (2026 and later) have no actual weather, `weather` names the weather year separately from `year`. The weather is placed on the load year's calendar by month, day and hour (UTC). Feb 29 is taken from Feb 28 when the weather year has none, and dropped when the load year has none. |
| 10 | Without a `loadshape`, the time index is the hours of `year` (8,760 or 8,784, UTC). With a `loadshape`, the index is the load shape's, and weather is looked up at those hours on the load-year calendar (decision 9). An index hour with no weather hour is an error. |
| 11 | Selections follow #8 part 1: `state` and `county` give the `Datacenters.COLUMNS` per hour; otherwise one `elec_total_MW` column per county, named `COUNTY_ST`. |
| 12 | Cooling parameters other than peak PUE are class attributes, overridable per call. They are labeled as assumptions, with their sources, in the docstrings. They are not fitted to annual PUE targets: the annual PUE that results is reported and checked in validation, not forced. |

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
  datacenters.py    Datacenters: county loads, Datacenters(state,county,year,load_factor,loadshape)
  cli.py            datacenters print|facilities
  _history.py       yearly inventories from Epoch AI (adds Facility Power MW, decision 6)
  _geocode.py       county FIPS of each facility
  # planned
  cooling.py        Cooling: hourly PUE and cooling overhead of one facility class in one county,
                    Cooling(state,county,weather,year,cooling,peak_pue,...)
                    wetbulb_degF(temperature_degF,humidity_pc): Stull wet-bulb
  _validate/        cooling.py: Google campus PUE comparison (marimo), README.md
```

`Datacenters.__init__` gets one new argument, after `loadshape`:

```python
Datacenters(state=None,county=None,year=2026,load_factor=1.0,
    loadshape=None,weather=None)
```

- `weather:int|str|None`: `None` (flat IT load, no cooling; default),
  `"reference"` (COMstock AMY2018), or a year (NSRDB actual weather).

The CLI gets `-W|--weather {reference,YEAR}` for `print`.

### Contracts

| object | index | columns |
|---|---|---|
| `Datacenters(state,county,weather=W)` | hourly UTC (decision 10) | `Datacenters.COLUMNS`; `elec_cooling_MW >= 0`; `elec_total_MW = elec_net_MW = elec_baseload_MW + elec_cooling_MW` |
| `Datacenters(state,weather=W)` or `Datacenters(weather=W)` | hourly UTC | one `elec_total_MW` column per county, `COUNTY_ST` |
| `Cooling(state,county,weather,year,cooling,peak_pue)` | hourly UTC | `driver_degF`, `pue`, `cooling_pu` ($c(t)$), `overhead_pu` ($f$) |

A county's load is the sum over its facilities. Each facility has its own
peak PUE and cooling type but shares the county's weather.

## Sources

| quantity | primary source | fallback | anchor / check |
|---|---|---|---|
| IT power | Epoch AI `IT power (MW)` (today's inventory) | none | none |
| peak PUE | Epoch AI `Power (MW)` / `IT power (MW)` | Epoch AI defaults 1.2 (hyperscaler) / 1.4 (other) | none |
| cooling type | curated `Cooling` column in `facilities.csv` (permits, owner statements, satellite imagery) | `evaporative` (assumption; open question 2) | none |
| weather | `eudoxys/weather` reference (COMstock AMY2018) | NSRDB actual (1998-2024) | none |
| $f$, $c_{\min}$, free-cooling limit | LBNL 2024 report infrastructure model (Table 4.3); ASHRAE 90.1 economizer limits | stated defaults (below) | Google campus quarterly and TTM PUE; LBNL AI-specialized annual PUE 1.14 (2023) |

## Method

For facility $i$ in county $k$ and hour $t$:

1. **Weather.** Get $T(t)$ (°F) and $\phi(t)$ (%) for county $k$ from
   `Weather(state,county,year=None|weather)`, on the load-year calendar
   (decision 9). For evaporative cooling the driver is the wet-bulb
   temperature from Stull (2011), converted between °F and °C; Stull's
   fit is valid for 5-99% RH and −20 to 50 °C, so humidity is clipped to
   that range and the clipping is logged. For air-cooled systems the
   driver is $T(t)$.
2. **Design condition.** $x_{\mathrm{design},k}$ is the 99.6th percentile of
   the driver over the weather year (decision 7).
3. **Cooling overhead.**
   $$c_i(t) = c_{\min} + (c_{\mathrm{peak},i} - c_{\min})\,
     \mathrm{clip}\!\left(\frac{x(t) - x_{\mathrm{free}}}
     {x_{\mathrm{design},k} - x_{\mathrm{free}}},\,0,\,1\right),
   \qquad c_{\mathrm{peak},i} = \mathrm{PUE}_{\mathrm{peak},i} - 1 - f.$$
   If $x_{\mathrm{design},k} \le x_{\mathrm{free}}$ (a cold county), $c_i(t) =
   c_{\min}$ for all hours. If $c_{\mathrm{peak},i} < c_{\min}$, raise
   `RuntimeError` naming the facility. That would mean the peak PUE is
   inconsistent with the defaults.
4. **Hourly PUE.** $\mathrm{PUE}_i(t) = 1 + f + c_i(t)$, so
   $1 + f + c_{\min} \le \mathrm{PUE}_i(t) \le \mathrm{PUE}_{\mathrm{peak},i}$.
5. **Loads.** $I_i(t)$ by today's rule, times `loadshape`.
   `elec_baseload_MW` $= \sum_i I_i(t)(1+f)$; `elec_cooling_MW`
   $= \sum_i I_i(t)\,c_i(t)$.
6. **Report.** `Datacenters.facilities(...,weather=W)` adds each
   facility's `peak_pue`, `cooling`, and resulting `annual_pue`
   (energy-weighted mean of $\mathrm{PUE}_i(t)$). The annual PUE is
   reported, not forced to a target (decision 12).

Proposed defaults (assumptions; class attributes, overridable):

| parameter | default | basis |
|---|---|---|
| $f$ (`OVERHEAD_PU`) | 0.05 | power distribution and lighting losses; placeholder to be replaced from LBNL Table 4.3 (open question 3) |
| $c_{\min}$ (`COOLING_MIN_PU`) | 0.03 | fans and pumps in full economizer mode; placeholder (open question 3) |
| $x_{\mathrm{free}}$, wet-bulb (`FREE_COOLING_DEGF`) | 45 °F | ASHRAE 90.1 water-economizer full-load condition, 50 °F dry bulb / 45 °F wet bulb |
| $x_{\mathrm{free}}$, dry-bulb | 50 °F | same |

With these defaults and a hyperscaler peak PUE of 1.2, the PUE ranges from
1.08 to 1.20. That brackets Google's reported campus TTM PUE of 1.04-1.10
only at the top end, so $f$ and $c_{\min}$ are likely too high for
hyperscalers (open question 3).

## Outputs

### `Datacenters(state,county,year,weather=W)`

Key: hourly UTC timestamp.

| column | dtype | notes |
|---|---|---|
| `elec_baseload_MW` | float | IT load plus fixed overhead, $I(t)(1+f)$ |
| `elec_cooling_MW` | float | weather-dependent cooling, $I(t)c(t)$, $\ge 0$ |
| `elec_total_MW` | float | baseload plus cooling |
| `elec_net_MW` | float | equals `elec_total_MW` (no DG) |
| others | float | zero |

Example rows (values are illustrative only):

```
                           elec_baseload_MW  elec_net_MW  elec_total_MW  ...  elec_cooling_MW
2028-07-01 20:00:00+00:00           2221.8       2496.2         2496.2  ...            274.4
2028-07-02 08:00:00+00:00           2221.8       2337.5         2337.5  ...            115.7
```

## Files and formats

- `datacenters/data/us_YYYY.csv`: add `Facility Power MW` (Epoch AI
  `Power (MW)` on the snapshot date, and planned facility power with the
  planned IT power). It is regenerated by `_history.py`, and the data
  README is updated.
- `datacenters/data/facilities.csv`: add curated `Cooling`
  (`evaporative`, `air`, or empty for the default) and `Cooling Source`.
- No weather is checked in; `eudoxys/weather` caches it outside the repo.
  A year of hourly weather for the 57 counties with data centers is about
  57 × 8,760 rows (an estimate, to confirm).

## Dependencies and gaps in sibling packages

| need | status |
|---|---|
| hourly county temperature and humidity, UTC | `weather.Weather` ✔ |
| reference weather with no credentials | `weather.Weather(state,county)` ✔ (COMstock AMY2018) |
| actual weather for load years 2026+ | none (NSRDB ends 2024); decision 9 maps a past weather year onto the load year |
| a light install | `weather` requires `matplotlib`, `marimo` and `pvlib`. It could be an optional dependency of `datacenters` (`pip install datacenters[weather]`), or `weather` could make its plotting dependencies optional (open question 5) |
| wet-bulb temperature | none; new `cooling.wetbulb_degF` (could move to `weather` later) |
| facility power from Epoch AI | none; `_history.py` change (decision 6), overlaps #5 |

## Known issues to handle

- Epoch AI's facility power is IT power times a *peak* PUE, by default
  1.2 or 1.4 unless Epoch AI has site evidence. For most facilities, the
  peak PUE is therefore a default, not a measurement.
- Epoch AI identifies cooling from satellite imagery (air-cooled
  chillers, cooling towers, air-cooled condensers), but the download may
  not carry it as a field; the curated `Cooling` column fills the gap.
- Liquid-cooled AI halls reject heat at warmer water temperatures, which
  raises the free-cooling limit. One driver and one threshold per
  facility cannot represent mixed air and liquid halls (open question 2).
- Weather is one point per county; a facility far from the county
  center, or in a large county, sees different weather.
- Reference weather is a single year (2018); NSRDB years before 2026
  carry that year's anomalies into the load year.
- The IT load is still flat, or the caller's `loadshape`; cooling then
  follows weather but not workload.
- The design condition computed from the weather (decision 7) shifts with
  the weather year. A hot weather year lowers the PUE of its hot hours
  relative to a fixed ASHRAE design day.

## Validation plan

`datacenters/_validate/` (run by hand, not in CI):

1. For the Google campuses in the inventory (19 facilities, including
   Council Bluffs IA, The Dalles OR, Pryor OK, Papillion NE, New Albany
   and Columbus OH, Midlothian TX and Mesa AZ), compute the modeled
   quarterly and annual PUE with NSRDB weather for the reported years.
   Compare them with Google's published quarterly and TTM campus PUE.
2. Compare the modeled annual PUE across all facilities with LBNL's
   AI-specialized average (1.14, 2023) and Uptime Institute's
   industry-wide average (1.52, 2026 survey). These are context, not
   targets.
3. Report bias and range of the seasonal (quarterly) swing. There is no
   pass/fail threshold until the results are reviewed.

## Open questions

1. **Default for `weather`.** Keep `None` (no cooling, unchanged output,
   decision 1)? Or default to `"reference"`, so that totals include
   cooling by default? The latter changes every existing output and
   needs network access on first use.
2. **Cooling types.** Two classes (evaporative, air) with one driver each,
   or a third `liquid` class with a higher free-cooling limit? Which
   default applies when the type is unknown: `evaporative` (most
   hyperscale campuses), or by owner?
3. **Defaults for $f$ and $c_{\min}$.** Take them from LBNL 2024 Table 4.3
   (infrastructure model drivers), or fit them once to Google's campus TTM
   PUE and state that as the source? Fitting would make the Google
   comparison in the validation plan circular for those sites.
4. **Calendar mapping.** Map the weather by month, day and hour (decision
   9), or by day of week as well, so that weekday workload shapes line up?
   Weather does not depend on the weekday, so month, day and hour is
   proposed.
5. **Dependency weight.** Should `weather` be a required dependency, an
   optional extra, or should `weather` drop its plotting requirements?
6. **Interaction with #5 and #7.** With `weather`, totals include cooling;
   should `load_factor` then apply to IT only (proposed), or to the total?
