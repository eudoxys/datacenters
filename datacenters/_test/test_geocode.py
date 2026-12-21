"""Tests of `datacenters._geocode` (networked: US Census geocoder)"""

import pytest

from datacenters._geocode import county_fips

pytestmark = pytest.mark.network

def test_county_fips():
    """Memphis TN is in Shelby County (47157)"""
    assert county_fips(35.1495,-90.049) == "47157"
