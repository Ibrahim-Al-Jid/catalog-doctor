"""Defect detectors.

Each detector reads the loaded catalog and returns a Finding. Nothing here
carries a hard-coded count: every number is computed from the data in front
of it. A detector that finds nothing returns a Finding with affected=0 so the
report can show that the check ran and came back clean.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

from .loader import Catalog

PRODUCT_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")

DIMENSIONS = {
    "identity": "Identifiers and references",
    "taxonomy": "Categories",
    "shipping": "Shipping attributes",
    "content": "Content completeness",
    "duplication": "Duplicated entries",
    "demand": "Orders and sellability",
    "pricing": "Pricing",
}

SEVERITY_MULTIPLIER = {"critical": 1.0, "high": 0.7, "medium": 0.4, "low": 0.2}

# A plausible shipped product sits between these densities (g per cm3).
MIN_DENSITY = 0.005
MAX_DENSITY = 2.0
# The same product sold at prices more than this far apart is worth a look.
PRICE_SPREAD_LIMIT = 3.0
EVIDENCE_ROWS = 5

DEAD_ORDER_STATUSES = {"canceled", "unavailable"}

ATTRIBUTE_SIGNATURE = [
    "category",
    "name_length",
    "description_length",
    "photos_qty",
    "weight_g",
    "length_cm",
    "height_cm",
    "width_cm",
]


@dataclass
class Finding:
    detector: str
    title: str
    dimension: str
    severity: str
    affected: int
    population: int
    description: str
    remediation: str
    tolerance: float
    revenue_at_risk: float = 0.0
    evidence: list[dict] = field(default_factory=list)
    product_ids: tuple[str, ...] = ()

    @property
    def share(self) -> float:
        return self.affected / self.population if self.population else 0.0

    def to_dict(self) -> dict:
        return {
            "detector": self.detector,
            "title": self.title,
            "dimension": self.dimension,
            "severity": self.severity,
            "affected": self.affected,
            "population": self.population,
            "share": round(self.share, 6),
            "revenue_at_risk_brl": round(self.revenue_at_risk, 2),
            "description": self.description,
            "remediation": self.remediation,
            "tolerance": self.tolerance,
            "evidence": self.evidence,
            "product_ids": list(self.product_ids),
        }


@dataclass
class Context:
    catalog: Catalog
    items: pd.DataFrame  # order items joined to their order's status and date
    revenue: pd.DataFrame  # indexed by product_id: units, revenue, orders, last_sale


def build_context(catalog: Catalog) -> Context:
    items = catalog.items.merge(
        catalog.orders[["order_id", "order_status", "order_purchase_timestamp"]],
        on="order_id",
        how="left",
    )
    revenue = items.groupby("product_id").agg(
        units=("order_item_id", "size"),
        revenue=("price", "sum"),
        orders=("order_id", "nunique"),
        last_sale=("order_purchase_timestamp", "max"),
    )
    return Context(catalog=catalog, items=items, revenue=revenue)


def _revenue_of(ctx: Context, product_ids) -> float:
    if len(product_ids) == 0:
        return 0.0
    return float(ctx.revenue.reindex(pd.Index(product_ids))["revenue"].fillna(0).sum())


def _clean(value):
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _evidence(frame: pd.DataFrame, columns: list[str], limit: int = EVIDENCE_ROWS) -> list[dict]:
    rows = []
    for _, row in frame.head(limit).iterrows():
        rows.append({column: _clean(row[column]) for column in columns})
    return rows


def _empty(detector: str, title: str, dimension: str, severity: str, population: int,
           description: str, remediation: str, tolerance: float) -> Finding:
    return Finding(
        detector=detector,
        title=title,
        dimension=dimension,
        severity=severity,
        affected=0,
        population=population,
        description=description,
        remediation=remediation,
        tolerance=tolerance,
    )


def detect_malformed_product_ids(ctx: Context) -> Finding:
    products = ctx.catalog.products
    ids = products["product_id"].astype(str)
    valid = ids.map(lambda value: bool(PRODUCT_ID_PATTERN.fullmatch(value)))
    bad = products[~valid]
    finding = _empty(
        "malformed_product_ids",
        "Product ids that are not 32-character lowercase hex",
        "identity",
        "critical",
        len(products),
        "Every product id in the Olist export should be a 32-character lowercase hex string. "
        "An id in another shape breaks joins, lookups and de-duplication downstream.",
        "Replace the malformed ids with the source system's real ids, or retire the rows.",
        0.001,
    )
    if len(bad):
        finding.affected = len(bad)
        finding.product_ids = tuple(bad["product_id"].astype(str))
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        finding.evidence = _evidence(bad, ["product_id", "category"])
    return finding


def detect_duplicate_product_ids(ctx: Context) -> Finding:
    products = ctx.catalog.products
    duplicated = products[products["product_id"].duplicated(keep=False)]
    finding = _empty(
        "duplicate_product_ids",
        "The same product id listed more than once",
        "identity",
        "critical",
        len(products),
        "A product id must identify exactly one row. Repeated ids mean two rows compete to "
        "describe one product, and every count or join over the catalog is ambiguous.",
        "Keep one row per id, merging the surviving attributes, and delete the rest.",
        0.001,
    )
    if len(duplicated):
        finding.affected = int(duplicated["product_id"].nunique())
        finding.product_ids = tuple(duplicated["product_id"].astype(str).unique())
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        finding.evidence = _evidence(duplicated, ["product_id", "category", "weight_g"])
    return finding


def detect_orphan_order_items(ctx: Context) -> Finding:
    products = ctx.catalog.products
    items = ctx.catalog.items
    orphans = items[~items["product_id"].isin(products["product_id"])]
    finding = _empty(
        "orphan_order_items",
        "Order lines that point at a product the catalog does not have",
        "identity",
        "high",
        len(items),
        "Every order line should resolve to a catalog product. A dangling product_id means the "
        "sale cannot be attributed to an item, its category or its shipping data.",
        "Load the missing products, or correct the product_id on the affected order lines.",
        0.005,
    )
    if len(orphans):
        finding.affected = int(len(orphans))
        finding.revenue_at_risk = float(orphans["price"].fillna(0).sum())
        finding.evidence = _evidence(orphans, ["order_id", "product_id", "price", "order_status"])
    return finding


def detect_missing_category(ctx: Context) -> Finding:
    products = ctx.catalog.products
    missing = products[products["category"].isna() | (products["category"].astype(str).str.strip() == "")]
    finding = _empty(
        "missing_category",
        "Products with no category",
        "taxonomy",
        "high",
        len(products),
        "A product with no category cannot be placed in navigation, cannot be browsed, and cannot "
        "be reported on by category. The revenue on these rows is invisible to every category view.",
        "Assign a category to each row, either from the supplier feed or by mapping its sibling rows.",
        0.05,
    )
    if len(missing):
        finding.affected = len(missing)
        finding.product_ids = tuple(missing["product_id"].astype(str))
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        finding.evidence = _evidence(missing, ["product_id", "weight_g", "photos_qty", "description_length"])
    return finding


def detect_untranslated_categories(ctx: Context) -> Finding:
    products = ctx.catalog.products
    known = set(ctx.catalog.categories["category"].dropna())
    used = products["category"].dropna()
    unknown = sorted(set(used) - known)
    affected = products[products["category"].isin(unknown)]
    finding = _empty(
        "untranslated_categories",
        "Categories used by products but missing from the translation table",
        "taxonomy",
        "medium",
        len(products),
        "The catalog ships Portuguese category names plus an English translation table. A category "
        "used by products but absent from that table has no English label, so any English-facing "
        "surface shows a raw slug or nothing.",
        "Add the missing categories to the translation table, or map them onto existing ones.",
        0.02,
    )
    if len(affected):
        finding.affected = len(affected)
        finding.product_ids = tuple(affected["product_id"].astype(str))
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        counts = affected["category"].value_counts()
        finding.evidence = [
            {"category": str(category), "products": int(count), "revenue_brl": round(_revenue_of(ctx, affected.loc[affected["category"] == category, "product_id"]), 2)}
            for category, count in counts.items()
        ]
    return finding


def detect_blank_content_block(ctx: Context) -> Finding:
    products = ctx.catalog.products
    blank = products[
        products["category"].isna()
        & products["name_length"].isna()
        & products["description_length"].isna()
        & products["photos_qty"].isna()
    ]
    finding = _empty(
        "blank_content_block",
        "Rows where every content field is empty at once",
        "content",
        "high",
        len(products),
        "A row that has an id and shipping measurements but no category, no name length, no "
        "description length and no photo count is the signature of a partial import: the feed "
        "landed without its content columns.",
        "Re-import these rows with their content columns, or set them aside until the source feed is fixed.",
        0.05,
    )
    if len(blank):
        finding.affected = len(blank)
        finding.product_ids = tuple(blank["product_id"].astype(str))
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        finding.evidence = _evidence(blank, ["product_id", "weight_g", "length_cm", "photos_qty"])
    return finding


def detect_missing_shipping_attributes(ctx: Context) -> Finding:
    products = ctx.catalog.products
    columns = ["weight_g", "length_cm", "height_cm", "width_cm"]
    missing = products[products[columns].isna().any(axis=1)]
    finding = _empty(
        "missing_shipping_attributes",
        "Products with no weight or no dimensions",
        "shipping",
        "critical",
        len(products),
        "Without weight and dimensions the product cannot be quoted for freight, cannot be packed "
        "and cannot be sold for delivery without a manual quote.",
        "Weigh and measure the product, or take the values from the supplier's datasheet.",
        0.01,
    )
    if len(missing):
        finding.affected = len(missing)
        finding.product_ids = tuple(missing["product_id"].astype(str))
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        finding.evidence = _evidence(missing, ["product_id", "category", "weight_g", "length_cm", "height_cm", "width_cm"])
    return finding


def detect_zero_weight(ctx: Context) -> Finding:
    products = ctx.catalog.products
    zero = products[products["weight_g"] == 0]
    finding = _empty(
        "zero_weight",
        "Products recorded as weighing nothing",
        "shipping",
        "high",
        len(products),
        "A weight of zero is not a measurement. Freight calculators treat it as weightless and "
        "quote a price that the carrier will not honour.",
        "Replace the zero with the real weight.",
        0.01,
    )
    if len(zero):
        finding.affected = len(zero)
        finding.product_ids = tuple(zero["product_id"].astype(str))
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        finding.evidence = _evidence(zero, ["product_id", "category", "weight_g", "length_cm", "height_cm", "width_cm"])
    return finding


def detect_implausible_density(ctx: Context) -> Finding:
    products = ctx.catalog.products
    measured = products[
        (products["weight_g"] > 0)
        & (products["length_cm"] > 0)
        & (products["height_cm"] > 0)
        & (products["width_cm"] > 0)
    ].copy()
    measured["volume_cm3"] = measured["length_cm"] * measured["height_cm"] * measured["width_cm"]
    measured["density_g_cm3"] = measured["weight_g"] / measured["volume_cm3"]
    implausible = measured[
        (measured["density_g_cm3"] < MIN_DENSITY) | (measured["density_g_cm3"] > MAX_DENSITY)
    ].sort_values("density_g_cm3")
    finding = _empty(
        "implausible_density",
        "Weight and dimensions that contradict each other",
        "shipping",
        "medium",
        len(measured),
        "Weight divided by volume gives a density. Real goods land between "
        f"{MIN_DENSITY} and {MAX_DENSITY} g/cm3; outside that band at least one of the two numbers "
        "is wrong, so the shipping quote will be wrong as well.",
        "Re-measure the flagged products; usually one dimension is off by a factor of ten.",
        0.05,
    )
    if len(implausible):
        finding.affected = len(implausible)
        finding.product_ids = tuple(implausible["product_id"].astype(str))
        finding.revenue_at_risk = _revenue_of(ctx, finding.product_ids)
        finding.evidence = _evidence(
            implausible, ["product_id", "category", "weight_g", "volume_cm3", "density_g_cm3"]
        )
    return finding


def attribute_duplicate_groups(ctx: Context) -> pd.DataFrame:
    """Groups of product ids that share every attribute we can compare."""
    products = ctx.catalog.products
    grouped = (
        products.groupby(ATTRIBUTE_SIGNATURE, dropna=False)
        .agg(products=("product_id", "size"), ids=("product_id", list))
        .reset_index()
    )
    duplicates = grouped[grouped["products"] > 1].copy()
    if len(duplicates):
        duplicates["revenue_brl"] = duplicates["ids"].map(lambda ids: _revenue_of(ctx, ids))
        duplicates = duplicates.sort_values("revenue_brl", ascending=False)
    else:
        duplicates["revenue_brl"] = []
    return duplicates


def detect_duplicate_attribute_rows(ctx: Context) -> Finding:
    products = ctx.catalog.products
    duplicates = attribute_duplicate_groups(ctx)
    finding = _empty(
        "duplicate_attribute_rows",
        "Distinct ids that describe the same product",
        "duplication",
        "medium",
        len(products),
        "Two ids with identical category, content lengths, photo count, weight and dimensions are "
        "most likely one product entered twice. Each copy splits the sales history and the stock.",
        "Review each group and merge the ids onto the row with the sales history.",
        0.10,
    )
    if len(duplicates):
        finding.affected = int(duplicates["products"].sum())
        all_ids: list[str] = []
        for ids in duplicates["ids"]:
            all_ids.extend(ids)
        finding.product_ids = tuple(all_ids)
        finding.revenue_at_risk = float(duplicates["revenue_brl"].sum())
        finding.evidence = [
            {
                "products": int(row["products"]),
                "category": _clean(row["category"]),
                "weight_g": _clean(row["weight_g"]),
                "revenue_brl": round(float(row["revenue_brl"]), 2),
                "product_ids": list(row["ids"])[:4],
                "more_ids": max(0, int(row["products"]) - 4),
            }
            for _, row in duplicates.head(3).iterrows()
        ]
    return finding


def detect_orders_without_items(ctx: Context) -> Finding:
    orders = ctx.catalog.orders
    items = ctx.catalog.items
    empty = orders[~orders["order_id"].isin(items["order_id"])]
    finding = _empty(
        "orders_without_items",
        "Orders that contain no line items",
        "demand",
        "high",
        len(orders),
        "An order with no line items has a customer, a status and a date but nothing to ship. "
        "Whatever revenue reporting runs on order lines loses these orders silently.",
        "Confirm whether the lines were dropped in export or the orders are genuinely empty, then "
        "reconcile with the order system.",
        0.05,
    )
    if len(empty):
        finding.affected = len(empty)
        status = empty["order_status"].value_counts()
        finding.evidence = [
            {"order_status": str(k), "orders": int(v)} for k, v in status.head(EVIDENCE_ROWS).items()
        ]
    return finding


def detect_unsellable_products(ctx: Context) -> Finding:
    per_product = ctx.items.groupby("product_id").agg(
        lines=("order_item_id", "size"),
        dead_lines=("order_status", lambda values: int(values.isin(DEAD_ORDER_STATUSES).sum())),
    )
    never = per_product[(per_product["dead_lines"] == per_product["lines"]) & (per_product["lines"] > 0)]
    finding = _empty(
        "unsellable_products",
        "Products whose every order line was canceled or unavailable",
        "demand",
        "high",
        len(per_product),
        "These products appear in orders, but no unit ever reached a customer: every line they "
        "appear on ended as canceled or unavailable. They occupy catalog space and shipping data "
        "without ever selling.",
        "Confirm the products are still stocked; discontinue the ones that keep failing to ship.",
        0.05,
    )
    if len(never):
        ids = list(never.index.astype(str))
        finding.affected = len(never)
        finding.product_ids = tuple(ids)
        finding.revenue_at_risk = _revenue_of(ctx, ids)
        sample = ctx.items[ctx.items["product_id"].isin(ids[:EVIDENCE_ROWS])]
        finding.evidence = _evidence(sample, ["product_id", "order_id", "order_status", "price"])
    return finding


def detect_price_anomalies(ctx: Context) -> Finding:
    items = ctx.items
    non_positive = items[items["price"].fillna(0) <= 0]
    priced = items[items["price"] > 0]
    spread = priced.groupby("product_id")["price"].agg(["min", "max", "size"])
    spread["ratio"] = spread["max"] / spread["min"]
    wide = spread[(spread["ratio"] > PRICE_SPREAD_LIMIT) & (spread["size"] > 1)]
    affected_ids = sorted(set(non_positive["product_id"].astype(str)) | set(wide.index.astype(str)))
    finding = _empty(
        "price_anomalies",
        "Prices that cannot be trusted",
        "pricing",
        "medium",
        int(items["product_id"].nunique()),
        "A line priced at zero or below cannot be invoiced. The same product sold at prices more "
        "than "
        f"{PRICE_SPREAD_LIMIT:g}x apart usually means two different products share one id, or one "
        "price was typed wrong.",
        "Check the flagged products against the price list and split ids that cover two products.",
        0.05,
    )
    if affected_ids:
        finding.affected = len(affected_ids)
        finding.product_ids = tuple(affected_ids)
        finding.revenue_at_risk = _revenue_of(ctx, affected_ids)
        sample = wide.sort_values("ratio", ascending=False).head(EVIDENCE_ROWS)
        finding.evidence = [
            {
                "product_id": str(index),
                "min_price_brl": round(float(row["min"]), 2),
                "max_price_brl": round(float(row["max"]), 2),
                "price_ratio": round(float(row["ratio"]), 2),
                "lines": int(row["size"]),
            }
            for index, row in sample.iterrows()
        ]
        if len(non_positive):
            finding.evidence.append({"non_positive_lines": int(len(non_positive))})
    return finding


DETECTORS = [
    detect_malformed_product_ids,
    detect_duplicate_product_ids,
    detect_orphan_order_items,
    detect_missing_category,
    detect_untranslated_categories,
    detect_blank_content_block,
    detect_missing_shipping_attributes,
    detect_zero_weight,
    detect_implausible_density,
    detect_duplicate_attribute_rows,
    detect_orders_without_items,
    detect_unsellable_products,
    detect_price_anomalies,
]


def run_detectors(ctx: Context) -> list[Finding]:
    """Run every detector against a prepared context, worst finding first."""
    findings = [detector(ctx) for detector in DETECTORS]
    return sorted(
        findings,
        key=lambda f: (-SEVERITY_MULTIPLIER[f.severity], -f.affected, f.detector),
    )
