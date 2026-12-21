"""Check the curated cooling types in `data/facilities.csv`

Syntax
------

    python3 -m datacenters._cooling

Description
-----------

Lists each facility of `data/facilities.csv` with its `Cooling` type, or,
when the type is empty, the type and facility it borrows (the nearest
facility with a known type, `DESIGN.md` decision 5c). It exits with code 1
when a `Cooling` value is not a key of `datacenters.cooling.COOLING_TYPES`,
or a facility with a `Cooling` value has no `Cooling Source`.

The types are filled in by hand from operator statements, permits, or
Epoch AI satellite notes, with the citation in `Cooling Source`; see
`datacenters/data/README.md`.
"""

import sys

import pandas as pd

from datacenters.datacenters import Datacenters
from datacenters.cooling import COOLING_TYPES

def main(argv:list[str]|None=None) -> int:
    """Check the cooling types; return an exit code"""
    del argv
    curated = pd.read_csv(Datacenters.FACILITIES,dtype=str,keep_default_na=False)
    errors = []
    for name,value,source in curated[["Data Center","Cooling","Cooling Source"]]\
            .itertuples(index=False):
        if value and value not in COOLING_TYPES:
            errors.append(f"{name}: cooling type '{value}' is not in COOLING_TYPES")
        if value and not source:
            errors.append(f"{name}: no Cooling Source for '{value}'")
    if errors:
        for error in errors:
            print(f"ERROR [datacenters._cooling]: {error}",file=sys.stderr)
        return 1
    facilities = Datacenters.facilities(Datacenters.VINTAGE,weather=False)
    with pd.option_context("display.max_rows",None,"display.width",None):
        print(facilities[["Owner","Location","cooling","cooling_from"]].sort_index())
    known = (facilities["cooling_from"] == "").sum()
    print(f"{known} of {len(facilities)} facilities have a curated cooling type")
    return 0

if __name__ == "__main__":
    sys.exit(main())
