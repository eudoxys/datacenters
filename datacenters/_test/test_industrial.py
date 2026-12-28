"""Tests of the data center energy in EIA-861 industrial sales

(`Datacenters.industrial_MWh` and `datacenters._industrial`; fast and offline,
except the test marked `network`)
"""

import eia
import pandas as pd
import pytest

from datacenters import Datacenters, _industrial

@pytest.fixture(name="table")
def synthetic_table(monkeypatch):
    """Synthetic table: two utilities in CA in 2019, one in 2018"""
    table = pd.DataFrame({"year":[2018,2019,2019,2019],"state":["CA","CA","CA","NV"],
        "industrial_MWh":[100,200,50,7]})
    monkeypatch.setattr(_industrial,"read",lambda: table)
    return table

def test_by_state(table): # pylint: disable=unused-argument
    """Energy adds up by state; states with no row are not in the index"""
    result = Datacenters.industrial_MWh(2019)
    assert result.to_dict() == {"CA":250.0,"NV":7.0}
    assert result.index.name == "state"
    assert result.name == "industrial_MWh"
    assert result.dtype == float
    assert Datacenters.industrial_MWh(2018).to_dict() == {"CA":100.0}

def test_years_outside_the_table(table,caplog): # pylint: disable=unused-argument
    """The last year holds after the table; before it there is none, with a warning"""
    pd.testing.assert_series_equal(Datacenters.industrial_MWh(2030),Datacenters.industrial_MWh(2019))
    assert not caplog.records
    assert Datacenters.industrial_MWh(2017).empty
    assert "before 2018" in caplog.text

def test_checked_in_table():
    """The checked-in table matches its definition and the Oregon total of eudoxys/loads#92"""
    table = _industrial.read()
    assert list(table.columns) == _industrial.COLUMNS
    assert (table["industrial_MWh"] > 0).all()
    assert not table.duplicated(["year","utility_id"]).any()
    assert set(table["utility_id"]) == set(_industrial.UTILITIES)
    for utility,(state,facility,(first,last),_,method) in _industrial.UTILITIES.items():
        rows = table[table["utility_id"] == utility]
        assert list(rows["year"]) == list(range(first,last+1))
        assert set(rows["state"]) == {state} and set(rows["facility"]) == {facility}
        assert set(rows["method"]) == {method}
    assert Datacenters.industrial_MWh(2018)["OR"] == pytest.approx(1.964e6,rel=1e-3)

def test_compile_table(monkeypatch):
    """The energy is the utility's sales in the state less those of its other customers"""
    sales = pd.DataFrame({"utility":[1,1,2,2],"state":["CA","NV","OK","OK"],
        "utility_name":["A","A","B","B"],"ind_energy_mwh":[500.0,900.0,30.0,40.0],
        "com_energy_mwh":[1.0,2.0,100.0,200.0]})
    monkeypatch.setattr(eia,"Form861Sales",lambda year: sales)
    monkeypatch.setattr(_industrial,"UTILITIES",{
        2:("OK","Y",(2018,2018),70,"commercial + industrial sales less other customers"),
        1:("CA","X",(2018,2019),100,"industrial sales less others"),
        })
    result = _industrial.compile_table()
    assert list(result.columns) == _industrial.COLUMNS
    assert result[["year","state","utility_id","industrial_MWh"]].values.tolist() == [
        [2018,"CA",1,400],[2018,"OK",2,300],[2019,"CA",1,400]]
    monkeypatch.setattr(_industrial,"UTILITIES",{3:("CA","Z",(2018,2018),0,"industrial sales")})
    with pytest.raises(RuntimeError,match="no EIA-861 sales"):
        _industrial.compile_table()

@pytest.mark.network
def test_table_from_eia(monkeypatch):
    """The 2022 rows are rebuilt from the EIA-861 sales (downloads one file)"""
    monkeypatch.setattr(_industrial,"UTILITIES",{x:(y[0],y[1],(2022,2022),*y[3:])
        for x,y in _industrial.UTILITIES.items() if y[2][0] <= 2022 <= y[2][1]})
    table = _industrial.read()
    expected = table[table["year"] == 2022].set_index("utility_id")["industrial_MWh"].sort_index()
    result = _industrial.compile_table().set_index("utility_id")["industrial_MWh"].sort_index()
    assert len(result) == 5
    pd.testing.assert_series_equal(result,expected,check_dtype=False)
