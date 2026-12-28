"""Tests of `datacenters.datacenters` (fast, offline)"""

import pandas as pd
import pytest

from fips import Counties
from datacenters import Datacenters, cooling, _history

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
    for year in (2018,2022,2025,2026,2027,2028,2035):
        data = Datacenters(year=year,weather=False)
        assert (data["elec_total_MW"] >= 0).all()
        assert (data["elec_baseload_MW"] == data["elec_total_MW"]).all()
        assert (data["elec_net_MW"] == data["elec_total_MW"]).all()
        assert (data[ZERO_COLUMNS] == 0).all().all()

def test_totals():
    """County totals add up to the facility loads"""
    for year,load_factor in [(2018,1.0),(2024,0.6),(2026,1.0),(2028,0.6)]:
        facilities = Datacenters.facilities(year,load_factor)
        data = Datacenters(year=year,load_factor=load_factor,weather=False)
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
    flat = Datacenters("TN","Shelby",year=2028,load_factor=0.8,weather=False).iloc[:,0]
    data = Datacenters("TN","Shelby",year=2028,load_factor=0.8,weather=False,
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
    flat = Datacenters("TN","Shelby",year=2028,weather=False).loc["elec_total_MW"].iloc[0]
    data = Datacenters("TN","Shelby",year=2028,weather=False,loadshape={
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
    flat = Datacenters("TN","Shelby",year=2030,weather=False).iloc[:,0]
    data = Datacenters("TN","Shelby",year=2030,weather=False,loadshape={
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
    flat = Datacenters(state,year=2028,weather=False)["elec_total_MW"]
    data = Datacenters(state,year=2028,weather=False,loadshape=loadshape)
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
    {"year":2017},
    {"year":2025.5},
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

@pytest.mark.parametrize("year",range(Datacenters.FIRST_YEAR,Datacenters.VINTAGE))
def test_past_year(year):
    """A past year has the facilities and current power of its own inventory"""
    path = Datacenters.INVENTORY.replace("us_2026.csv",f"us_{year}.csv")
    assert Datacenters.inventory_path(year) == path
    inventory = pd.read_csv(path).set_index("Data Center")
    facilities = Datacenters.facilities(year,weather=False)
    assert list(facilities.index) == list(inventory.index)
    assert (facilities["elec_total_MW"] == inventory["Current Power MW"]).all()
    assert (facilities["peak_pue"] >= 1 + facilities["operator"].map(cooling.OVERHEAD_PU)
        + facilities["operator"].map(cooling.COOLING_MIN_PU)).all()

def test_inventory_path():
    """The vintage inventory serves the vintage and later years"""
    for year in (Datacenters.VINTAGE,Datacenters.VINTAGE+1,2040):
        assert Datacenters.inventory_path(year) == Datacenters.INVENTORY

@pytest.mark.parametrize("year",[2017,2024.5])
def test_facilities_year_errors(year):
    """Facilities of an unsupported year raise ValueError"""
    with pytest.raises(ValueError):
        Datacenters.facilities(year,weather=False)

@pytest.mark.parametrize("year",range(2018,2027))
def test_supplement_sites(year):
    """Every supplement row of the year is in the inventory, with a source"""
    supplement = pd.read_csv(_history.SUPPLEMENT)
    listed = Datacenters.facilities(year,weather=False)
    assert set(supplement.loc[supplement["Year"]==year,"Facility"]) <= set(listed.index)
    assert supplement["Source"].notna().all()
    # each site stays listed once it has appeared
    assert set(supplement.loc[supplement["Year"]<year,"Facility"]) <= set(listed.index)

def test_the_dalles():
    """The Dalles: utility sales above those of 2005, held once Epoch AI's buildings run"""
    site = "Google The Dalles (original campus)"
    load = {y:Datacenters.facilities(y,weather=False)["elec_total_MW"][site] for y in range(2018,2027)}
    assert load[2018] == pytest.approx((625830-93554)/8760/1.11,abs=0.05)
    assert load[2024] == load[2025] == load[2026]

def test_threshold():
    """Operational facilities have more than 40 MW of IT power, the others no more"""
    for year in range(2018,2027):
        facilities = Datacenters.facilities(year,weather=False)
        operational = facilities["Category"] == _history.OPERATIONAL
        assert ((facilities["Current Power MW"] > 40) == operational).all()

def test_past_year_places():
    """A place with no data center in the inventory of the year has no load"""
    assert Datacenters("TN",year=2018).empty
    assert (Datacenters("TN","Shelby",year=2018).iloc[:,0] == 0).all()

def test_past_year_weather():
    """A past year uses its own actual weather, or the latest NSRDB year"""
    data = Datacenters(year=2023)
    assert data.attrs["weather_year"] == 2023
    assert (data["elec_cooling_MW"] >= 0).all()
    assert data["elec_cooling_MW"].sum() > 0
    assert Datacenters(year=2025).attrs["weather_year"] == cooling.NSRDB_LATEST_YEAR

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

# weather-dependent cooling load (DESIGN.md; synthetic weather from conftest.py)

def test_cooling_invariants():
    """With weather: total = net = baseload + cooling, cooling >= 0, others zero"""
    data = Datacenters(year=2028)
    assert list(data.columns) == Datacenters.COLUMNS
    assert (data["elec_cooling_MW"] >= 0).all()
    assert data["elec_total_MW"].values == pytest.approx(
        (data["elec_baseload_MW"] + data["elec_cooling_MW"]).values)
    assert (data["elec_net_MW"] == data["elec_total_MW"]).all()
    others = [x for x in ZERO_COLUMNS if x != "elec_cooling_MW"]
    assert (data[others] == 0).all().all()
    assert data.attrs["weather_year"] == cooling.NSRDB_LATEST_YEAR

def test_cooling_shapes():
    """Without a load shape, the frames keep the IT-only shapes"""
    for args in [(),("TX",),("TN","Shelby")]:
        with_weather = Datacenters(*args,year=2028)
        without = Datacenters(*args,year=2028,weather=False)
        assert with_weather.shape == without.shape
        assert with_weather.index.equals(without.index)

def test_cooling_baseload():
    """Baseload is IT load times 1 + fixed overhead of each facility"""
    facilities = Datacenters.facilities(2028,weather=False)
    data = Datacenters(year=2028)
    expected = (facilities["elec_total_MW"]
        * (1 + facilities["operator"].map(cooling.OVERHEAD_PU))).sum()
    assert data["elec_baseload_MW"].sum() == pytest.approx(expected)

def test_cooling_annual_pue():
    """A county's total over its IT load is the IT-weighted annual PUE"""
    facilities = Datacenters.facilities(2028)
    shelby = facilities[(facilities["state"]=="TN")&(facilities["county"]=="Shelby")]
    load = Datacenters("TN","Shelby",year=2028).loc["elec_total_MW"].iloc[0]
    assert load == pytest.approx((shelby["elec_total_MW"]*shelby["annual_pue"]).sum())
    assert (facilities["annual_pue"] >= 1).all()
    assert (facilities["annual_pue"] <= facilities["peak_pue"] + 1e-12).all()

def test_cooling_load_factor_it_only():
    """The load factor scales IT load, so the total scales with it"""
    one = Datacenters("TN","Shelby",year=2028).iloc[:,0]
    half = Datacenters("TN","Shelby",year=2028,load_factor=0.5).iloc[:,0]
    assert half.values == pytest.approx(0.5 * one.values)

def test_cooling_hourly_county():
    """A flat load shape gives hourly loads whose mean is the annual average"""
    loadshape = {"shape":[1.0],"start":"2028-01-01 00:00:00+0000",
        "end":"2028-12-31 23:00:00+0000","freq":"1h"}
    hourly = Datacenters("TN","Shelby",year=2028,loadshape=loadshape)
    annual = Datacenters("TN","Shelby",year=2028).iloc[:,0]
    assert len(hourly) == 8784
    assert list(hourly.columns) == Datacenters.COLUMNS
    for column in ("elec_baseload_MW","elec_cooling_MW","elec_total_MW"):
        assert hourly[column].mean() == pytest.approx(annual[column])
    assert hourly["elec_cooling_MW"].std() > 0
    assert (hourly["elec_baseload_MW"] == hourly["elec_baseload_MW"].iloc[0]).all()

def test_cooling_hourly_counties():
    """Without a county, each column is that county's hourly total"""
    loadshape = {"shape":SHAPE,"start":"2028-07-01 00:00:00+0000",
        "end":"2028-07-01 23:00:00+0000","freq":"1h"}
    data = Datacenters("TX",year=2028,loadshape=loadshape)
    one = Datacenters("TX","Milam",year=2028,loadshape=loadshape)
    assert data["Milam_TX"].values == pytest.approx(one["elec_total_MW"].values)

def test_cooling_loadshape_scales_it():
    """The load shape multiplies IT load; cooling follows each hour's weather"""
    index = pd.date_range("2028-07-01 00:00:00+0000",periods=4,freq="1h")
    flat = Datacenters("TN","Shelby",year=2028,loadshape=pd.DataFrame({0:[1.0]*4},index=index))
    shaped = Datacenters("TN","Shelby",year=2028,loadshape=pd.DataFrame({0:SHAPE},index=index))
    assert shaped["elec_total_MW"].values == pytest.approx(flat["elec_total_MW"].values*SHAPE)

def test_cooling_caller_weather(tmp_path):
    """Caller weather from a frame, a file, or a dict by county"""
    weather = cooling.get_weather("TN","Shelby",2024).copy()
    weather["temperature_degF"] += 15
    path = tmp_path / "hot.csv"
    weather.to_csv(path)
    base = Datacenters("TN","Shelby",year=2028).iloc[:,0]
    frame = Datacenters("TN","Shelby",year=2028,weather=weather).iloc[:,0]
    assert frame["elec_cooling_MW"] > base["elec_cooling_MW"]
    assert frame["elec_baseload_MW"] == pytest.approx(base["elec_baseload_MW"])
    assert Datacenters("TN","Shelby",year=2028,weather=str(path)).iloc[:,0].values \
        == pytest.approx(frame.values)
    assert Datacenters("TN","Shelby",year=2028,weather={"Shelby_TN":weather}).iloc[:,0].values \
        == pytest.approx(frame.values)
    assert Datacenters("TN","Shelby",year=2028,weather=weather).attrs["weather_year"] is None

def test_cooling_reference_and_year():
    """Reference weather and a weather year give the year in attrs"""
    assert Datacenters("TN","Shelby",year=2028,weather="reference").attrs["weather_year"] is None
    data = Datacenters("TN","Shelby",year=2028,weather=2020)
    assert data.attrs["weather_year"] == 2020
    assert Datacenters("TN","Shelby",year=2028,weather=False).attrs["weather_year"] is None

@pytest.mark.parametrize("weather",[True,1.5,["x"],{"Nowhere_TN":"x.csv"}])
def test_cooling_weather_errors(weather):
    """Invalid weather, or a dict without the selected county, is a ValueError"""
    with pytest.raises(ValueError):
        Datacenters("TN","Shelby",year=2028,weather=weather)

def test_cooling_no_weather_without_facilities(monkeypatch):
    """No weather is read for places without data centers"""
    def fail(*args):
        raise AssertionError("weather read")
    monkeypatch.setattr(cooling,"get_weather",fail)
    assert (Datacenters("CA","Alameda").iloc[:,0] == 0).all()
    assert Datacenters("CA").empty

def test_facility_cooling_types():
    """Curated types are kept; others take the nearest curated facility's type"""
    facilities = Datacenters.facilities(2028,weather=False)
    curated = pd.read_csv(Datacenters.FACILITIES,dtype=str,keep_default_na=False)
    known = curated[curated["Cooling"]!=""].set_index("Data Center")
    assert set(facilities["cooling"]) <= set(cooling.COOLING_TYPES)
    for name,row in facilities.iterrows():
        if name in known.index:
            assert row["cooling"] == known.loc[name,"Cooling"]
            assert row["cooling_from"] == ""
        else:
            assert row["cooling_from"] in known.index
            assert row["cooling"] == known.loc[row["cooling_from"],"Cooling"]
    assert facilities.loc["AWS New Albany","cooling_from"] == "Google New Albany"
    google = curated[curated["Owner"]=="Google"]
    assert (google["Cooling"] != "").all()

def test_facility_peak_pue_default(tmp_path,monkeypatch):
    """Without facility power in the inventory, the peak PUE is the class default"""
    inventory = pd.read_csv(Datacenters.INVENTORY,dtype={"FIPS":str})
    inventory = inventory.drop(columns=["Facility Power MW","Planned Facility Power MW"])
    path = tmp_path / "us_2026.csv"
    inventory.to_csv(path,index=False)
    monkeypatch.setattr(Datacenters,"INVENTORY",str(path))
    facilities = Datacenters.facilities(2028,weather=False)
    assert (facilities["peak_pue"] == facilities["operator"].map(cooling.PEAK_PUE)).all()

def test_facility_peak_pue_checked_in():
    """The checked-in inventory gives each facility its facility over IT power"""
    facilities = Datacenters.facilities(2026,weather=False)
    current = facilities[(facilities["Current Power MW"] > 0)
        & facilities["Facility Power MW"].notna()
        & ~(facilities["Expected Completion Year"] <= 2026)]
    assert current["peak_pue"].values == pytest.approx(
        (current["Facility Power MW"] / current["Current Power MW"]).values)
    assert (facilities["peak_pue"] >= 1 + facilities["operator"].map(cooling.OVERHEAD_PU)
        + facilities["operator"].map(cooling.COOLING_MIN_PU)).all()

def test_facility_peak_pue_inventory(tmp_path,monkeypatch):
    """With facility power, the peak PUE is facility over IT power"""
    inventory = pd.read_csv(Datacenters.INVENTORY,dtype={"FIPS":str})
    inventory["Facility Power MW"] = inventory["Current Power MW"] * 1.3
    inventory["Planned Facility Power MW"] = inventory["Planned Final Power MW"] * 1.25
    path = tmp_path / "us_2026.csv"
    inventory.to_csv(path,index=False)
    monkeypatch.setattr(Datacenters,"INVENTORY",str(path))
    facilities = Datacenters.facilities(2026,weather=False)
    running = facilities[(facilities["Current Power MW"] > 0)
        & ~(facilities["Expected Completion Year"] <= 2026)]
    assert running["peak_pue"].values == pytest.approx(1.3)
    later = Datacenters.facilities(2040,weather=False)
    planned = later[later["Planned Final Power MW"].notna()]
    assert planned["peak_pue"].values == pytest.approx(1.25)

def test_facility_cooling_errors(tmp_path,monkeypatch):
    """No known cooling type, or an unknown one, is a RuntimeError"""
    curated = pd.read_csv(Datacenters.FACILITIES,dtype=str,keep_default_na=False)
    for values in ("","bogus"):
        bad = curated.copy()
        bad["Cooling"] = values
        path = tmp_path / f"facilities_{values or 'empty'}.csv"
        bad.to_csv(path,index=False)
        monkeypatch.setattr(Datacenters,"FACILITIES",str(path))
        with pytest.raises(RuntimeError):
            Datacenters.facilities(2028,weather=False)
