"""Tests of `datacenters.cli` (fast, offline)"""

import io

import pandas as pd
import pytest

from datacenters import Datacenters
from datacenters.cli import main

def test_print_csv(capsys):
    """`print` writes the county loads"""
    assert main(["print","-S","VA","-y","2026","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    expected = Datacenters("VA",year=2026)
    assert list(data.columns) == Datacenters.COLUMNS
    assert data["elec_total_MW"].sum() == expected["elec_total_MW"].sum()

def test_print_past_year(capsys):
    """`print -y` accepts a year before the vintage"""
    assert main(["print","-y","2024","-W","none","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=[0,1])
    assert data["elec_total_MW"].sum() == Datacenters(year=2024,weather=False)["elec_total_MW"].sum()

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
    assert main(["print","-y","2017"]) == 1
    assert capsys.readouterr().err.startswith("ERROR [datacenters]:")

def test_print_interconnection(capsys):
    """`print -I` keeps the counties of the interconnection"""
    assert main(["print","-I","ercot","-y","2028","-W","none","-f","csv"]) == 0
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

SHAPE = "datetime,shape\n" + "".join(f"2028-07-01 {h:02d}:00:00+00:00,{x}\n"
    for h,x in enumerate([0.9,1.0,1.1,1.0]))

def test_print_loadshape_county(capsys,tmp_path):
    """`print -C -L` writes the county load at each date/time"""
    shape = tmp_path / "shape.csv"
    shape.write_text(SHAPE)
    assert main(["print","-S","TN","-C","Shelby","-y","2028","-L",str(shape),
        "-W","none","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    flat = Datacenters("TN","Shelby",year=2028,weather=False).loc["elec_total_MW"].iloc[0]
    assert list(data.columns) == Datacenters.COLUMNS
    assert list(data["elec_total_MW"]) == pytest.approx([x*flat for x in [0.9,1.0,1.1,1.0]])

def test_print_loadshape_counties(capsys,tmp_path):
    """`print -L` writes one column per county; `-B` selects the columns"""
    shape = tmp_path / "shape.csv"
    shape.write_text(SHAPE)
    assert main(["print","-S","VA","-B","PJM","-y","2028","-L",str(shape),"-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    flat = Datacenters("VA",year=2028)["elec_total_MW"]
    assert list(data.columns) == [Datacenters.column_name("VA",x) for x in flat.index]
    assert len(data) == 4
    assert main(["print","-S","TX","-B","PJM","-L",str(shape),"-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert data.columns.empty

def test_loadshape_errors(capsys,tmp_path):
    """A bad load shape file, or `-L` with `facilities`, is a one-line error"""
    bad = tmp_path / "bad.csv"
    bad.write_text("hour,shape\nfirst,1\nsecond,1\n")
    good = tmp_path / "shape.csv"
    good.write_text(SHAPE)
    for argv in [["print","-S","TN","-C","Shelby","-L",str(bad)],
            ["print","-S","TN","-C","Shelby","-L",str(tmp_path / "missing.csv")],
            ["facilities","-L",str(good)]]:
        assert main(argv) == 1
        assert capsys.readouterr().err.startswith("ERROR [datacenters]:")

def test_print_weather(capsys,tmp_path):
    """`print -W` selects the weather; `none` gives the IT load only"""
    assert main(["print","-S","TN","-C","Shelby","-y","2028","-W","none","-f","csv"]) == 0
    it_only = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0).iloc[:,0]
    assert it_only["elec_cooling_MW"] == 0
    for value in ("reference","2020",None):
        argv = ["print","-S","TN","-C","Shelby","-y","2028","-f","csv"]
        if value is not None:
            argv += ["-W",value]
        assert main(argv) == 0
        data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0).iloc[:,0]
        assert data["elec_cooling_MW"] > 0
        assert data["elec_baseload_MW"] > it_only["elec_baseload_MW"]
    path = tmp_path / "weather.csv"
    from datacenters import cooling
    cooling.get_weather("TN","Shelby",2024).to_csv(path)
    assert main(["print","-S","TN","-C","Shelby","-y","2028","-W",str(path),"-f","csv"]) == 0
    assert main(["print","-S","TN","-C","Shelby","-W",str(tmp_path / "missing.csv")]) == 1
    assert capsys.readouterr().err.startswith("ERROR [datacenters]:")

def test_facilities_weather(capsys):
    """`facilities` adds the annual PUE unless `-W none`"""
    assert main(["facilities","-S","TN","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert (data["annual_pue"] > 1).all()
    assert {"operator","cooling","cooling_from","peak_pue"} <= set(data.columns)
    assert main(["facilities","-S","TN","-W","none","-f","csv"]) == 0
    data = pd.read_csv(io.StringIO(capsys.readouterr().out),index_col=0)
    assert "annual_pue" not in data.columns

def test_refresh(capsys):
    """`--refresh` gives the same loads, and is for the print command only"""
    args = ["print","-S","TN","-y","2028","-f","csv"]
    assert main(args) == 0
    first = capsys.readouterr().out
    assert main(args+["--refresh"]) == 0
    assert capsys.readouterr().out == first
    assert main(["facilities","-W","none","-r"]) == 1
    assert "refresh" in capsys.readouterr().err
