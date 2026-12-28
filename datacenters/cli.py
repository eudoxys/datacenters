"""Command line interface

See `datacenters` for the command syntax. The examples use `-W none`
(IT load only), whose output needs no weather; the default adds the
cooling load with NSRDB weather.

Examples
--------

    datacenters print -S VA -y 2026 -W none

outputs

                    elec_baseload_MW  elec_net_MW  elec_total_MW  nonelec_baseload_MW  nonelec_total_MW  elec_heating_MW  elec_cooling_MW  elec_dg_MW  nonelec_heating_MW  nonelec_cooling_MW
    county
    Chesterfield                82.0         82.0           82.0                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0
    Henrico                    691.3        691.3          691.3                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0
    Loudoun                    451.7        451.7          451.7                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0
    Mecklenburg                205.4        205.4          205.4                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0
    Prince William             323.0        323.0          323.0                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0

    datacenters print -B PJM -y 2028 -W none -f csv

outputs

    state,county,elec_baseload_MW,elec_net_MW,elec_total_MW,nonelec_baseload_MW,nonelec_total_MW,elec_heating_MW,elec_cooling_MW,elec_dg_MW,nonelec_heating_MW,nonelec_cooling_MW
    IL,Cook,93.8,93.8,93.8,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    IL,DeKalb,62.5,62.5,62.5,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    IL,DuPage,68.0,68.0,68.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    NJ,Cumberland,50.0,50.0,50.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Fairfield,137.0,137.0,137.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Franklin,2532.9,2532.9,2532.9,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Trumbull,214.0,214.0,214.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    OH,Wood,422.0,422.0,422.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    PA,Columbia,169.0,169.0,169.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    PA,Lancaster,92.0,92.0,92.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Chesterfield,113.0,113.0,113.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Henrico,787.3,787.3,787.3,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Loudoun,451.7,451.7,451.7,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Mecklenburg,205.4,205.4,205.4,0.0,0.0,0.0,0.0,0.0,0.0,0.0
    VA,Prince William,586.0,586.0,586.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

With the load shape file `shape.csv`

    datetime,shape
    2028-07-01 00:00:00+00:00,0.9
    2028-07-01 01:00:00+00:00,1.0
    2028-07-01 02:00:00+00:00,1.1
    2028-07-01 03:00:00+00:00,1.0

the command

    datacenters print -S VA -B PJM -y 2028 -L shape.csv -W none

outputs one column per county

                               Chesterfield_VA  Henrico_VA  Loudoun_VA  Mecklenburg_VA  Prince William_VA
    datetime
    2028-07-01 00:00:00+00:00            101.7      708.57      406.53          184.86              527.4
    2028-07-01 01:00:00+00:00            113.0      787.30      451.70          205.40              586.0
    2028-07-01 02:00:00+00:00            124.3      866.03      496.87          225.94              644.6
    2028-07-01 03:00:00+00:00            113.0      787.30      451.70          205.40              586.0
"""

import sys
import argparse
import logging
import warnings

import pandas as pd

from fips import Counties

from datacenters.datacenters import Datacenters

_logger = logging.getLogger(__file__)

def main(argv:list[str]|None=None) -> int:
    """Command line entry point

    Arguments
    ---------

      - `argv`: command line arguments (default `sys.argv[1:]`)

    Returns
    -------

      - `int`: exit code (0 on success)
    """
    parser = argparse.ArgumentParser(prog="datacenters",
        description="Data center industrial loads by US county",
        epilog="See https://www.eudoxys.com/datacenters for full documentation.")
    parser.add_argument("command",choices=["print","facilities"],
        help="print county loads, or the facility inventory with loads")
    parser.add_argument("-S","--state",help="state abbreviation, e.g., TX (default all)")
    parser.add_argument("-C","--county",help="county name, e.g., Shelby (requires --state)")
    parser.add_argument("-B","--balancing-authority",
        help="balancing authority (fips.Counties REGION, a FERC market region), e.g., PJM (default all)")
    parser.add_argument("-I","--interconnection",
        help="interconnection (fips.Counties SYSTEM: EAST, WECC, ERCOT, AK, HI) (default all)")
    parser.add_argument("-y","--year",type=int,default=Datacenters.VINTAGE,
        help=f"year of the load, {Datacenters.FIRST_YEAR} or later (default {Datacenters.VINTAGE})")
    parser.add_argument("-l","--load_factor",type=float,default=1.0,
        help="ratio of average load to reported power (default 1.0)")
    parser.add_argument("-L","--loadshape",
        help="CSV file of a load shape: a date/time column then one column of multipliers (print only; default flat)")
    parser.add_argument("-W","--weather",default=None,
        help="weather of the cooling load: YEAR (NSRDB), reference (COMstock AMY2018), "
            "none (no cooling), or a CSV file of temperature_degF and humidity_pc "
            "(default: NSRDB weather of the year, or of the latest NSRDB year)")
    parser.add_argument("-r","--refresh",action="store_true",
        help="calculate the county loads again and replace their cache files (print only)")
    parser.add_argument("-f","--format",choices=["table","csv"],default="table",
        help="output format (default table)")
    parser.add_argument("-d","--debug",action="store_true",help="enable debug logging and traceback on exceptions")
    parser.add_argument("-w","--warning",action="store_true",help="enable warning messages from python")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)
    if not args.warning:
        warnings.simplefilter("ignore")

    try:
        regions = _regions(args.balancing_authority,args.interconnection)
        if args.command == "print":
            data = _print(args,regions)
        else:
            if args.loadshape is not None:
                raise ValueError("loadshape is accepted only by the print command")
            if args.refresh:
                raise ValueError("refresh is accepted only by the print command")
            data = _facilities(args,regions)
        if args.format == "csv":
            data.to_csv(sys.stdout)
        else:
            with pd.option_context("display.max_rows",None,"display.width",None,
                    "display.max_columns",None):
                print(data)
        return 0
    except Exception as err: # pylint: disable=broad-exception-caught
        if args.debug:
            raise
        print(f"ERROR [datacenters]: {err}",file=sys.stderr)
        return 1

