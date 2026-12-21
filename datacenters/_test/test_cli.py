"""Tests of `datacenters.cli` (fast, offline)"""

import io

import pandas as pd

from datacenters import Datacenters
from datacenters.cli import main

def test_print_csv(capsys):
    """`print` writes the county loads"""
    assert main(["print","-S","VA","-y","2026","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    expected = Datacenters("VA",year=2026)
    assert list(data.columns) == Datacenters.COLUMNS
    assert data["elec_total_MW"].sum() == expected["elec_total_MW"].sum()

def test_print_table(capsys):
    """`print` writes a table by default"""
    assert main(["print","-S","TN","-C","Shelby"]) == 0
    assert "elec_total_MW" in capsys.readouterr().out

def test_facilities(capsys):
    """`facilities` writes the selected facilities"""
    assert main(["facilities","-S","TN","-C","Shelby","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert len(data) > 0
    assert (data["state"] == "TN").all() and (data["county"] == "Shelby").all()

def test_facilities_county_requires_state(capsys):
    """`facilities` rejects a county without a state"""
    assert main(["facilities","-C","Shelby"]) == 1
    assert capsys.readouterr().err.startswith("ERROR [datacenters]:")

def test_error(capsys):
    """Errors give a one-line message and exit code 1"""
    assert main(["print","-y","2020"]) == 1
    assert capsys.readouterr().err.startswith("ERROR [datacenters]:")

def test_print_interconnection(capsys):
    """`print -I` keeps the counties of the interconnection"""
    assert main(["print","-I","ercot","-y","2028","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=[0,1])
    facilities = Datacenters.facilities(year=2028)
    expected = facilities[facilities["interconnection"]=="ERCOT"]
    assert len(data) > 0
    assert set(data.index.get_level_values("state")) == {"TX"}
    assert data["elec_total_MW"].sum() == expected["elec_total_MW"].sum()

def test_print_balancing_authority_state(capsys):
    """`print -S -B` keeps the counties of the state in the balancing authority"""
    assert main(["print","-S","VA","-B","PJM","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert list(data.index) == list(Datacenters("VA").index)
    assert main(["print","-S","TX","-B","PJM","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert data.empty

def test_facilities_regions(capsys):
    """`facilities -B -I` keeps the facilities in both"""
    assert main(["facilities","-B","PJM","-I","EAST","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert len(data) > 0
    assert (data["balancing_authority"] == "PJM").all()
    assert (data["interconnection"] == "EAST").all()
    assert main(["facilities","-B","PJM","-I","WECC","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert data.empty

def test_regions_errors(capsys):
    """Unknown regions, and a county with a region, are one-line errors"""
    for argv in [["print","-B","XX"],["facilities","-I","XX"],
            ["print","-S","TN","-C","Shelby","-B","SERC"],
            ["print","-S","TN","-C","Shelby","-I","EAST"]]:
        assert main(argv) == 1
        assert capsys.readouterr().err.startswith("ERROR [datacenters]:")
