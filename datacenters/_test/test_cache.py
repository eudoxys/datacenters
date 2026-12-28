"""Tests of the cache of `datacenters.datacenters` (fast, offline)"""

import hashlib
import json
import os

import pandas as pd
import pytest

import weather.weather
from cache import Cache
from datacenters import Datacenters, cooling, datacenters

LOADSHAPE = {"shape":[0.9,1.0,1.1],"start":"2028-02-28 12:00:00+0000",
    "end":"2028-03-01 12:00:00+0000","freq":"1h"}

INPUTS = (0,"004751b748e32de9")
"""Cache version, and digest of the inputs of the cached loads at that version"""

INVENTORY_COLUMNS = ["Data Center","Owner","Latitude","Longitude","FIPS",
    "Current Power MW","Planned Final Power MW","Expected Completion Year",
    "Facility Power MW","Planned Facility Power MW"]

@pytest.fixture(autouse=True)
def empty_cache(offline_cache,monkeypatch,tmp_path_factory): # pylint: disable=unused-argument
    """Give each test of this module an empty cache folder"""
    monkeypatch.setattr(Cache,"CACHEDIR",str(tmp_path_factory.mktemp("empty")))

def files():
    """Get the cache files relative to the package folder"""
    root = os.path.join(Cache.CACHEDIR,"datacenters")
    return sorted(os.path.relpath(os.path.join(path,name),root).replace(os.sep,"/")
        for path,_,names in os.walk(root) for name in names)

@pytest.fixture(name="reads")
def count_reads(monkeypatch):
    """List the (state,county,year) of the weather read"""
    result = []
    get_weather = cooling.get_weather
    def counted(state,county,year):
        result.append((state,county,year))
        return get_weather(state,county,year)
    monkeypatch.setattr(cooling,"get_weather",counted)
    return result

def digest():
    """Get the digest of the inputs that cache names do not identify"""
    inputs = Datacenters._model()
    for name in ("INVENTORY","HISTORY","FACILITIES"):
        del inputs[name] # paths depend on the installation
    result = hashlib.sha256(json.dumps(inputs,sort_keys=True).encode())
    result.update(str(weather.weather._version).encode())
    for year in range(Datacenters.FIRST_YEAR,Datacenters.VINTAGE+1):
        data = pd.read_csv(Datacenters.inventory_path(year),dtype=str,keep_default_na=False)
        result.update(data[INVENTORY_COLUMNS].to_csv(index=False,lineterminator="\n").encode())
    data = pd.read_csv(Datacenters.FACILITIES,dtype=str,keep_default_na=False)
    data = data[["Data Center","Latitude","Longitude","Cooling"]]
    result.update(data.to_csv(index=False,lineterminator="\n").encode())
    return result.hexdigest()[:16]

def test_version():
    """The cache version increases when an input of the cached loads changes"""
    assert INPUTS == (datacenters._version,digest()), \
        "increase datacenters.datacenters._version, then update INPUTS"

@pytest.mark.parametrize("args,name",[
    (("VA","Loudoun",2024,None),"VA/Loudoun/D_2024_W_2024.csv.gz"),
    (("TN","Shelby",2028,None),"TN/Shelby/D_2028_W_2024.csv.gz"),
    (("TN","Shelby",2028,2020),"TN/Shelby/D_2028_W_2020.csv.gz"),
    (("TN","Shelby",2028,"reference"),"TN/Shelby/D_2028_W.csv.gz"),
    (("VA","Prince William",2026,None),"VA/Prince_William/D_2026_W_2024.csv.gz"),
    ])
def test_names(args,name):
    """Files follow the naming convention"""
    state,county,year,source = args
    Datacenters(state,county,year=year,weather=source)
    assert files() == [f"{datacenters._version}/{name}"]

@pytest.mark.parametrize("kwargs",[
    {},
    {"loadshape":LOADSHAPE},
    {"load_factor":0.7,"loadshape":LOADSHAPE},
    {"weather":"reference"},
    {"weather":2020,"loadshape":LOADSHAPE},
    ])
def test_same_result(kwargs,reads):
    """An empty cache, a full cache and a refresh give the same result"""
    for place in (("TN","Shelby"),("TX",)):
        first = Datacenters(*place,year=2028,**kwargs)
        count = len(reads)
        second = Datacenters(*place,year=2028,**kwargs)
        assert len(reads) == count # no weather read
        third = Datacenters(*place,year=2028,refresh=True,**kwargs)
        assert len(reads) > count
        pd.testing.assert_frame_equal(first,second,check_exact=True,check_freq=False)
        pd.testing.assert_frame_equal(first,third,check_exact=True,check_freq=False)
        assert first.attrs == second.attrs

