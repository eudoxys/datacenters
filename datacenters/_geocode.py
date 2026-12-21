"""@private Assign county FIPS codes to the data center inventory

Maintenance script that regenerates `datacenters/data/us_2026_fips.csv` from
the latitude and longitude of each facility in
`datacenters/data/us_2026.csv`, using the US Census Bureau geocoder
(https://geocoding.geo.census.gov/geocoder/). Run it from the repository root
only when the inventory changes:

    python3 -m datacenters._geocode [--debug]

The output has one row per inventory row, in the same order, with the columns
`Data Center`, `Latitude`, `Longitude`, and `FIPS` (five-digit zero-padded
county FIPS code as a string).
"""

import os
import sys
import time
import logging
import argparse

import pandas as pd
import requests

_logger = logging.getLogger(__file__)

GEOCODER = "https://geocoding.geo.census.gov/geocoder/geographies/coordinates"
"""Census Bureau reverse geocoder endpoint"""

DATADIR = os.path.join(os.path.dirname(__file__),"data")
"""Folder holding the inventory"""

def county_fips(lat:float,lon:float,retries:int=3) -> str:
    """Get the county FIPS code of a location

    Arguments
    ---------

      - `lat`: latitude (degrees north)

      - `lon`: longitude (degrees east)

      - `retries`: number of attempts before giving up

    Returns
    -------

      - `str`: five-digit county FIPS code

    Exceptions
    ----------

      - `RuntimeError`: the geocoder did not return exactly one county
    """
    params = {
        "x": lon,
        "y": lat,
        "benchmark": "Public_AR_Current",
        "vintage": "Current_Current",
        "layers": "Counties",
        "format": "json",
        }
    for attempt in range(retries):
        try:
            reply = requests.get(GEOCODER,params=params,timeout=30)
            reply.raise_for_status()
            counties = reply.json()["result"]["geographies"]["Counties"]
            if len(counties) != 1:
                raise RuntimeError(f"{lat=}, {lon=}: {len(counties)} counties found")
            _logger.debug(f"{lat=}, {lon=}: {counties[0]['GEOID']} {counties[0]['NAME']}")
            return counties[0]["GEOID"]
        except requests.RequestException as err:
            _logger.debug(f"{lat=}, {lon=}, {attempt=}: {err}")
            time.sleep(2**attempt)
    raise RuntimeError(f"{lat=}, {lon=}: geocoder failed after {retries} attempts")

def main(argv:list[str]|None=None) -> int:
    """Regenerate `us_2026_fips.csv`

    Arguments
    ---------

      - `argv`: command line arguments (default `sys.argv[1:]`)

    Returns
    -------

      - `int`: exit code (0 on success)
    """
    parser = argparse.ArgumentParser(prog="python3 -m datacenters._geocode")
    parser.add_argument("-d","--debug",action="store_true",help="enable debug logging and traceback on exceptions")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)
    try:
        data = pd.read_csv(os.path.join(DATADIR,"us_2026.csv"))
        lookup = {}
        fips = []
        for lat,lon in data[["Latitude","Longitude"]].itertuples(index=False):
            if (lat,lon) not in lookup:
                lookup[(lat,lon)] = county_fips(lat,lon)
            fips.append(lookup[(lat,lon)])
        result = data[["Data Center","Latitude","Longitude"]].copy()
        result["FIPS"] = fips
        result.to_csv(os.path.join(DATADIR,"us_2026_fips.csv"),index=False,header=True)
        return 0
    except Exception as err: # pylint: disable=broad-exception-caught
        if args.debug:
            raise
        print(f"ERROR [datacenters._geocode]: {err}",file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