def _regions(balancing_authority:str|None,interconnection:str|None) -> dict:
    """@private Validate the region options

    Returns a dict of `Datacenters.facilities` column to value for the
    options given, with values in upper case.
    """
    counties = Counties()
    result = {}
    for column,name,value in [
            ("balancing_authority","REGION",balancing_authority),
            ("interconnection","SYSTEM",interconnection),
            ]:
        if value is None:
            continue
        valid = sorted(set(counties[name]))
        if value.upper() not in valid:
            raise ValueError(f"{column.replace('_',' ')} '{value}' not found "
                f"(valid values are {', '.join(valid)})")
        result[column] = value.upper()
    return result

def _print(args:argparse.Namespace,regions:dict) -> pd.DataFrame:
    """@private Get the county loads for the `print` command"""
    if regions and args.county is not None:
        raise ValueError("county cannot be combined with "
            "balancing authority or interconnection")
    loadshape = None if args.loadshape is None else _loadshape(args.loadshape)
    data = Datacenters(state=args.state,county=args.county,
        year=args.year,load_factor=args.load_factor,loadshape=loadshape,
        weather=_weather(args.weather),refresh=args.refresh)
    if regions and loadshape is not None:
        names = {Datacenters.column_name(x,y) for x,y in _counties(regions)}
        data = data[[x for x in data.columns if x in names]]
    elif regions:
        counties = _counties(regions)
        places = data.index if args.state is None \
            else pd.MultiIndex.from_product([[args.state],data.index])
        data = data[places.isin(counties)]
    return data

def _facilities(args:argparse.Namespace,regions:dict) -> pd.DataFrame:
    """@private Get the selected facilities for the `facilities` command

    The annual PUE is computed after selection, so weather is read only for
    the counties of the facilities shown.
    """
    if args.county is not None and args.state is None:
        raise ValueError("county requires state")
    weather = _weather(args.weather)
    data = Datacenters.facilities(year=args.year,load_factor=args.load_factor,weather=False)
    if args.state is not None:
        data = data[data["state"]==args.state]
    if args.county is not None:
        data = data[data["county"]==args.county]
    for column,value in regions.items():
        data = data[data[column]==value]
    if weather is not False:
        Datacenters._check_weather(weather) # pylint: disable=protected-access
        data = data.copy()
        data["annual_pue"] = Datacenters._annual_pue(data,args.year,weather) # pylint: disable=protected-access
    return data

def _weather(value:str|None) -> int|str|bool|None:
    """@private Get the `weather` argument from the `-W|--weather` option"""
    if value is None:
        return None
    if value.lower() == "none":
        return False
    if value.lower() == "reference":
        return "reference"
    if value.isdigit():
        return int(value)
    return value

def _loadshape(pathname:str) -> pd.DataFrame:
    """@private Read a load shape CSV file

    The first column is the date/time index and the second the load
    multipliers; a header row is required.
    """
    data = pd.read_csv(pathname,index_col=0)
    try:
        data.index = pd.to_datetime(data.index)
    except (ValueError,TypeError) as err:
        raise ValueError(f"loadshape '{pathname}' first column is not a date/time: {err}") from err
    return data

def _counties(regions:dict) -> pd.MultiIndex:
    """@private Get the (`state`,`county`) index of the counties in the regions"""
    counties = Counties()
    for column,value in regions.items():
        name = {"balancing_authority":"REGION","interconnection":"SYSTEM"}[column]
        counties = counties[counties[name]==value]
    return pd.MultiIndex.from_frame(counties[["ST","COUNTY"]],names=["state","county"])

if __name__ == "__main__":
    sys.exit(main())
