"""Tests of `datacenters._history` and `datacenters._cooling` (fast, offline)"""

import pandas as pd

from datacenters import _history, _cooling

def test_history_facility_power(tmp_path):
    """The yearly files carry Epoch AI total facility power"""
    source = tmp_path / "source"
    source.mkdir()
    pd.DataFrame({"Name":["Colossus 1"],"Country":["United States"]})\
        .to_csv(source / "data_centers.csv",index=False)
    pd.DataFrame({"Data center":["Colossus 1"]*2,"Date":["2025-01-01","2028-01-01"],
        "IT power (MW)":[150,300],"Power (MW)":[210,420]})\
        .to_csv(source / "data_center_timelines.csv",index=False)
    output = tmp_path / "output"
    output.mkdir()
    assert _history.main(["--source",str(source),"--years","2026","2026",
        "--retrieved","2026-12-21","--output",str(output)]) == 0
    data = pd.read_csv(output / "us_2026.csv")
    assert list(data.columns) == _history.COLUMNS
    row = data.set_index("Data Center").loc["Colossus 1"]
    assert (row["Current Power MW"],row["Facility Power MW"]) == (150,210)
    assert (row["Planned Final Power MW"],row["Planned Facility Power MW"]) == (300,420)

def test_history_no_facility_power(tmp_path):
    """Without Epoch AI `Power (MW)`, the facility power is blank"""
    source = tmp_path / "source"
    source.mkdir()
    pd.DataFrame({"Name":["Colossus 1"]}).to_csv(source / "data_centers.csv",index=False)
    pd.DataFrame({"Data center":["Colossus 1"],"Date":["2025-01-01"],
        "IT power (MW)":[150]}).to_csv(source / "data_center_timelines.csv",index=False)
    assert _history.main(["--source",str(source),"--years","2026","2026",
        "--retrieved","2026-12-21","--output",str(tmp_path)]) == 0
    assert pd.read_csv(tmp_path / "us_2026.csv")["Facility Power MW"].isna().all()

def test_cooling_check(capsys):
    """The curated cooling types are valid and cited"""
    assert _cooling.main() == 0
    assert "have a curated cooling type" in capsys.readouterr().out

import pytest

def _source(tmp_path,facilities,timelines):
    """Write a synthetic Epoch AI folder"""
    source = tmp_path / "source"
    source.mkdir(exist_ok=True)
    pd.DataFrame(facilities).to_csv(source / "data_centers.csv",index=False)
    pd.DataFrame(timelines).to_csv(source / "data_center_timelines.csv",index=False)
    return source

TIMELINE = {"Data center":["Colossus 1"],"Date":["2025-01-01"],"IT power (MW)":[150]}

@pytest.mark.parametrize("facilities,timelines,message",[
    ({"Name":["Colossus 1"],"Country":["USA"]},TIMELINE,"Country values are ['USA']"),
    ({"Name":["Colossus One"]},TIMELINE,"'Name' values are ['Colossus One']"),
    ({"Name":["Colossus 1"]},{"Data center":["Colossus 1"],"Date":["2025-01-01"],
        "IT Power (MW)":[150]},"no column(s) ['IT power (MW)']"),
    ({"Name":["Colossus 1"]},{"Data center":["Colossus 1"],"Date":["2025-01-01"],
        "IT power (MW)":[30]},"no facility is listed in any year"),
    ])
def test_history_writes_nothing_on_bad_source(tmp_path,facilities,timelines,message):
    """A download that yields no facility is an error, and no file is written"""
    output = tmp_path / "output"
    output.mkdir()
    (output / "us_2026.csv").write_text("kept\n")
    source = _source(tmp_path,facilities,timelines)
    with pytest.raises(RuntimeError,match=message.replace("(","\\(").replace(")","\\)").replace("[","\\[").replace("]","\\]")):
        _history.main(["--source",str(source),"--years","2025","2026",
            "--retrieved","2026-12-21","--output",str(output)])
    assert (output / "us_2026.csv").read_text() == "kept\n"
    assert not (output / "us_2025.csv").exists()

