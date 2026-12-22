"""Tests of `datacenters.cooling` (fast and offline, except those marked `network`)"""

import os

import numpy as np
import pandas as pd
import pytest

from datacenters import cooling
from datacenters.cooling import Cooling,wetbulb_degF

def test_wetbulb_stull():
    """Stull's check value: 20 °C and 50% RH give 13.7 °C wet bulb"""
    assert (wetbulb_degF(68,50) - 32) / 1.8 == pytest.approx(13.7,abs=0.05)

def test_wetbulb_below_drybulb():
    """Wet bulb does not exceed dry bulb, and is near it at saturation"""
    temperature = np.linspace(0,110,23)
    for humidity in (10,50,90):
        assert (wetbulb_degF(temperature,humidity) <= temperature + 0.5).all()
    assert wetbulb_degF(80,99) == pytest.approx(80,abs=1)

def test_wetbulb_clips():
    """Inputs outside Stull's range are clipped"""
    assert wetbulb_degF(80,120) == wetbulb_degF(80,99)
    assert wetbulb_degF(80,1) == wetbulb_degF(80,5)

@pytest.mark.parametrize("owner,expected",[
    ("Google","hyperscaler"),("QTS / Meta","hyperscaler"),("Microsoft","hyperscaler"),
    ("xAI (SpaceXAI)","other"),("CoreWeave (Galaxy)","other"),("QTS","other"),
    ])
def test_operator_class(owner,expected):
    """Owners naming a hyperscaler are hyperscalers"""
    assert cooling.operator_class(owner) == expected

def test_cooling_types():
    """Every cooling type has a driver and a free-cooling limit"""
    assert len(cooling.COOLING_TYPES) == 10
    for driver,free in cooling.COOLING_TYPES.values():
        assert driver in ("dry","wet")
        assert free is None or 40 <= free <= 113

def test_on_calendar_leap():
    """February 29 takes February 28 when the weather has none"""
    weather = cooling.get_weather("TN","Shelby",None)
    index = cooling.year_index(2028)
    data = cooling.on_calendar(weather,index)
    assert data.index.equals(index)
    assert len(data) == 8784
    assert data.loc["2028-02-29 05:00:00+00:00"].equals(
        weather.loc["2018-02-28 05:00:00+00:00"].rename(pd.Timestamp("2028-02-29 05:00:00+00:00")))
    assert data.loc["2028-07-01 12:00:00+00:00"].equals(
        weather.loc["2018-07-01 12:00:00+00:00"].rename(pd.Timestamp("2028-07-01 12:00:00+00:00")))

def test_on_calendar_naive_and_missing():
    """A naive index is UTC; an hour with no weather is an error"""
    weather = cooling.get_weather("TN","Shelby",2024)
    naive = pd.date_range("2030-03-01",periods=3,freq="1h")
    assert len(cooling.on_calendar(weather,naive)) == 3
    with pytest.raises(ValueError):
        cooling.on_calendar(weather.iloc[:24],naive)

def test_cooling_pu_bounds():
    """Cooling overhead stays between the minimum and the peak"""
    design = pd.Series(np.linspace(20,90,1000))
    driver = pd.Series([-10.0,45.0,60.0,200.0])
    value = cooling.cooling_pu(driver,design,"water_chiller",1.4,"other")
    assert value.iloc[0] == value.iloc[1] == pytest.approx(cooling.COOLING_MIN_PU["other"])
    assert value.iloc[-1] == pytest.approx(1.4 - 1 - cooling.OVERHEAD_PU["other"])
    assert value.is_monotonic_increasing

def test_cooling_pu_free_all_year():
    """A design condition below the free-cooling limit gives the minimum"""
    design = pd.Series(np.linspace(20,80,100))
    value = cooling.cooling_pu(design,design,"liquid_waterside",1.2,"hyperscaler")
    assert (value == cooling.COOLING_MIN_PU["hyperscaler"]).all()

def test_cooling_pu_crac():
    """With no economizer, cooling rises from the lowest hour"""
    design = pd.Series(np.linspace(20,80,101))
    value = cooling.cooling_pu(design,design,"crac",1.4,"other")
    assert value.iloc[0] == pytest.approx(cooling.COOLING_MIN_PU["other"])
    assert value.iloc[50] > value.iloc[0]

@pytest.mark.parametrize("args,error",[
    (("water_chiller",1.05,"other"),RuntimeError),
    (("unknown",1.4,"other"),ValueError),
    (("water_chiller",1.4,"unknown"),ValueError),
    ])
