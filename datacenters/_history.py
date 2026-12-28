r"""@private Generate annual US data center inventories from Epoch AI timelines

Sites that Epoch AI does not track are added from `data/supplement.csv`.

Maintenance script that regenerates `datacenters/data/us_YYYY.csv` from the
Epoch AI download. Run it from the repository root only when refreshing the
inventories, after `python3 -m datacenters._geocode` has filled in the FIPS
code of any new facility, then update `datacenters/data/README.md`.

Syntax
------

    python3 -m datacenters._history [--source PATH] [--years FIRST LAST]
        [--retrieved DATE] [--output DIR]

Arguments
---------

  - `--source PATH`: the Epoch AI *AI data centers* download, either the
    ZIP file (URL or path, default
    `https://epoch.ai/data/data_centers/data_centers.zip`) or a folder that
    holds `data_centers.csv` and `data_center_timelines.csv`.
  - `--years FIRST LAST`: years to generate (default 2018 2026).
  - `--retrieved DATE`: date the download was retrieved (`YYYY-MM-DD`,
    default today). A year's snapshot is December 31 or this date,
    whichever is earlier, so that no year uses projected values as current.
  - `--output DIR`: folder to write `us_YYYY.csv` to (default:
    `datacenters/data`).

Description
-----------

The Epoch AI *AI data centers* database (see `datacenters/data/README.md`) records, for each
facility, dated observations of IT power capacity (from satellite imagery,
permits and filings) and, after the last observation, projected values.
This script turns those timelines into one inventory table per year.

For each year $y$ with snapshot date $d$, a facility $i$ with timeline
records $(t_k, P_k)$ (date, IT power in MW) is listed when it has at least
one record with $t_k \le d$. Then

  - current power $P_i(d)$ is the IT power of the latest record with
    $t_k \le d$, and `Facility Power MW` is that record's total facility
    power (Epoch AI `Power (MW)`: IT power times Epoch AI's peak PUE);
  - planned final power is $\max_k P_k$ over all records, given only when a
    record after $d$ exceeds $P_i(d)$; its completion year is the year of
    the first record that reaches it, and `Planned Facility Power MW` is
    that record's total facility power;
  - the category is `Operational (>75MW current)` when $P_i(d) > 75$, and
    `Under Construction (planned >75MW; current below threshold)` when
    $P_i(d) \le 75$ and $\max_k P_k > 75$; other facilities are not listed.

The rows of `data/supplement.csv` for year $y$ are then added. They are
sites, or parts of sites, that Epoch AI does not track. The IT power $P$ of a
row depends on its `Basis`:

  - `average`: $P = (E - B) / (H\,\mathrm{PUE})$, where $E$ is the
    electricity use of the year (`Electricity MWh`), $B$ the part of it that
    is not the data center's (`Baseline MWh`), and $H$ the hours of the year.
    This is an average load, not a capacity;
  - `capacity`: $P$ is the IT capacity in service (`IT MW`).

Planned final power is found the same way from the `Peak` columns, and the
category rule is the same. `Facility Power MW` is blank, because the sources
give no peak PUE. A supplement row covers only its own `Year` and is never
carried to another year. A facility that is also listed from Epoch AI in that
year, or that never exceeds 75 MW, stops the script.

Names, owners, locations, coordinates and county FIPS codes come from
`data/facilities.csv`, keyed by the Epoch AI name. A facility missing from
it, or without a FIPS code, stops the script with a message naming it, so
it can be added there (`python3 -m datacenters._geocode` fills in missing
FIPS codes). If the download has no US facility, no timeline record that
names one, a missing column, or no facility listed in any year (for
example after Epoch AI changes its format), the script stops with a
one-line message describing what it found, and writes no file. Every year
is built before any file is written.

What is not promised
--------------------

  - The files cover only facilities in the Epoch AI database, which tracks
    large AI data centers, and the sites in `data/supplement.csv` (2018
    only). They are not a census of US data centers, and the years 2019 to
    2023 hold few rows because most tracked facilities were built after 2022.
  - Planned power and completion years use the database as retrieved, so
    they reflect what is known at retrieval, not what was announced in that
    year.
  - Epoch AI revises past values; regenerating with a later download can
    change the files. Compare with the summary in `datacenters/data/README.md`.
"""

import argparse
import calendar
import csv
import datetime
import io
import os
import sys
import urllib.request
import zipfile

import pandas as pd

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
"""Folder holding the inventory files"""

SOURCE = "https://epoch.ai/data/data_centers/data_centers.zip"
"""Epoch AI download (CC BY 4.0)"""

SUPPLEMENT = os.path.join(FOLDER, "supplement.csv")
"""Curated sites that Epoch AI does not track, by year"""

THRESHOLD_MW = 75
"""IT power above which a facility is listed as operational"""

COLUMNS = [
    "Category", "Data Center", "Owner", "Location", "Latitude", "Longitude",
    "FIPS", "Current Power MW", "Under Construction / Expanding",
    "Planned Final Power MW", "Expected Completion Year", "Notes",
    "Facility Power MW", "Planned Facility Power MW",
]
"""Columns of the inventory files"""