def test_history_facility_power_implausible(tmp_path):
    """Facility power that is not more than IT power is left blank"""
    source = _source(tmp_path,{"Name":["Colossus 1"]},{**TIMELINE,"Power (MW)":[150]})
    assert _history.main(["--source",str(source),"--years","2025","2025",
        "--retrieved","2026-12-21","--output",str(tmp_path)]) == 0
    assert pd.read_csv(tmp_path / "us_2025.csv")["Facility Power MW"].isna().all()

SUPPLEMENT = {"Year":2020,"Facility":"Meta Altoona","Basis":"average","Data Year":2020,
    "Electricity MWh":878400.0,"Baseline MWh":None,"Share":None,"PUE":1.25,"Power MW":None}

def _supplement(tmp_path,*rows):
    """Write a supplement with one row per dict of changes"""
    path = tmp_path / "supplement.csv"
    pd.DataFrame([{**SUPPLEMENT,**x} for x in rows or [{}]]).to_csv(path,index=False)
    return path

def test_supplement_average(tmp_path):
    """Electricity use becomes average IT power over the hours of the data year"""
    path = _supplement(tmp_path,{},{"Year":2021,"Data Year":2021,"Electricity MWh":1095000.0})
    row = _history.supplement(2020,path)["Meta Altoona"]
    assert row["Current Power MW"] == 80 # 878400 MWh / 8784 h / 1.25
    assert row["Category"] == _history.OPERATIONAL
    assert (row["Planned Final Power MW"],row["Expected Completion Year"]) == (100,2021)
    last = _history.supplement(2021,path)["Meta Altoona"]
    assert (last["Current Power MW"],last["Planned Final Power MW"]) == (100,"")
    assert _history.supplement(2022,path) == {} # not carried to another year

def test_supplement_baseline_share_held(tmp_path):
    """The baseline and share apply, and a held value uses the hours of its data year"""
    path = _supplement(tmp_path,{"Year":2022,"Electricity MWh":2*878400.0+1000,
        "Baseline MWh":1000.0,"Share":0.5})
    row = _history.supplement(2022,path)["Meta Altoona"]
    assert row["Current Power MW"] == 80
    assert "of 2020" in row["Notes"]

def test_supplement_capacity(tmp_path):
    """Capacity is divided by the PUE if one is given; a later year decides a small site"""
    capacity = {"Basis":"capacity","Electricity MWh":None}
    path = _supplement(tmp_path,{**capacity,"PUE":None,"Power MW":30.0},
        {**capacity,"Year":2021,"PUE":1.4,"Power MW":126.0})
    row = _history.supplement(2020,path)["Meta Altoona"]
    assert (row["Category"],row["Current Power MW"]) == (_history.CONSTRUCTION,30)
    assert (row["Planned Final Power MW"],row["Expected Completion Year"]) == (90,2021)

@pytest.mark.parametrize("rows,message",[
    ([{"Basis":"guess"}],"Basis 'guess'"),
    ([{"PUE":None}],"no IT power"),
    ([{"Electricity MWh":1000.0,"Baseline MWh":2000.0}],"no IT power"),
    ([{"Electricity MWh":1000.0}],"never exceeds 40 MW"),
    ([{},{}],"listed twice"),
    ])
def test_supplement_errors(tmp_path,rows,message):
    """An unusable supplement row is an error"""
    with pytest.raises(RuntimeError,match=message):
        _history.supplement(2020,_supplement(tmp_path,*rows))

def test_supplement_overlap(tmp_path,monkeypatch):
    """A site in both Epoch AI and the supplement is an error"""
    monkeypatch.setattr(_history,"SUPPLEMENT",
        str(_supplement(tmp_path,{"Year":2025,"Facility":"Colossus 1"})))
    source = _source(tmp_path,{"Name":["Colossus 1"]},TIMELINE)
    with pytest.raises(RuntimeError,match="both Epoch AI and the supplement"):
        _history.main(["--source",str(source),"--years","2025","2025",
            "--retrieved","2026-12-21","--output",str(tmp_path)])

def test_supplement_does_not_hide_empty_download(tmp_path):
    """Supplement rows do not count as a download that yields facilities"""
    source = _source(tmp_path,{"Name":["Colossus 1"]},TIMELINE)
    with pytest.raises(RuntimeError,match="no facility is listed in any year"):
        _history.main(["--source",str(source),"--years","2018","2018",
            "--retrieved","2026-12-21","--output",str(tmp_path)])
    assert not (tmp_path / "us_2018.csv").exists()
