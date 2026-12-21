"""Command line interface

See `datacenters` for the command syntax.

Examples
--------

    datacenters print -S VA -y 2026

outputs

                    elec_baseload_MW  elec_net_MW  elec_total_MW  nonelec_baseload_MW  nonelec_total_MW  elec_heating_MW  elec_cooling_MW  elec_dg_MW  nonelec_heating_MW  nonelec_cooling_MW
    county
    Henrico                    562.0        562.0          562.0                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0
    Loudoun                     77.0         77.0           77.0                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0
    Prince William             238.0        238.0          238.0                  0.0               0.0              0.0              0.0         0.0                 0.0                 0.0
"""

import sys
import argparse
import logging
import warnings

import pandas as pd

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
    parser.add_argument("-y","--year",type=int,default=Datacenters.VINTAGE,
        help=f"year of the load (default {Datacenters.VINTAGE})")
    parser.add_argument("-l","--load_factor",type=float,default=1.0,
        help="ratio of average load to reported power (default 1.0)")
    parser.add_argument("-f","--format",choices=["table","csv"],default="table",
        help="output format (default table)")
    parser.add_argument("-d","--debug",action="store_true",help="enable debug logging and traceback on exceptions")
    parser.add_argument("-w","--warning",action="store_true",help="enable warning messages from python")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)
    if not args.warning:
        warnings.simplefilter("ignore")

    try:
        if args.command == "print":
            data = Datacenters(state=args.state,county=args.county,
                year=args.year,load_factor=args.load_factor)
        else:
            data = Datacenters.facilities(year=args.year,load_factor=args.load_factor)
            if args.county is not None and args.state is None:
                raise ValueError("county requires state")
            if args.state is not None:
                data = data[data["state"]==args.state]
            if args.county is not None:
                data = data[data["county"]==args.county]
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

if __name__ == "__main__":
    sys.exit(main())
