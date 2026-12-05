"""Turn findings into the three decisions a catalog owner actually makes:
what to fix first, what to discontinue, and what to merge.
"""

from __future__ import annotations

import pandas as pd

from .detectors import DEAD_ORDER_STATUSES, Context, Finding, attribute_duplicate_groups

FIX_FIRST_LIMIT = 6
DISCONTINUE_EXAMPLES = 10
MERGE_EXAMPLES = 8
STALE_DAYS = 365


def fix_first(findings: list[Finding]) -> list[dict]:
    """Defects ranked by the money behind them.

    Duplication findings are left out: they are handled by the merge decision,
    which names the groups. A finding whose rows are a subset of a higher-ranked
    finding is folded into it, so the same 610 rows are not asked to be fixed
    twice.
    """
    candidates = [
        finding
        for finding in findings
        if finding.affected and finding.dimension != "duplication" and finding.remediation
    ]
    # When two findings carry the same money, the more specific business
    # problem leads: a missing category is the cause, a blank content block is
    # how it happened.
    dimension_rank = {"taxonomy": 0, "shipping": 1, "demand": 2, "pricing": 3, "content": 4, "identity": 5}
    with_money = sorted(
        (f for f in candidates if f.revenue_at_risk > 0),
        key=lambda f: (-f.revenue_at_risk, dimension_rank.get(f.dimension, 9)),
    )
    without_money = sorted(
        (f for f in candidates if f.revenue_at_risk <= 0),
        key=lambda f: -f.affected,
    )

    decisions: list[dict] = []
    covered: list[tuple[str, set[str]]] = []
    folded: list[dict] = []

    for finding in with_money + without_money:
        ids = set(finding.product_ids)
        parent = next((name for name, parent_ids in covered if ids and ids <= parent_ids), None)
        if parent is not None:
            folded.append(
                {
                    "finding": finding.title,
                    "folded_into": parent,
                    "affected": finding.affected,
                    "reason": "same rows as the finding above",
                }
            )
            continue
        covered.append((finding.title, ids))
        decisions.append(
            {
                "finding": finding.title,
                "detector": finding.detector,
                "severity": finding.severity,
                "affected": finding.affected,
                "revenue_at_risk_brl": round(finding.revenue_at_risk, 2),
                "action": finding.remediation,
                "evidence": finding.evidence[:2],
            }
        )
        if len(decisions) >= FIX_FIRST_LIMIT:
            break

    return {"decisions": decisions, "folded": folded}


def discontinue(ctx: Context) -> dict:
    """Products that never shipped, and products that sold once and went quiet."""
    per_product = ctx.items.groupby("product_id").agg(
        lines=("order_item_id", "size"),
        units=("order_item_id", "size"),
        revenue=("price", "sum"),
        last_sale=("order_purchase_timestamp", "max"),
        dead_lines=("order_status", lambda values: int(values.isin(DEAD_ORDER_STATUSES).sum())),
        statuses=("order_status", lambda values: sorted(set(values.dropna()))),
    )
    as_of = ctx.catalog.as_of
    per_product["days_since_last_sale"] = (as_of - per_product["last_sale"]).dt.days

    never_shipped = per_product[(per_product["dead_lines"] == per_product["lines"]) & (per_product["lines"] > 0)]
    stale = per_product[
        (per_product["units"] <= 1)
        & (per_product["days_since_last_sale"] >= STALE_DAYS)
        & (per_product["dead_lines"] < per_product["lines"])
    ]

    def examples(frame: pd.DataFrame, sort_by: str) -> list[dict]:
        ranked = frame.sort_values(sort_by, ascending=False).head(DISCONTINUE_EXAMPLES)
        return [
            {
                "product_id": str(index),
                "units": int(row["units"]),
                "revenue_brl": round(float(row["revenue"]), 2),
                "last_sale": None if pd.isna(row["last_sale"]) else row["last_sale"].date().isoformat(),
                "days_since_last_sale": None if pd.isna(row["days_since_last_sale"]) else int(row["days_since_last_sale"]),
                "order_statuses": list(row["statuses"]),
            }
            for index, row in ranked.iterrows()
        ]

    return {
        "never_shipped": {
            "title": "Products no unit of which ever shipped",
            "count": int(len(never_shipped)),
            "revenue_brl": round(float(never_shipped["revenue"].sum()), 2),
            "rule": "every order line for the product ended canceled or unavailable",
            "examples": examples(never_shipped, "revenue"),
        },
        "stale_single_sale": {
            "title": "Products that sold once and have been quiet since",
            "count": int(len(stale)),
            "revenue_brl": round(float(stale["revenue"].sum()), 2),
            "rule": f"one unit sold, last sale at least {STALE_DAYS} days before {as_of.date().isoformat()}",
            "examples": examples(stale, "revenue"),
        },
    }


def merge(ctx: Context) -> dict:
    """Groups of ids that describe the same product."""
    groups = attribute_duplicate_groups(ctx)
    ranked = groups.sort_values("revenue_brl", ascending=False).head(MERGE_EXAMPLES)
    examples = []
    for _, row in ranked.iterrows():
        ids = list(row["ids"])
        revenue = ctx.revenue.reindex(pd.Index(ids))["revenue"].fillna(0)
        keep = str(revenue.idxmax()) if len(revenue) else ids[0]
        examples.append(
            {
                "products": int(row["products"]),
                "category": None if pd.isna(row["category"]) else str(row["category"]),
                "weight_g": None if pd.isna(row["weight_g"]) else float(row["weight_g"]),
                "revenue_brl": round(float(row["revenue_brl"]), 2),
                "keep": keep,
                "merge_ids": [str(i) for i in ids if str(i) != keep][:5],
            }
        )
    return {
        "title": "Ids that describe the same product",
        "groups": int(len(groups)),
        "products": int(groups["products"].sum()) if len(groups) else 0,
        "revenue_brl": round(float(groups["revenue_brl"].sum()), 2) if len(groups) else 0.0,
        "rule": "identical category, content lengths, photo count, weight and dimensions",
        "examples": examples,
    }


def build_decisions(ctx: Context, findings: list[Finding]) -> dict:
    return {
        "fix_first": fix_first(findings),
        "discontinue": discontinue(ctx),
        "merge": merge(ctx),
    }
