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
