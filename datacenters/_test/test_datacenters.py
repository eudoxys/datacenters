"""Tests of `datacenters.datacenters` (fast, offline)"""

import pandas as pd
import pytest

from fips import Counties
from datacenters import Datacenters

ZERO_COLUMNS = [x for x in Datacenters.COLUMNS
    if x not in ("elec_baseload_MW","elec_net_MW","elec_total_MW")]

def test_all_shape():
    """All counties: (state,county) index, standard columns, unique rows"""
    data = Datacenters()
    assert list(data.index.names) == ["state","county"]
    assert list(data.columns) == Datacenters.COLUMNS
    assert data.index.is_unique
    assert len(data) > 0

def test_names_match_fips():
    """Every (state,county) is a fips county"""
    counties = set(Counties()[["ST","COUNTY"]].itertuples(index=False,name=None))
    assert set(Datacenters().index) <= counties

def test_facility_regions():
    """Facility balancing authority and interconnection are those of the fips county"""
    facilities = Datacenters.facilities()
    counties = Counties().set_index(["ST","COUNTY"])
    places = list(zip(facilities["state"],facilities["county"]))
    assert list(facilities["balancing_authority"]) == list(counties.loc[places,"REGION"])
    assert list(facilities["interconnection"]) == list(counties.loc[places,"SYSTEM"])

def test_invariants():
    """Electric columns are equal and nonnegative; the others are zero"""
    for year in (2026,2027,2028,2035):
        data = Datacenters(year=year)
        assert (data["elec_total_MW"] >= 0).all()
        assert (data["elec_baseload_MW"] == data["elec_total_MW"]).all()
        assert (data["elec_net_MW"] == data["elec_total_MW"]).all()
        assert (data[ZERO_COLUMNS] == 0).all().all()

def test_totals():
    """County totals add up to the facility loads"""
    for year,load_factor in [(2026,1.0),(2028,0.6)]:
        facilities = Datacenters.facilities(year,load_factor)
        data = Datacenters(year=year,load_factor=load_factor)
        assert data["elec_total_MW"].sum() == pytest.approx(facilities["elec_total_MW"].sum())
        assert facilities["elec_total_MW"].sum() == pytest.approx(load_factor*sum(
            Datacenters.load_MW(x,y,z,year) for x,y,z in facilities[[
                "Current Power MW","Planned Final Power MW","Expected Completion Year"
                ]].itertuples(index=False)))

def test_vintage_is_current_power():
    """In the vintage year the load is the current power, unless the
    planned power is due that year"""
    facilities = Datacenters.facilities(Datacenters.VINTAGE)
    due = (facilities["Expected Completion Year"] == Datacenters.VINTAGE) \
        & facilities["Planned Final Power MW"].notna()
    assert (facilities.loc[~due,"elec_total_MW"] == facilities.loc[~due,"Current Power MW"]).all()
    assert (facilities.loc[due,"elec_total_MW"] == facilities.loc[due,"Planned Final Power MW"]).all()

def test_load_factor_scales():
    """The load factor scales the load"""
    one = Datacenters(year=2028)["elec_total_MW"]
    half = Datacenters(year=2028,load_factor=0.5)["elec_total_MW"]
    assert (half == one * 0.5).all()

def test_load_rule():
    """Planned power is reached as a step in the completion year"""
    nan = float("nan")
    assert Datacenters.load_MW(100,500,2028,2027) == 100
    assert Datacenters.load_MW(100,500,2028,2028) == 500
    assert Datacenters.load_MW(100,500,2028,2040) == 500
    assert Datacenters.load_MW(100,nan,2028,2040) == 100
    assert Datacenters.load_MW(100,500,nan,2040) == 100

def test_state():
    """State selection is indexed by county and equals the state's rows"""
    data = Datacenters("TX",year=2028)
    assert data.index.name == "county"
    assert list(data.columns) == Datacenters.COLUMNS
    assert data["elec_total_MW"].sum() == pytest.approx(
        Datacenters(year=2028).loc["TX","elec_total_MW"].sum())

