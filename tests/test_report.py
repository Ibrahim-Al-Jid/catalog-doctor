"""The report is the product; it has to contain the score and the evidence."""

from __future__ import annotations

from catalog_doctor.html_report import render_html
from catalog_doctor.report import build_report, render_markdown, write_report


def test_payload_shape(catalog):
    payload = build_report(catalog)
    assert set(payload) == {
        "tool",
        "generated_at",
        "catalog",
        "profile",
        "score",
        "findings",
        "categories_at_risk",
        "clean_checks",
        "decisions",
    }
    assert payload["tool"]["name"] == "Catalog Doctor"
    assert len(payload["findings"]) == 6
    assert len(payload["clean_checks"]) == 7


def test_categories_at_risk_is_ranked_by_money_at_stake(catalog):
    payload = build_report(catalog)
    rows = payload["categories_at_risk"]
    assert rows, "the fixture has categories, so the table cannot be empty"
    money = [row["flagged_revenue_brl"] for row in rows]
    assert money == sorted(money, reverse=True)
    for row in rows:
        assert row["flagged"] <= row["products"]
        assert 0.0 <= row["flagged_share"] <= 1.0


def test_markdown_states_the_score_and_every_finding(catalog):
    payload = build_report(catalog)
    markdown = render_markdown(payload)
    assert f"## Score: {payload['score']['score']} / 100" in markdown
    for finding in payload["findings"]:
        assert finding["title"] in markdown
    assert "## How to reproduce" in markdown


def test_html_is_self_contained(catalog):
    payload = build_report(catalog)
    page = render_html(payload)
    assert page.startswith("<!doctype html>")
    assert "<script" not in page
    assert "http://" not in page.split("<footer>")[0]  # no external assets in the body
    assert f"{payload['score']['score']:.1f}" in page


def test_write_report_writes_all_outputs(catalog, tmp_path):
    payload = write_report(catalog, tmp_path)
    assert (tmp_path / "catalog_report.md").exists()
    assert (tmp_path / "catalog_report.json").exists()
    assert (tmp_path / "catalog_report.html").exists()
    evidence = sorted(path.name for path in (tmp_path / "evidence").glob("*.csv"))
    assert "missing_category.csv" in evidence
    missing_category = next(f for f in payload["findings"] if f["detector"] == "missing_category")
    rows = (tmp_path / "evidence" / "missing_category.csv").read_text().strip().splitlines()
    assert len(rows) == missing_category["affected"] + 1  # header plus one row per product