def test_shared_file(reads):
    """The load factor and the load shape use the same file"""
    Datacenters("TN","Shelby",year=2028)
    Datacenters("TN","Shelby",year=2028,load_factor=0.5)
    Datacenters("TN","Shelby",year=2028,loadshape=LOADSHAPE)
    assert len(reads) == 1
    assert len(files()) == 1

def test_content():
    """A file holds the unit loads on the calendar of the weather year"""
    data = Datacenters("TN","Shelby",year=2028,load_factor=0.5)
    path = Cache(["TN","Shelby","D_2028_W_2024.csv.gz"],
        package="datacenters",version=datacenters._version).pathname
    cached = pd.read_csv(path,index_col="timestamp",parse_dates=True)
    assert list(cached.columns) == ["elec_baseload_MW","elec_cooling_MW"]
    assert cached.index[0] == pd.Timestamp("2024-01-01 00:00:00+0000")
    assert len(cached) == 8784
    assert (cached.mean()/2).to_list() == pytest.approx(
        data.loc[cached.columns,"Shelby_TN"].to_list())

@pytest.mark.parametrize("content",[b"",b"not a gzip file"])
def test_damaged_file(content,reads):
    """A damaged file is replaced"""
    first = Datacenters("TN","Shelby",year=2028)
    path = os.path.join(Cache.CACHEDIR,"datacenters",files()[0])
    with open(path,"rb") as fh:
        good = fh.read()
    for damaged in (content,good[:len(good)//2]):
        with open(path,"wb") as fh:
            fh.write(damaged)
        pd.testing.assert_frame_equal(first,Datacenters("TN","Shelby",year=2028))
    assert len(reads) == 3
    Datacenters("TN","Shelby",year=2028)
    assert len(reads) == 3

def test_unexpected_columns(reads):
    """A file with other columns is replaced"""
    first = Datacenters("TN","Shelby",year=2028)
    path = os.path.join(Cache.CACHEDIR,"datacenters",files()[0])
    pd.DataFrame({"timestamp":["2024-01-01 00:00:00+00:00"],"x":[1]}).to_csv(path,index=False)
    pd.testing.assert_frame_equal(first,Datacenters("TN","Shelby",year=2028))
    assert len(reads) == 2

def test_not_cached(monkeypatch,tmp_path):
    """No file for loads that the name cannot identify, or with no weather"""
    source = cooling.get_weather("TN","Shelby",2024)
    source.to_csv(tmp_path/"weather.csv")
    Datacenters("TN","Shelby",year=2028,weather=False)
    Datacenters("TN","Shelby",year=2028,weather=source)
    Datacenters("TN","Shelby",year=2028,weather=str(tmp_path/"weather.csv"))
    Datacenters("TN","Shelby",year=2028,weather={"Shelby_TN":source})
    Datacenters("WY","Teton",year=2028)
    Datacenters.facilities(2018)
    assert not files()
    monkeypatch.setitem(cooling.OVERHEAD_PU,"other",0.1)
    Datacenters("TN","Shelby",year=2028)
    assert not files()

def test_changed_parameter(monkeypatch):
    """A changed parameter does not use the files of the default parameters"""
    first = Datacenters("TN","Shelby",year=2028)
    monkeypatch.setitem(cooling.OVERHEAD_PU,"other",0.1)
    second = Datacenters("TN","Shelby",year=2028)
    assert (second.loc["elec_baseload_MW"] > first.loc["elec_baseload_MW"]).all()

def test_cachedir(monkeypatch,tmp_path):
    """`Datacenters.CACHEDIR` sets the folder"""
    monkeypatch.setattr(Datacenters,"CACHEDIR",str(tmp_path/"other"))
    Datacenters("TN","Shelby",year=2028)
    assert (tmp_path/"other"/"datacenters"/str(datacenters._version)
        /"TN"/"Shelby"/"D_2028_W_2024.csv.gz").exists()

def test_weather_year_log(caplog):
    """The substituted weather year is logged at INFO with a full cache too"""
    for _ in range(2):
        caplog.clear()
        with caplog.at_level("INFO"):
            Datacenters("TN","Shelby",year=2028)
        assert "using NSRDB 2024" in caplog.text
