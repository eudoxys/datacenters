Validation of the cooling model
===============================

Question
--------

Does the hourly PUE model of `datacenters.cooling` (`DESIGN.md`) give the
annual and seasonal PUE that operators report?

Inputs
------

| Input | File | Basis |
|---|---|---|
| Reported PUE | `google_pue_2025.csv` | Google, *2025 PUE Yearly Report*, US campuses, quarterly and trailing-twelve-month (TTM) PUE, https://www.datacenters.google/efficiency (retrieved 2026-12-21) |
| Facilities | `datacenters/data/us_2026.csv`, `facilities.csv` | inventory, curated or borrowed cooling type, peak PUE |
| Weather | `eudoxys/weather` | reference AMY2018, or NSRDB actual weather of a year |

`google_pue_2025.csv` maps 12 of Google's US campuses to inventory
facilities. "Council Bluffs, Iowa" is mapped to *Google Council Bluffs
(East)*, although Google reports a second Council Bluffs facility (TTM
1.08); "Loudoun County, Virginia" is mapped to *Google Arcola*
(Sterling, VA). Campuses with no inventory facility are left out.

Procedure
---------

1. For each campus, build `Cooling(state,county,2026,weather=W,...)` with
   the facility's cooling type, peak PUE, and operator class from
   `Datacenters.facilities`.
2. Average the hourly PUE by calendar quarter and over the year (flat IT
   load, so the mean is the energy-weighted PUE).
3. Compare the annual mean with the reported TTM PUE (error = modeled −
   reported), and the modeled range of quarterly means (swing) with the
   reported one.

Run with

    python3 datacenters/_validate/cooling.py reference   # no key needed
    python3 datacenters/_validate/cooling.py 2024        # NSRDB, needs a key
    marimo run datacenters/_validate/cooling.py          # notebook (default weather)

The script writes `cooling_results.csv` here (gitignored).

Results
-------

Reference weather (AMY2018), 2026-12-25, inventory with Epoch AI facility
power (peak PUE 1.194-1.208 for the Google sites, except Storey County at
1.329):

| metric | value |
|---|---|
| campuses | 12 |
| bias (annual) | −0.024 |
| mean absolute error (annual) | 0.029 |
| mean modeled quarterly swing | 0.052 |
| mean reported quarterly swing | 0.041 |

The first run (2026-12-21) used the default peak PUE of 1.2 for every
Google site, before the inventory had facility power: bias −0.025, MAE
0.031. Only Storey County changed materially: its error went from −0.072
to −0.050, and its modeled swing from 0.072 to 0.129, matching the
reported 0.13.

By cooling type:

- **Curated or borrowed `water_chiller` and `airside_adiabatic` (6
  campuses).** The annual error is −0.050 to +0.033; Storey County (−0.050)
  and Omaha (+0.033) are the extremes. The modeled swing (0.08-0.13) is
  1.6 to 8 times the reported one at five of the six: Council Bluffs
  (0.10 vs 0.05), Pryor (0.11 vs 0.07), Omaha (0.10 vs 0.02), Papillion
  (0.10 vs 0.04) and The Dalles (0.08 vs 0.01). It matches only at Storey
  County (0.13 vs 0.13), the one site whose Epoch AI peak PUE (1.329) is
  well above 1.2 (#20).
- **Borrowed `liquid_dry_cooler` (6 campuses: Bristow, the three Central
  Ohio campuses, Arcola, Midlothian).** These take the type of a nearby
  Oracle or Microsoft closed-loop site, so they stay at the minimum PUE of
  1.04 in every hour, with no swing. That matches Lancaster (1.04) but
  undershoots the others by 0.02-0.06. Google's own sites are mostly
  cooling-tower designs (Google's 2012 note, Epoch AI imagery), so
  curating their `Cooling` would change these results more than any
  parameter.

The error ranges are not a pass/fail result: no threshold has been set.

Known gaps
----------

- The reported values are for 2025; NSRDB actual weather ends in 2024
  (`datacenters.cooling.NSRDB_LATEST_YEAR`), so the comparison uses 2024
  or reference weather, not the weather of the reported year. Rerun with
  `2024` (needs an NSRDB key) for the NSRDB figures.
- Google's TTM PUE includes Google's own overhead boundary (see the Google
  page); the model's $f$ and $c_{\min}$ for hyperscalers were set from
  the Central Ohio TTM values, so the Ohio rows are not independent.
- Only Google publishes campus PUE by quarter; other operators' facilities
  are not checked.
