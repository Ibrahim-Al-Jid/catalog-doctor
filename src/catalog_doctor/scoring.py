"""Turn findings into one score with a breakdown anyone can argue with.

The score starts at 100 and loses points per dimension. Each dimension has a
weight; inside a dimension only the worst finding counts, so ten checks that
describe the same broken rows cannot punish the catalog ten times. A finding's
deduction is its dimension weight times a severity multiplier times how far the
affected share has travelled towards that detector's tolerance (the share at
which that particular defect counts as fully broken). The formula and every
weight are visible in docs/method.md, and the report prints the per-dimension
arithmetic so a reader can recompute the score by hand.
"""

from __future__ import annotations

from .detectors import DIMENSIONS, SEVERITY_MULTIPLIER, Finding

DIMENSION_WEIGHTS = {
    "identity": 15,
    "taxonomy": 15,
    "shipping": 15,
    "content": 15,
    "duplication": 10,
    "demand": 10,
    "pricing": 10,
    "exposure": 10,
}

# Revenue exposure gets its own dimension: how much of the catalog's money sits
# behind rows a finding flagged, as a share of total revenue.
EXPOSURE_TOLERANCE = 0.05

GRADES = [
    (90, "A", "sound"),
    (80, "B", "sound with material gaps"),
    (70, "C", "usable but leaky"),
    (60, "D", "unreliable"),
    (0, "F", "not fit to sell from"),
]


def _grade(score: float) -> tuple[str, str]:
    for threshold, letter, label in GRADES:
        if score >= threshold:
            return letter, label
    return "F", "not fit to sell from"


def score_findings(findings: list[Finding], total_revenue: float, revenue_by_product=None) -> dict:
    """Return the catalog score plus the arithmetic behind it.

    `revenue_by_product` is a Series of revenue per product id. When it is
    given, revenue exposure counts each flagged product once, so two findings
    that describe the same rows cannot count that money twice.
    """
    dimensions: dict[str, dict] = {}

    for dimension, weight in DIMENSION_WEIGHTS.items():
        dimensions[dimension] = {
            "dimension": dimension,
            "label": DIMENSIONS.get(dimension, "Revenue exposure"),
            "weight": weight,
            "deduction": 0.0,
            "driver": None,
        }

    for finding in findings:
        if finding.dimension not in dimensions or not finding.affected:
            continue
        bucket = dimensions[finding.dimension]
        ratio = min(1.0, finding.share / finding.tolerance) if finding.tolerance else 0.0
        deduction = bucket["weight"] * SEVERITY_MULTIPLIER[finding.severity] * ratio
        if deduction > bucket["deduction"]:
            bucket["deduction"] = deduction
            bucket["driver"] = {
                "detector": finding.detector,
                "title": finding.title,
                "severity": finding.severity,
                "share": round(finding.share, 6),
                "tolerance": finding.tolerance,
                "ratio": round(ratio, 4),
            }

    flagged: set[str] = set()
    for finding in findings:
        if finding.affected:
            flagged.update(finding.product_ids)
    if revenue_by_product is not None:
        revenue_at_risk = float(revenue_by_product.reindex(sorted(flagged)).fillna(0).sum())
    else:
        revenue_at_risk = sum(f.revenue_at_risk for f in findings)
    exposure_share = (revenue_at_risk / total_revenue) if total_revenue else 0.0
    exposure_ratio = min(1.0, exposure_share / EXPOSURE_TOLERANCE)
    dimensions["exposure"]["deduction"] = DIMENSION_WEIGHTS["exposure"] * exposure_ratio
    dimensions["exposure"]["driver"] = {
        "detector": "revenue_exposure",
        "title": "Revenue sitting behind flagged rows",
        "severity": "high",
        "share": round(exposure_share, 6),
        "tolerance": EXPOSURE_TOLERANCE,
        "ratio": round(exposure_ratio, 4),
    }

    total_deduction = sum(bucket["deduction"] for bucket in dimensions.values())
    score = max(0.0, 100.0 - total_deduction)
    letter, label = _grade(score)

    return {
        "score": round(score, 1),
        "grade": letter,
        "label": label,
        "total_deduction": round(total_deduction, 2),
        "revenue_at_risk_brl": round(revenue_at_risk, 2),
        "flagged_products": len(flagged),
        "revenue_exposure_share": round(exposure_share, 6),
        "dimensions": [
            {
                "dimension": bucket["dimension"],
                "label": bucket["label"],
                "weight": bucket["weight"],
                "deduction": round(bucket["deduction"], 2),
                "driver": bucket["driver"],
            }
            for bucket in dimensions.values()
        ],
    }
