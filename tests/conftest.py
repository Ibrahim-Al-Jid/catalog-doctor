"""Shared fixtures.

`tests/fixtures/` holds a 15-row slice of the real Olist catalog, picked so
that every detector has something to bite on: uncategorised rows, a product
with no dimensions, zero-weight rows, two pairs of ids with identical
attributes, density outliers, and two ordinary products.
"""

from __future__ import annotations

import pathlib

import pytest

from catalog_doctor.detectors import build_context, run_detectors
from catalog_doctor.loader import load_catalog

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def catalog():
    return load_catalog(FIXTURES)


@pytest.fixture(scope="session")
def ctx(catalog):
    return build_context(catalog)


@pytest.fixture(scope="session")
def findings(ctx):
    return {finding.detector: finding for finding in run_detectors(ctx)}


@pytest.fixture(scope="session")
def findings_list(ctx):
    return run_detectors(ctx)
