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
    row = data.iloc[0]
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
        "IT power (MW)":[50]},"no facility is listed in any year"),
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
