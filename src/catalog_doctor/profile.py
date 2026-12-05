"""A factual profile of the catalog: sizes, gaps, ranges, money.

The profile is what the report opens with and what the score is computed
against, so it only ever states what the files contain.
"""

from __future__ import annotations

import pandas as pd

from .loader import NUMERIC_PRODUCT_COLUMNS, Catalog


def profile(catalog: Catalog) -> dict:
    products = catalog.products
    items = catalog.items
    orders = catalog.orders
    categories = catalog.categories

    numeric: dict[str, dict] = {}
    for column in NUMERIC_PRODUCT_COLUMNS:
        series = products[column].dropna()
        if series.empty:
            continue
        numeric[column] = {
            "min": float(series.min()),
            "median": float(series.median()),
            "p99": round(float(series.quantile(0.99)), 2),
            "max": float(series.max()),
        }

    used_categories = set(products["category"].dropna().unique())
    translated = set(categories["category"].dropna().unique())

    status_counts = orders["order_status"].value_counts()
    purchase = pd.to_datetime(orders["order_purchase_timestamp"])

    return {
        "as_of": catalog.as_of.date().isoformat(),
        "products": {
            "rows": int(len(products)),
            "distinct_ids": int(products["product_id"].nunique()),
            "columns": list(products.columns),
            "nulls": {column: int(products[column].isna().sum()) for column in products.columns},
            "numeric": numeric,
        },
        "categories": {
            "used_in_products": len(used_categories),
            "in_translation_table": len(translated),
            "missing_translation": sorted(used_categories - translated),
            "unused_translations": sorted(translated - used_categories),
        },
        "items": {
            "rows": int(len(items)),
            "products_with_items": int(items["product_id"].nunique()),
            "sellers": int(items["seller_id"].nunique()),
            "units_revenue_brl": round(float(items["price"].sum()), 2),
            "freight_brl": round(float(items["freight_value"].sum()), 2),
            "median_item_price_brl": round(float(items["price"].median()), 2),
        },
        "orders": {
            "rows": int(len(orders)),
            "status": {str(k): int(v) for k, v in status_counts.items()},
            "first_order": purchase.min().date().isoformat(),
            "last_order": purchase.max().date().isoformat(),
        },
        "sellers": {"rows": int(len(catalog.sellers))},
    }
