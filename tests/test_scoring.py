"""The score has to be bounded, explainable and hard to double-count."""

from __future__ import annotations

import pandas as pd

from catalog_doctor.detectors import Finding
from catalog_doctor.scoring import DIMENSION_WEIGHTS, score_findings


def make_finding(**overrides) -> Finding:
    base = dict(
        detector="demo",
        title="Demo finding",
        dimension="taxonomy",
        severity="high",
        affected=10,
        population=100,
        description="",
        remediation="",
        tolerance=0.1,
    )
    base.update(overrides)
    return Finding(**base)


def test_dimension_weights_add_up_to_one_hundred():
    assert sum(DIMENSION_WEIGHTS.values()) == 100


def test_a_clean_catalog_scores_one_hundred():
    clean = [make_finding(affected=0)]
    assert score_findings(clean, total_revenue=1000)["score"] == 100.0


def test_more_damage_scores_lower():
    small = score_findings([make_finding(affected=1)], total_revenue=1000)["score"]
    large = score_findings([make_finding(affected=10)], total_revenue=1000)["score"]
    assert large < small


def test_a_catalog_broken_everywhere_scores_near_zero():
    findings = [
        make_finding(
            detector=f"d{index}",
            dimension=dimension,
            severity="critical",
            affected=100,
            population=100,
            tolerance=0.001,
        )
        for index, dimension in enumerate(DIMENSION_WEIGHTS)
        if dimension != "exposure"
    ]
    # Every dimension except revenue exposure is fully lost, so 10 of 100 points remain.
    assert score_findings(findings, total_revenue=1000)["score"] == 10.0


def test_score_is_bounded():
    findings = [make_finding(severity="critical", affected=100, population=100, tolerance=0.0001)]
    result = score_findings(findings, total_revenue=1000)
    assert 0.0 <= result["score"] <= 100.0


def test_worst_finding_in_a_dimension_decides_its_deduction():
    a = make_finding(detector="a", affected=2, population=100)
    b = make_finding(detector="b", affected=8, population=100)
    together = score_findings([a, b], total_revenue=1000)
    alone = score_findings([b], total_revenue=1000)
    assert together["score"] == alone["score"]
    assert together["dimensions"][1]["driver"]["detector"] == "b"


def test_revenue_exposure_counts_each_product_once():
    revenue = pd.Series({"p1": 500.0, "p2": 500.0, "p3": 1000.0})
    first = make_finding(detector="first", product_ids=("p1", "p2"))
    second = make_finding(detector="second", dimension="content", product_ids=("p1", "p2"))
    result = score_findings([first, second], total_revenue=2000.0, revenue_by_product=revenue)
    assert result["flagged_products"] == 2
    assert result["revenue_at_risk_brl"] == 1000.0
    assert result["revenue_exposure_share"] == 0.5


def test_grade_follows_the_score():
    assert score_findings([], total_revenue=0)["grade"] == "A"

    # One severe defect in one dimension is a B, not a failing catalog.
    single = [make_finding(affected=100, population=100, tolerance=0.01)]
    assert score_findings(single, total_revenue=1000)["grade"] == "B"

    # Broken identifiers, categories, shipping, content and demand: failing.
    heavy = [
        make_finding(detector=f"d{index}", dimension=dimension, severity="critical",
                     affected=100, population=100, tolerance=0.01)
        for index, dimension in enumerate(["identity", "taxonomy", "shipping", "content", "demand"])
    ]
    assert score_findings(heavy, total_revenue=1000)["grade"] == "F"
