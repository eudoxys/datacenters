"""Test configuration

Fast tests must not download weather, so an autouse fixture replaces
`datacenters.cooling.get_weather` with synthetic weather. Tests marked
`network` get the real `eudoxys/weather` data.

Another autouse fixture gives the fast tests a temporary cache folder and no
archive. They share the folder, which is empty at the start of the session. Set `DATACENTERS_CACHEDIR` to the cache folder of the other tests
(default: the folder of the `cache` package).
"""

import os

import cache.cache
import numpy as np
import pandas as pd
import pytest

from datacenters import Datacenters, cooling

if os.environ.get("DATACENTERS_CACHEDIR"):
    cache.Cache.CACHEDIR = os.environ["DATACENTERS_CACHEDIR"]

def synthetic_weather(state:str,county:str,year:int|None) -> pd.DataFrame:
    """Deterministic hourly weather: a seasonal and daily temperature cycle

    Reference weather (`year=None`) is on the 2018 calendar, as in
    `eudoxys/weather`. Warmer by 0.1 °F per degree of latitude below 45°
    (from the state name only, so it differs between counties).
    """
    year = 2018 if year is None else year
    index = cooling.year_index(year)
    day = (index.day_of_year.values - 1) / 365.25
    hour = index.hour.values / 24
    offset = (sum(map(ord,state+county)) % 20) / 2
    temperature = 55 + offset + 25*np.sin(2*np.pi*(day - 0.30)) \
        + 10*np.sin(2*np.pi*(hour - 0.55))
    humidity = 65 - 15*np.sin(2*np.pi*(hour - 0.55))
    return pd.DataFrame({"temperature_degF":temperature.round(1),
        "humidity_pc":humidity.round(1)},index=index)

@pytest.fixture(autouse=True)
def offline_weather(request,monkeypatch):
    """Use synthetic weather unless the test is marked `network`"""
    if request.node.get_closest_marker("network") is None:
        monkeypatch.setattr(cooling,"get_weather",synthetic_weather)

@pytest.fixture(name="session_cachedir",scope="session")
def make_session_cachedir(tmp_path_factory):
    """Temporary cache folder of the fast tests"""
    return str(tmp_path_factory.mktemp("cache"))

@pytest.fixture(autouse=True)
def offline_cache(request,monkeypatch,session_cachedir):
    """Use a temporary cache and no archive unless the test is marked `network`"""
    if request.node.get_closest_marker("network") is None:
        monkeypatch.setattr(cache.Cache,"CACHEDIR",session_cachedir)
        monkeypatch.setattr(cache.cache,"ARCHIVES",[])
        monkeypatch.setattr(Datacenters,"CACHEDIR",None)
