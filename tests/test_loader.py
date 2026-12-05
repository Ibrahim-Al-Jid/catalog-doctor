"""The loader must read the real files and fail loudly when they are wrong."""

from __future__ import annotations

import pathlib
import shutil

import pandas as pd
import pytest

from catalog_doctor.loader import (
    CATEGORIES_FILE,
    ITEMS_FILE,
    ORDERS_FILE,
    PRODUCTS_FILE,
    CatalogError,
    load_catalog,
)

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def test_loads_the_catalog_files(catalog):
    assert len(catalog.products) == 15
    assert len(catalog.items) == 41
    assert len(catalog.orders) == 34
    assert len(catalog.categories) == 71


def test_renames_source_columns(catalog):
    assert "category" in catalog.products.columns
    assert "product_category_name" not in catalog.products.columns
    # Olist spells it "lenght"; the loader keeps that out of the package.
    assert "name_length" in catalog.products.columns
    assert "product_name_lenght" not in catalog.products.columns


def test_numeric_columns_are_numbers(catalog):
    assert pd.api.types.is_float_dtype(catalog.products["weight_g"])
    assert pd.api.types.is_numeric_dtype(catalog.items["price"])


def test_as_of_is_the_last_order_date(catalog):
    assert catalog.as_of.date().isoformat() == "2018-08-18"


def test_missing_file_explains_how_to_fix_it(tmp_path):
    with pytest.raises(CatalogError) as error:
        load_catalog(tmp_path)
    assert "fetch_data.py" in str(error.value)


def test_missing_column_is_reported(tmp_path):
    for name in (PRODUCTS_FILE, CATEGORIES_FILE, ITEMS_FILE, ORDERS_FILE):
        shutil.copy(FIXTURES / name, tmp_path / name)
    broken = pd.read_csv(tmp_path / PRODUCTS_FILE).drop(columns=["product_weight_g"])
    broken.to_csv(tmp_path / PRODUCTS_FILE, index=False)

    with pytest.raises(CatalogError) as error:
        load_catalog(tmp_path)
    assert "weight_g" in str(error.value)  # the loader reports its own column names


def test_blank_product_id_is_rejected(tmp_path):
    for name in (PRODUCTS_FILE, CATEGORIES_FILE, ITEMS_FILE, ORDERS_FILE):
        shutil.copy(FIXTURES / name, tmp_path / name)
    products = pd.read_csv(tmp_path / PRODUCTS_FILE)
    products.loc[0, "product_id"] = None
    products.to_csv(tmp_path / PRODUCTS_FILE, index=False)

    with pytest.raises(CatalogError):
        load_catalog(tmp_path)