def test_state_without_datacenters():
    """A state with no data centers gives an empty frame"""
    data = Datacenters("CA")
    assert data.empty
    assert list(data.columns) == Datacenters.COLUMNS

def test_county():
    """County selection is one column indexed by the column names"""
    data = Datacenters("TN","Shelby",year=2028,load_factor=0.8)
    assert data.shape == (len(Datacenters.COLUMNS),1)
    assert list(data.index) == Datacenters.COLUMNS
    assert data.loc["elec_total_MW"].iloc[0] == pytest.approx(
        Datacenters(year=2028,load_factor=0.8).loc[("TN","Shelby"),"elec_total_MW"])

def test_county_without_datacenters():
    """A county with no data centers gives zero load"""
    data = Datacenters("CA","Alameda")
    assert data.shape == (len(Datacenters.COLUMNS),1)
    assert (data == 0).all().all()

SHAPE = [0.9,1.0,1.1,1.0]

def test_loadshape_frame():
    """A frame load shape multiplies the county load at each date/time"""
    index = pd.date_range(start="2028-07-01 00:00:00+0000",periods=4,freq="1h")
    flat = Datacenters("TN","Shelby",year=2028,load_factor=0.8).iloc[:,0]
    data = Datacenters("TN","Shelby",year=2028,load_factor=0.8,
        loadshape=pd.DataFrame(data=SHAPE,index=index))
    assert list(data.columns) == Datacenters.COLUMNS
    assert data.index.equals(index)
    for column in Datacenters.COLUMNS:
        assert list(data[column]) == pytest.approx([x*flat[column] for x in SHAPE])
    assert (data["elec_baseload_MW"] == data["elec_total_MW"]).all()
    assert (data["elec_net_MW"] == data["elec_total_MW"]).all()
    assert (data[ZERO_COLUMNS] == 0).all().all()

def test_loadshape_frame_column_name():
    """A frame load shape may have any single column name"""
    index = pd.date_range(start="2028-07-01",periods=4,freq="1h")
    one = Datacenters("TN","Shelby",year=2028,loadshape=pd.DataFrame({0:SHAPE},index=index))
    two = Datacenters("TN","Shelby",year=2028,loadshape=pd.DataFrame({"shape":SHAPE},index=index))
    assert one.equals(two)

def test_loadshape_dict():
    """A dict load shape is repeated and truncated over the date/time index"""
    flat = Datacenters("TN","Shelby",year=2028).loc["elec_total_MW"].iloc[0]
    data = Datacenters("TN","Shelby",year=2028,loadshape={
        "shape":SHAPE,
        "start":"2028-07-01 00:00:00+0000",
        "end":"2028-07-02 00:00:00+0000",
        "freq":"1h",
        })
    assert len(data) == 25
    assert str(data.index.tz) == "UTC"
    assert list(data["elec_total_MW"]) == pytest.approx([SHAPE[n%4]*flat for n in range(25)])

def test_loadshape_flat_matches():
    """A flat load shape gives the flat county load in every row"""
    flat = Datacenters("TN","Shelby",year=2030).iloc[:,0]
    data = Datacenters("TN","Shelby",year=2030,loadshape={
        "shape":[1.0],"start":"2030-01-01","end":"2030-12-31 23:00","freq":"1h"})
    assert len(data) == 8760
    assert (data == flat).all().all()

def test_loadshape_without_datacenters():
    """A county with no data centers gives zero load at each date/time"""
    data = Datacenters("CA","Alameda",loadshape={
        "shape":SHAPE,"start":"2028-01-01","end":"2028-01-01 05:00","freq":"1h"})
    assert data.shape == (6,len(Datacenters.COLUMNS))
    assert (data == 0).all().all()

def test_county_column_name():
    """The single county column is named COUNTY_ST"""
    assert Datacenters.column_name("TN","Shelby") == "Shelby_TN"
    assert list(Datacenters("TN","Shelby",year=2028).columns) == ["Shelby_TN"]
    assert list(Datacenters("CA","Alameda").columns) == ["Alameda_CA"]

