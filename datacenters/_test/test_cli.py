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
