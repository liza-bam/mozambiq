"""The HTTPS wrapper verifies against certifi and the modules use it."""

import importlib

import pytest

from data_source_check.core import http


def test_context_loads_certifi_bundle():
    assert http.CONTEXT.get_ca_certs()


@pytest.mark.parametrize(
    "name",
    [
        "reference.jrc_flood",
        "reference.era5",
        "reference.ghcnh",
        "reference.ibtracs",
        "reference.nex",
        "reference.noaa_water_levels",
        "assessments.jrc_flood",
        "monitor",
        "evidence._store",
    ],
)
def test_modules_use_wrapper(name):
    module = importlib.import_module(f"data_source_check.{name}")
    assert module.urlopen is http.urlopen