@pytest.mark.parametrize("state",[None,"TX"])
def test_loadshape_counties(state):
    """Without a county, a load shape gives one elec_total_MW column per county"""
    loadshape = {"shape":SHAPE,"start":"2028-07-01 00:00:00+0000",
        "end":"2028-07-01 05:00:00+0000","freq":"1h"}
    flat = Datacenters(state,year=2028)["elec_total_MW"]
    data = Datacenters(state,year=2028,loadshape=loadshape)
    places = flat.index if state is None else [(state,x) for x in flat.index]
    assert list(data.columns) == [Datacenters.column_name(x,y) for x,y in places]
    assert len(data) == 6
    for (st,county),load in zip(places,flat):
        assert list(data[Datacenters.column_name(st,county)]) == pytest.approx(
            [SHAPE[n%4]*load for n in range(6)])

def test_loadshape_state_without_datacenters():
    """A state with no data centers gives rows and no columns"""
    data = Datacenters("CA",loadshape={"shape":[1],"start":"2028-01-01",
        "end":"2028-01-01 03:00","freq":"1h"})
    assert data.shape == (4,0)

INDEX = pd.date_range(start="2028-01-01",periods=4,freq="1h")

@pytest.mark.parametrize("kwargs",[
    {"state":"TN","county":"Shelby","loadshape":[1,2,3]},
    {"state":"TN","county":"Shelby","loadshape":pd.DataFrame({"a":SHAPE,"b":SHAPE},index=INDEX)},
    {"state":"TN","county":"Shelby","loadshape":pd.DataFrame({0:SHAPE})},
    {"state":"TN","county":"Shelby","loadshape":pd.DataFrame({0:[1,-1,1,1]},index=INDEX)},
    {"state":"TN","county":"Shelby","loadshape":pd.DataFrame({0:[1,None,1,1]},index=INDEX)},
    {"state":"TN","county":"Shelby","loadshape":{"shape":[1],"start":"2028-01-01","end":"2028-01-02"}},
    {"state":"TN","county":"Shelby","loadshape":{"shape":[],"start":"2028-01-01","end":"2028-01-02","freq":"1h"}},
    ])
def test_loadshape_errors(kwargs):
    """Invalid load shapes raise ValueError"""
    with pytest.raises(ValueError):
        Datacenters(**kwargs)

@pytest.mark.parametrize("kwargs",[
    {"county":"Shelby"},
    {"year":2025},
    {"year":2026.5},
    {"load_factor":0.0},
    {"load_factor":1.5},
    {"state":"XX"},
    {"state":"TN","county":"Nowhere"},
    ])
def test_errors(kwargs):
    """Invalid arguments raise ValueError"""
    with pytest.raises(ValueError):
        Datacenters(**kwargs)

def test_missing_fips(tmp_path,monkeypatch):
    """A facility with no FIPS code is reported"""
    inventory = pd.read_csv(Datacenters.INVENTORY,dtype={"FIPS":str})
    inventory.loc[0,"FIPS"] = None
    bad = tmp_path / "missing.csv"
    inventory.to_csv(bad,index=False)
    monkeypatch.setattr(Datacenters,"INVENTORY",str(bad))
    with pytest.raises(RuntimeError):
        Datacenters.facilities()

def test_unknown_fips(tmp_path,monkeypatch):
    """A FIPS code missing from fips.Counties is reported"""
    inventory = pd.read_csv(Datacenters.INVENTORY,dtype={"FIPS":str})
    inventory.loc[0,"FIPS"] = "99999"
    bad = tmp_path / "bad.csv"
    inventory.to_csv(bad,index=False)
    monkeypatch.setattr(Datacenters,"INVENTORY",str(bad))
    with pytest.raises(RuntimeError):
        Datacenters.facilities()

@pytest.mark.parametrize("year",range(2018,2027))
def test_inventory_fips(year):
    """Every yearly inventory has a FIPS code in fips.Counties for each row"""
    path = Datacenters.INVENTORY.replace("us_2026.csv",f"us_{year}.csv")
    inventory = pd.read_csv(path,dtype={"FIPS":str})
    assert inventory["FIPS"].notna().all()
    assert set(inventory["FIPS"]) <= set(Counties()["FIPS"])
