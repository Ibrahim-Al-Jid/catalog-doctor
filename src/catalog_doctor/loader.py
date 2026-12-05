"""Load the Olist catalog files into typed frames.

The raw CSVs come from the public Olist dataset:
https://github.com/olist/work-at-olist-data/tree/master/datasets

Column names keep Olist's own spelling, including the "product_name_lenght"
typo, so every column can be checked against the source file. A small rename
map exposes the shorter names the rest of the package uses.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PRODUCTS_FILE = "olist_products_dataset.csv"
CATEGORIES_FILE = "product_category_name_translation.csv"
ITEMS_FILE = "olist_order_items_dataset.csv"
ORDERS_FILE = "olist_orders_dataset.csv"
SELLERS_FILE = "olist_sellers_dataset.csv"

# Source column -> name used in the package.
PRODUCT_RENAME = {
    "product_category_name": "category",
    "product_name_lenght": "name_length",
    "product_description_lenght": "description_length",
    "product_photos_qty": "photos_qty",
    "product_weight_g": "weight_g",
    "product_length_cm": "length_cm",
    "product_height_cm": "height_cm",
    "product_width_cm": "width_cm",
}

NUMERIC_PRODUCT_COLUMNS = [
    "name_length",
    "description_length",
    "photos_qty",
    "weight_g",
    "length_cm",
    "height_cm",
    "width_cm",
]

REQUIRED_PRODUCT_COLUMNS = ["product_id", "category", *NUMERIC_PRODUCT_COLUMNS]
REQUIRED_ITEM_COLUMNS = ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"]
REQUIRED_ORDER_COLUMNS = ["order_id", "order_status", "order_purchase_timestamp"]


class CatalogError(ValueError):
    """Raised when the catalog files are missing or unusable."""


@dataclass(frozen=True)
class Catalog:
    """The four files Catalog Doctor reads, plus the path they came from."""

    products: pd.DataFrame
    categories: pd.DataFrame
    items: pd.DataFrame
    orders: pd.DataFrame
    sellers: pd.DataFrame
    source_dir: Path

    @property
    def as_of(self) -> pd.Timestamp:
        """Last order date in the data, used as the catalog's 'today'."""
        return pd.to_datetime(self.orders["order_purchase_timestamp"]).max()


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise CatalogError(
            f"{path} is missing. Run `python3 scripts/fetch_data.py --out data/raw` first."
        )
    return pd.read_csv(path, dtype={"product_id": "string", "order_id": "string", "seller_id": "string"})


def _require_columns(frame: pd.DataFrame, columns: list[str], filename: str) -> None:
    missing = [c for c in columns if c not in frame.columns]
    if missing:
        raise CatalogError(f"{filename} is missing required columns: {', '.join(missing)}")


def _coerce(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Turn numeric columns into numbers; unparseable cells become NaN."""
    for column in columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def load_catalog(data_dir: str | Path) -> Catalog:
    """Read the Olist catalog files and return them typed and validated."""
    data_dir = Path(data_dir)

    products = _read_csv(data_dir / PRODUCTS_FILE)
    products = products.rename(columns=PRODUCT_RENAME)
    _require_columns(products, REQUIRED_PRODUCT_COLUMNS, PRODUCTS_FILE)
    products = _coerce(products, NUMERIC_PRODUCT_COLUMNS)
    products["category"] = products["category"].astype("string").str.strip()

    if products["product_id"].isna().any():
        raise CatalogError(f"{PRODUCTS_FILE} contains rows with no product_id")

    categories = _read_csv(data_dir / CATEGORIES_FILE)
    _require_columns(categories, ["product_category_name", "product_category_name_english"], CATEGORIES_FILE)
    categories = categories.rename(
        columns={
            "product_category_name": "category",
            "product_category_name_english": "category_en",
        }
    )
    for column in ("category", "category_en"):
        categories[column] = categories[column].astype("string").str.strip()

    items = _read_csv(data_dir / ITEMS_FILE)
    _require_columns(items, REQUIRED_ITEM_COLUMNS, ITEMS_FILE)
    items = _coerce(items, ["order_item_id", "price", "freight_value"])

    orders = _read_csv(data_dir / ORDERS_FILE)
    _require_columns(orders, REQUIRED_ORDER_COLUMNS, ORDERS_FILE)
    orders["order_purchase_timestamp"] = pd.to_datetime(
        orders["order_purchase_timestamp"], errors="coerce"
    )

    sellers_path = data_dir / SELLERS_FILE
    sellers = _read_csv(sellers_path) if sellers_path.exists() else pd.DataFrame()

    return Catalog(
        products=products,
        categories=categories,
        items=items,
        orders=orders,
        sellers=sellers,
        source_dir=data_dir,
    )