DESCRIPTION = ["Data Center", "Owner", "Location", "Latitude", "Longitude",
               "FIPS"]
"""Columns taken from `facilities.csv`"""

OPERATIONAL = "Operational (>75MW current)"
CONSTRUCTION = "Under Construction (planned >75MW; current below threshold)"


def read_source(source):
    """Return the US timeline records from the Epoch AI download"""
    if os.path.isdir(source):
        def read(name):
            return pd.read_csv(os.path.join(source, name))
    else:
        if source.startswith("http"):
            with urllib.request.urlopen(source) as response:
                data = response.read()
        else:
            with open(source, "rb") as fh:
                data = fh.read()

        def read(name):
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                with archive.open(name) as fh:
                    return pd.read_csv(fh)
    facilities = read("data_centers.csv")
    timelines = read("data_center_timelines.csv")
    _require(facilities, ["Name"], "data_centers.csv")
    _require(timelines, ["Data center", "Date", "IT power (MW)"],
             "data_center_timelines.csv")
    if "Country" in facilities.columns:
        us = facilities[facilities["Country"] == "United States"]
        if us.empty:
            raise RuntimeError(
                "no facility in data_centers.csv has Country 'United States'; "
                f"Country values are {_sample(facilities['Country'])}")
        facilities = us
    names = set(facilities["Name"])
    found = timelines[timelines["Data center"].isin(names)].copy()
    if found.empty:
        raise RuntimeError(
            "no record of data_center_timelines.csv names a US facility of "
            f"data_centers.csv: 'Data center' values are "
            f"{_sample(timelines['Data center'])}, 'Name' values are "
            f"{_sample(facilities['Name'])}")
    timelines = found
    timelines["Date"] = pd.to_datetime(timelines["Date"])
    timelines["IT power (MW)"] = timelines["IT power (MW)"].fillna(0.0)
    if "Power (MW)" not in timelines.columns:
        timelines["Power (MW)"] = float("nan")
    return timelines


def _require(data, columns, name):
    """Raise RuntimeError naming the columns of `name` missing from `data`"""
    missing = [x for x in columns if x not in data.columns]
    if missing:
        raise RuntimeError(f"{name} has no column(s) {missing}; its columns "
                           f"are {list(data.columns)}")


def _sample(values, count=5):
    """Return up to `count` distinct values, most frequent first, for messages"""
    return list(pd.Series(values).value_counts().index[:count])


def _number(value):
    """Format MW values as integers where they are whole"""
    return int(value) if float(value).is_integer() else round(value, 1)


def snapshot(timelines, asof):  # pylint: disable=too-many-locals
    """Return {Epoch AI name: row} for snapshot date `asof`

    Each row holds the inventory columns other than `DESCRIPTION`.
    """
    asof = pd.Timestamp(asof)
    rows = {}
    for name, records in timelines.groupby("Data center", sort=False):
        records = records.sort_values("Date", kind="stable")
        past = records[records["Date"] <= asof]
        if past.empty:
            continue
        last = past.iloc[-1]
        current = float(last["IT power (MW)"])
        future = records[records["Date"] > asof]
        peak = float(records["IT power (MW)"].max())
        expanding = not future.empty \
            and float(future["IT power (MW)"].max()) > current
        if current > THRESHOLD_MW:
            category = OPERATIONAL
        elif peak > THRESHOLD_MW:
            category = CONSTRUCTION
        else:
            continue
        planned = year = planned_facility = ""
        if expanding:
            first = records[records["IT power (MW)"] >= peak].iloc[0]
            planned = _number(peak)
            year = first["Date"].year
            planned_facility = _facility(first["Power (MW)"])
        start = records.iloc[0]["Date"].date()
        if current > 0:
            note = f"IT power per Epoch AI record of {last['Date'].date()}"
        else:
            note = f"Tracked by Epoch AI since {start}; no IT power yet"
        rows[name] = {
            "Category": category,
            "Current Power MW": _number(current),
            "Under Construction / Expanding": "Yes" if expanding else "No",
            "Planned Final Power MW": planned,
            "Expected Completion Year": year,
            "Notes": note,
            "Facility Power MW": _facility(last["Power (MW)"]),
            "Planned Facility Power MW": planned_facility,
        }
    return rows


def _average_mw(energy, baseline, pue, year):
    """Return the average IT power in MW of a year's electricity use in MWh"""
    hours = 8784 if calendar.isleap(int(year)) else 8760
    baseline = 0.0 if pd.isna(baseline) else baseline
    return (energy - baseline) / hours / pue


