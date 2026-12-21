r"""@private Generate annual US data center inventories from Epoch AI timelines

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

Names, owners, locations, coordinates and county FIPS codes come from
`data/facilities.csv`, keyed by the Epoch AI name. A facility missing from
it, or without a FIPS code, stops the script with a message naming it, so
it can be added there (`python3 -m datacenters._geocode` fills in missing
FIPS codes).

What is not promised
--------------------

  - The files cover only facilities in the Epoch AI database, which tracks
    large AI data centers. They are not a census of US data centers, and the
    earlier years hold few rows because most tracked facilities were built
    after 2022.
  - Planned power and completion years use the database as retrieved, so
    they reflect what is known at retrieval, not what was announced in that
    year.
  - Epoch AI revises past values; regenerating with a later download can
    change the files. Compare with the summary in `datacenters/data/README.md`.
"""

import argparse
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
    if "Country" in facilities.columns:
        facilities = facilities[facilities["Country"] == "United States"]
    names = set(facilities["Name"])
    timelines = timelines[timelines["Data center"].isin(names)].copy()
    timelines["Date"] = pd.to_datetime(timelines["Date"])
    timelines["IT power (MW)"] = timelines["IT power (MW)"].fillna(0.0)
    if "Power (MW)" not in timelines.columns:
        timelines["Power (MW)"] = float("nan")
    return timelines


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

    for year in range(args.years[0], args.years[1] + 1):
        asof = min(datetime.date(year, 12, 31), retrieved)
        rows = table(snapshot(timelines, asof), facilities)
        path = os.path.join(args.output, f"us_{year}.csv")
        write(rows, path)
        print(f"{path}: snapshot {asof}, {len(rows)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
