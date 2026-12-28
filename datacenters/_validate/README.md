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
| Facilities | `datacenters/data/us_2026.csv`, `facilities.csv` | inventory (Epoch AI facilities), curated cooling type (all 12 since #21), peak PUE |
| Weather | `eudoxys/weather` | reference AMY2018, or NSRDB actual weather of a year |

`google_pue_2025.csv` maps 12 of Google's US campuses to inventory
facilities. "Council Bluffs, Iowa" is mapped to *Google Council Bluffs
(East)*, although Google reports a second Council Bluffs facility (TTM
1.08); "Loudoun County, Virginia" is mapped to *Google Arcola*
(Sterling, VA). Google also reports Berkeley County, South Carolina, which has
been in the inventory since 2026-12-28 (`supplement.csv`), but is not in this
comparison. For The Dalles and Mayes County, the facility used is the new
buildings that Epoch AI tracks, not the original campus. Campuses with no
inventory facility are left out.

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
1.329), before and after curating the cooling types of Google's sites (#21):

| metric | borrowed types | curated types |
|---|---|---|
| campuses | 12 | 12 |
| bias (annual) | −0.024 | +0.005 |
| mean absolute error (annual) | 0.029 | 0.024 |
| mean modeled quarterly swing | 0.052 | 0.106 |
| mean reported quarterly swing | 0.041 | 0.041 |

Curation removes most of the annual bias, but the modeled swing is now about
2.6 times the reported one. The old mean swing was close to the reported one
only because six campuses on a borrowed `liquid_dry_cooler` had no swing at
all.

| campus | cooling | annual | reported TTM | error | swing | reported swing |
|---|---|---:|---:|---:|---:|---:|
| Bristow, Virginia | `water_chiller` | 1.093 | 1.09 | +0.003 | 0.109 | 0.05 |
| Central Ohio (Columbus), Ohio | `water_chiller` | 1.090 | 1.06 | +0.030 | 0.105 | 0.02 |
| Central Ohio (Lancaster), Ohio | `water_chiller` | 1.089 | 1.04 | +0.049 | 0.101 | 0.00 |
| Central Ohio (New Albany), Ohio | `water_chiller` | 1.090 | 1.06 | +0.030 | 0.104 | 0.02 |
| Council Bluffs, Iowa | `water_chiller` | 1.083 | 1.11 | −0.027 | 0.098 | 0.05 |
| Loudoun County, Virginia | `water_chiller` | 1.094 | 1.08 | +0.014 | 0.110 | 0.03 |
| Mayes County, Oklahoma | `water_chiller` | 1.101 | 1.12 | −0.019 | 0.111 | 0.07 |
| Midlothian, Texas | `water_chiller` | 1.113 | 1.10 | +0.013 | 0.104 | 0.05 |
| Omaha, Nebraska | `water_chiller` | 1.083 | 1.05 | +0.033 | 0.101 | 0.02 |
| Papillion, Nebraska | `water_chiller` | 1.083 | 1.09 | −0.007 | 0.100 | 0.04 |
| Storey County, Nevada | `air_chiller` | 1.104 | 1.14 | −0.036 | 0.144 | 0.13 |
| The Dalles, Oregon | `water_chiller` | 1.077 | 1.10 | −0.023 | 0.080 | 0.01 |

- **Annual PUE.** The six campuses that had borrowed `liquid_dry_cooler`
  improve at Bristow, Arcola and Midlothian (error −0.040 to −0.060 before,
  +0.003 to +0.014 now) and get worse in Central Ohio (−0.020 to 0.000
  before, +0.030 to +0.049 now). Lancaster is the largest error: it reports
  1.04 in every quarter, although it has cooling towers and Google reports
  135.8 million gallons of water consumed there in 2025. A cooling-tower
  campus can therefore run near the model's minimum PUE all year, which the
  `water_chiller` parameters do not reproduce.
- **Seasonal swing.** The 11 `water_chiller` campuses are modeled at
  0.08-0.11 against 0.00-0.07 reported. Only Storey County (`air_chiller`,
  0.144 vs 0.13) is close. This is the model error described in #20, now
  visible at every cooling-tower campus; no parameter was changed here.

**NSRDB 2024 actual weather** (2026-12-25) gives the same picture:

| metric | borrowed types | curated types |
|---|---|---|
| bias (annual) | −0.025 | +0.004 |
| mean absolute error (annual) | 0.030 | 0.025 |
| mean modeled quarterly swing | 0.046 | 0.097 |
| mean reported quarterly swing | 0.041 | 0.041 |

With curated types, no campus's annual PUE differs from the
reference-weather value by more than 0.007. Lancaster is again the largest
error (+0.050).

The first run (2026-12-21) used the default peak PUE of 1.2 for every
Google site, before the inventory had facility power: bias −0.025, MAE
0.031 with the borrowed types.

The error ranges are not a pass/fail result: no threshold has been set.

Known gaps
----------

- The reported values are for 2025; NSRDB actual weather ends in 2024
  (`datacenters.cooling.NSRDB_LATEST_YEAR`), so the comparison uses 2024
  or reference weather, not the weather of the reported year.
- Google's TTM PUE includes Google's own overhead boundary (see the Google
  page); the model's $f$ and $c_{\min}$ for hyperscalers were set from
  the Central Ohio TTM values, so the Ohio rows are not independent.
- Only Google publishes campus PUE by quarter; other operators' facilities
  are not checked.