def supplement(year, path=None):
    """Return {facility name: row} of the curated sites for `year`

    Each row holds the inventory columns other than `DESCRIPTION`.
    """
    data = pd.read_csv(path or SUPPLEMENT)
    rows = {}
    for _, site in data[data["Year"] == year].iterrows():
        name = site["Facility"]
        if name in rows:
            raise RuntimeError(f"{name} is listed twice for {year} in the "
                               "supplement")
        if site["Basis"] == "average":
            current = _average_mw(site["Electricity MWh"],
                                  site["Baseline MWh"], site["PUE"], year)
            peak = float("nan")
            if pd.notna(site["Peak Year"]):
                peak = _average_mw(site["Peak Electricity MWh"],
                                   site["Baseline MWh"], site["PUE"],
                                   site["Peak Year"])
            note = f"Average IT load of {year} from electricity use"
        elif site["Basis"] == "capacity":
            current, peak = site["IT MW"], site["Peak IT MW"]
            note = "IT capacity in service"
        else:
            raise RuntimeError(f"{name} has Basis {site['Basis']!r} in the "
                               "supplement; use 'average' or 'capacity'")
        if pd.isna(current):
            raise RuntimeError(f"{name} has no IT power for {year} in the "
                               "supplement")
        expanding = pd.notna(peak) and peak > current
        if current > THRESHOLD_MW:
            category = OPERATIONAL
        elif expanding and peak > THRESHOLD_MW:
            category = CONSTRUCTION
        else:
            raise RuntimeError(f"{name} never exceeds {THRESHOLD_MW} MW of IT "
                               "power in the supplement")
        rows[name] = {
            "Category": category,
            "Current Power MW": _number(current),
            "Under Construction / Expanding": "Yes" if expanding else "No",
            "Planned Final Power MW": _number(peak) if expanding else "",
            "Expected Completion Year": int(site["Peak Year"])
            if expanding and pd.notna(site["Peak Year"]) else "",
            "Notes": f"{note}; not tracked by Epoch AI (supplement.csv)",
            "Facility Power MW": "",
            "Planned Facility Power MW": "",
        }
    return rows


def _facility(value):
    """Format a total facility power, or blank if Epoch AI gives none"""
    return "" if pd.isna(value) else _number(float(value))


def table(rows, facilities):
    """Return the inventory as a list of dicts, sorted"""
    missing = sorted(set(rows) - set(facilities.index))
    if missing:
        raise KeyError(f"add {missing} to facilities.csv")
    nofips = sorted(x for x in rows if not facilities.loc[x, "FIPS"])
    if nofips:
        raise KeyError(f"no FIPS code for {nofips} in facilities.csv; "
                       "run `python3 -m datacenters._geocode`")
    result = []
    for epoch, row in rows.items():
        described = facilities.loc[epoch, DESCRIPTION].to_dict()
        result.append({**described, **row})
    order = {OPERATIONAL: 0, CONSTRUCTION: 1}
    result.sort(key=lambda r: (order[r["Category"]],
                               -float(r["Current Power MW"]),
                               -float(r["Planned Final Power MW"] or 0),
                               r["Data Center"]))
    return [{c: r[c] for c in COLUMNS} for r in result]


def write(rows, path):
    """Write rows as CSV"""
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    """Generate the files; return an exit code"""
    parser = argparse.ArgumentParser(
        prog="python3 -m datacenters._history",
        description="Generate annual US data center inventories")
    parser.add_argument("--source", default=SOURCE)
    parser.add_argument("--years", nargs=2, type=int, default=[2018, 2026])
    parser.add_argument("--retrieved",
                        default=datetime.date.today().isoformat())
    parser.add_argument("--output", default=FOLDER)
    args = parser.parse_args(argv)

    timelines = read_source(args.source)
    facilities = pd.read_csv(os.path.join(FOLDER, "facilities.csv"),
                             index_col="Epoch AI Name", dtype={"FIPS": str},
                             keep_default_na=False)
    retrieved = datetime.date.fromisoformat(args.retrieved)

    # build every year before writing any, so a failure leaves the files as
    # they were
    tables = {}
    tracked = {}
    for year in range(args.years[0], args.years[1] + 1):
        asof = min(datetime.date(year, 12, 31), retrieved)
        tracked[year] = snapshot(timelines, asof)
        added = supplement(year)
        both = sorted(set(tracked[year]) & set(added))
        if both:
            raise RuntimeError(f"{both} are in both Epoch AI and the "
                               f"supplement for {year}")
        tables[year] = (asof, table({**tracked[year], **added}, facilities))
    # the supplement must not hide a download that yields nothing
    if not any(tracked.values()):
        first = timelines["Date"].min().date()
        raise RuntimeError(
            f"no facility is listed in any year {args.years[0]}-{args.years[1]} "
            f"(records from {first}, retrieved {retrieved}, "
            f"{len(set(timelines['Data center']))} US facilities, highest IT "
            f"power {timelines['IT power (MW)'].max()} MW); no file written")
    for year, (asof, rows) in tables.items():
        path = os.path.join(args.output, f"us_{year}.csv")
        write(rows, path)
        print(f"{path}: snapshot {asof}, {len(rows)} rows")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, KeyError) as err:
        print(f"ERROR [datacenters._history]: {err}", file=sys.stderr)
        sys.exit(1)