def test_cooling_pu_errors(args,error):
    """An inconsistent peak PUE, cooling type, or operator class is an error"""
    series = pd.Series([50.0,60.0])
    with pytest.raises(error):
        cooling.cooling_pu(series,series,*args)

def test_cooling_frame():
    """`Cooling` gives the PUE of each hour of the year"""
    data = Cooling("TN","Shelby",2028,cooling="air_chiller",peak_pue=1.4,operator="other")
    assert list(data.columns) == ["driver_degF","pue","cooling_pu","overhead_pu"]
    assert len(data) == 8784
    assert data.attrs["weather_year"] == cooling.NSRDB_LATEST_YEAR
    assert (data["pue"] == 1 + data["overhead_pu"] + data["cooling_pu"]).all()
    assert data["pue"].min() >= 1 + 0.06 + 0.02 - 1e-12
    assert data["pue"].max() <= 1.4 + 1e-12
    assert Cooling("TN","Shelby",2028,weather="reference").attrs["weather_year"] is None
    assert Cooling("TN","Shelby",2028,weather=2020).attrs["weather_year"] == 2020

def test_cooling_default_peak():
    """The default peak PUE is the operator class's"""
    data = Cooling("TN","Shelby",2028,cooling="crac",operator="hyperscaler")
    assert data["pue"].max() == pytest.approx(cooling.PEAK_PUE["hyperscaler"])

def test_cooling_errors():
    """Unknown cooling types and weather are errors"""
    with pytest.raises(ValueError):
        Cooling("TN","Shelby",2028,cooling="unknown")
    with pytest.raises(ValueError):
        Cooling("TN","Shelby",2028,weather=1.5)

def test_read_weather(tmp_path):
    """Caller weather is read from a frame or a CSV file, naive times as UTC"""
    weather = cooling.get_weather("TN","Shelby",2024)
    path = tmp_path / "weather.csv"
    weather.tz_localize(None).to_csv(path)
    data = cooling.read_weather(str(path))
    assert str(data.index.tz) == "UTC"
    assert data.equals(cooling.read_weather(weather))

@pytest.mark.parametrize("weather",[
    "missing.csv",
    pd.DataFrame({"temperature_degF":[1.0]}),
    pd.DataFrame({"temperature_degF":[1.0],"humidity_pc":[50.0]}),
    pd.DataFrame({"temperature_degF":[np.nan],"humidity_pc":[50.0]},
        index=pd.DatetimeIndex(["2024-01-01"])),
    [1,2,3],
    ])
def test_read_weather_errors(weather):
    """Weather with no file, column, date/time index, or values is an error"""
    with pytest.raises(ValueError):
        cooling.read_weather(weather)

def test_read_weather_bad_dates(tmp_path):
    """A CSV whose first column is not a date/time is an error"""
    path = tmp_path / "bad.csv"
    path.write_text("hour,temperature_degF,humidity_pc\nfirst,50,50\n")
    with pytest.raises(ValueError):
        cooling.read_weather(str(path))

def test_caller_weather_design():
    """With caller weather, the design condition is the default NSRDB year's"""
    hot = cooling.get_weather("TN","Shelby",2024).copy()
    hot["temperature_degF"] += 10
    base = Cooling("TN","Shelby",2028,cooling="air_chiller")
    data = Cooling("TN","Shelby",2028,weather=hot,cooling="air_chiller")
    assert data["pue"].mean() > base["pue"].mean()
    assert data["pue"].max() <= cooling.PEAK_PUE["other"] + 1e-12

@pytest.mark.network
def test_reference_weather_network():
    """Real reference weather gives a PUE between its bounds (downloads OEDI data)"""
    data = Cooling("TN","Shelby",2028,weather="reference",
        cooling="water_chiller",peak_pue=1.4,operator="other")
    assert len(data) == 8784
    assert 1.08 < data["pue"].mean() < 1.4

@pytest.mark.network
@pytest.mark.skipif(not os.path.exists(os.path.expanduser("~/.nsrdb/credentials.json")),
    reason="no NSRDB credentials")
def test_nsrdb_weather_network():
    """Real NSRDB weather of the latest year is the default (needs an NSRDB key)"""
    data = Cooling("TN","Shelby",2028,cooling="water_chiller",peak_pue=1.4)
    assert data.attrs["weather_year"] == cooling.NSRDB_LATEST_YEAR
    assert 1.08 < data["pue"].mean() < 1.4
