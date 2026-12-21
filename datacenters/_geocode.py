"""@private Assign county FIPS codes to the facilities

Maintenance script that fills in the `FIPS` column of the curated
`datacenters/data/facilities.csv` from the latitude and longitude of each
facility, using the US Census Bureau geocoder
(https://geocoding.geo.census.gov/geocoder/). By default only rows with no
FIPS code are geocoded, so codes corrected by hand are kept; `--refresh`
geocodes every row. Run it from the repository root after adding
facilities, then `python3 -m datacenters._history` to copy the codes into
the yearly inventories:

    python3 -m datacenters._geocode [--refresh] [--debug]

`FIPS` is the five-digit zero-padded county FIPS code, kept as a string.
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
    """Fill in the `FIPS` column of `facilities.csv`

    Arguments
    ---------

      - `argv`: command line arguments (default `sys.argv[1:]`)

    Returns
    -------

      - `int`: exit code (0 on success)
    """
    parser = argparse.ArgumentParser(prog="python3 -m datacenters._geocode")
    parser.add_argument("-d","--debug",action="store_true",help="enable debug logging and traceback on exceptions")
    parser.add_argument("-r","--refresh",action="store_true",help="geocode every facility, replacing existing FIPS codes")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)
    try:
        path = os.path.join(DATADIR,"facilities.csv")
        data = pd.read_csv(path,dtype=str,keep_default_na=False)
        lookup = {}
        for row in data.index:
            if data.loc[row,"FIPS"] and not args.refresh:
                continue
            key = (float(data.loc[row,"Latitude"]),float(data.loc[row,"Longitude"]))
            if key not in lookup:
                lookup[key] = county_fips(*key)
            data.loc[row,"FIPS"] = lookup[key]
            _logger.debug(f"{data.loc[row,'Data Center']}: {lookup[key]}")
        data.to_csv(path,index=False,header=True,lineterminator="\n")
        return 0
    except Exception as err: # pylint: disable=broad-exception-caught
        if args.debug:
            raise
        print(f"ERROR [datacenters._geocode]: {err}",file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
