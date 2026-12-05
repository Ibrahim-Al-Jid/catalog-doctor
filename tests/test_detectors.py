"""Each detector, against a real slice of the Olist catalog.

The expected numbers come from the fixture rows themselves: 15 products, of
which 4 have no category and no content, 2 have no shipping data, 4 weigh
zero, 2 pairs share every attribute, and 2 sit outside the plausible density
band.
"""

from __future__ import annotations

from catalog_doctor.detectors import PRODUCT_ID_PATTERN, DETECTORS, run_detectors


def test_every_detector_runs_and_returns_a_finding(findings):
    assert len(findings) == len(DETECTORS)
    for finding in findings.values():
        assert finding.population > 0
        assert finding.severity in {"critical", "high", "medium", "low"}


def test_missing_category(findings):
    finding = findings["missing_category"]
    assert finding.affected == 4
    assert finding.population == 15
    assert finding.revenue_at_risk > 0


def test_blank_content_block_is_the_same_rows_as_missing_category(findings):
    blank = findings["blank_content_block"]
    category = findings["missing_category"]
    assert blank.affected == 4
    assert set(blank.product_ids) == set(category.product_ids)


def test_missing_shipping_attributes(findings):
    finding = findings["missing_shipping_attributes"]
    assert finding.affected == 2
    assert finding.severity == "critical"


def test_zero_weight(findings):
    assert findings["zero_weight"].affected == 4


def test_implausible_density_counts_only_measured_products(findings):
    finding = findings["implausible_density"]
    assert finding.population == 9  # 15 rows minus 2 unmeasured and 4 at zero weight
    assert finding.affected == 2
    for row in finding.evidence:
        density = row["density_g_cm3"]
        assert density < 0.005 or density > 2.0


def test_duplicate_attribute_rows(findings):
    finding = findings["duplicate_attribute_rows"]
    assert finding.affected == 4
    assert len(finding.evidence) == 2
    assert all(row["products"] == 2 for row in finding.evidence)


def test_clean_checks_report_zero_not_none(findings):
    for detector in (
        "malformed_product_ids",
        "duplicate_product_ids",
        "orphan_order_items",
        "orders_without_items",
        "unsellable_products",
        "price_anomalies",
        "untranslated_categories",
    ):
        assert findings[detector].affected == 0
        assert findings[detector].evidence == []


def test_product_id_pattern():
    assert PRODUCT_ID_PATTERN.fullmatch("3aa071139cb16b67ca9e5dea641aaa2f")
    assert not PRODUCT_ID_PATTERN.fullmatch("3AA071139CB16B67CA9E5DEA641AAA2F")  # uppercase
    assert not PRODUCT_ID_PATTERN.fullmatch("3aa07113")  # truncated
    assert not PRODUCT_ID_PATTERN.fullmatch("")
    assert not PRODUCT_ID_PATTERN.fullmatch("g" * 32)  # not hex


def test_findings_are_sorted_worst_first(ctx):
    ordered = run_detectors(ctx)
    severities = [finding.severity for finding in ordered]
    rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    assert severities == sorted(severities, key=lambda s: rank[s])
