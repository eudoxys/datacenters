"""Test configuration

Fast tests must not download weather, so an autouse fixture replaces
`datacenters.cooling.get_weather` with synthetic weather. Tests marked
`network` get the real `eudoxys/weather` data.
"""

import numpy as np
import pandas as pd
import pytest

from datacenters import cooling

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
