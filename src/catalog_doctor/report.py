"""Build the report payload and write it out as Markdown, JSON and evidence CSVs."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .decisions import build_decisions
from .detectors import DIMENSIONS, build_context, run_detectors
from .loader import Catalog
from .profile import profile
from .scoring import score_findings


def categories_at_risk(ctx, findings, limit: int = 10) -> list[dict]:
    """Which categories carry the most flagged products and the most money."""
    flagged: set[str] = set()
    for finding in findings:
        if finding.affected:
            flagged.update(finding.product_ids)

    products = ctx.catalog.products.copy()
    products["revenue"] = products["product_id"].map(ctx.revenue["revenue"]).fillna(0.0)
    products["flagged"] = products["product_id"].isin(flagged)

    known = products.dropna(subset=["category"])
    totals = known.groupby("category").agg(
        products=("product_id", "size"), revenue=("revenue", "sum")
    )
    bad = known[known["flagged"]].groupby("category").agg(
        flagged=("product_id", "size"), flagged_revenue=("revenue", "sum")
    )
    table = totals.join(bad, how="left").fillna(0.0)
    table["flagged_share"] = table["flagged"] / table["products"]
    table = table.sort_values(["flagged_revenue", "flagged"], ascending=False).head(limit)

    return [
        {
            "category": str(category),
            "products": int(row["products"]),
            "flagged": int(row["flagged"]),
            "flagged_share": round(float(row["flagged_share"]), 4),
            "revenue_brl": round(float(row["revenue"]), 2),
            "flagged_revenue_brl": round(float(row["flagged_revenue"]), 2),
        }
        for category, row in table.iterrows()
    ]


def _checksums(catalog: Catalog) -> dict:
    path = Path(catalog.source_dir) / "checksums.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def build_report(catalog: Catalog) -> dict:
    """Run every check once and return the full report payload."""
    ctx = build_context(catalog)
    catalog_profile = profile(catalog)
    findings = run_detectors(ctx)
    total_revenue = catalog_profile["items"]["units_revenue_brl"]
    score = score_findings(findings, total_revenue, ctx.revenue["revenue"])
    decisions = build_decisions(ctx, findings)

    return {
        "tool": {"name": "Catalog Doctor", "version": __version__},
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "catalog": {
            "source_dir": str(catalog.source_dir),
            "as_of": catalog_profile["as_of"],
            "files": _checksums(catalog),
        },
        "profile": catalog_profile,
        "score": score,
        "findings": [finding.to_dict() for finding in findings if finding.affected],
        "categories_at_risk": categories_at_risk(ctx, findings),
        "clean_checks": [finding.to_dict() for finding in findings if not finding.affected],
        "decisions": decisions,
    }


def write_json(payload: dict, path: Path) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_evidence(payload: dict, out_dir: Path) -> list[Path]:
    """One CSV per finding that names product ids, so every count can be re-checked."""
    evidence_dir = out_dir / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for finding in payload["findings"]:
        ids = finding.get("product_ids") or []
        if not ids:
            continue
        path = evidence_dir / f"{finding['detector']}.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["product_id", "finding"])
            for product_id in ids:
                writer.writerow([product_id, finding["title"]])
        written.append(path)
    return written


def _short(value) -> str:
    """Long ids wrap badly in a table; the full id is in the JSON and evidence CSV."""
    text = "" if value is None else str(value)
    return f"{text[:12]}…" if len(text) == 32 and all(c in "0123456789abcdef" for c in text) else text


def _md_table(rows: list[dict], columns: list[str]) -> list[str]:
    if not rows:
        return ["_no rows_"]
    lines = ["| " + " | ".join(columns) + " |", "|" + "|".join(["---"] * len(columns)) + "|"]
    for row in rows:
        cells = []
        for column in columns:
            value = row.get(column)
            if value is None:
                cells.append("")
            elif isinstance(value, float):
                cells.append(f"{value:,.2f}")
            elif isinstance(value, list):
                cells.append(", ".join(_short(v) for v in value))
            else:
                cells.append(_short(value).replace("|", "\\|"))
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def render_markdown(payload: dict) -> str:
    profile = payload["profile"]
    score = payload["score"]
    lines: list[str] = []

    lines.append("# Catalog Doctor report: Olist Brazilian e-commerce catalog")
    lines.append("")
    lines.append(
        f"Generated {payload['generated_at']} from the public Olist dataset, "
        f"catalog as of {profile['as_of']}."
    )
    lines.append("")
    lines.append(f"## Score: {score['score']} / 100 (grade {score['grade']}, {score['label']})")
    lines.append("")
    lines.append(
        f"{score['total_deduction']} points lost across {len(score['dimensions'])} dimensions. "
        f"R${score['revenue_at_risk_brl']:,.2f} of revenue sits behind flagged rows, "
        f"{score['revenue_exposure_share'] * 100:.2f}% of the R${profile['items']['units_revenue_brl']:,.2f} in the catalog."
    )
    lines.append("")
    lines.append("| Dimension | Weight | Points lost | Worst finding |")
    lines.append("|---|---|---|---|")
    for dimension in score["dimensions"]:
        driver = dimension["driver"]
        worst = (
            f"{driver['title']} ({driver['share'] * 100:.2f}% of a {driver['tolerance'] * 100:.0f}% tolerance)"
            if driver
            else ""
        )
        lines.append(
            f"| {dimension['label']} | {dimension['weight']} | {dimension['deduction']:.2f} | {worst} |"
        )
    lines.append("")

    lines.append("## What the catalog contains")
    lines.append("")
    lines.append(f"- {profile['products']['rows']:,} products, {profile['products']['distinct_ids']:,} distinct ids")
    lines.append(
        f"- {profile['categories']['used_in_products']} categories in use, "
        f"{profile['categories']['in_translation_table']} in the translation table"
    )
    lines.append(
        f"- {profile['items']['rows']:,} order lines, {profile['items']['sellers']:,} sellers, "
        f"R${profile['items']['units_revenue_brl']:,.2f} of item revenue"
    )
    lines.append(
        f"- {profile['orders']['rows']:,} orders between {profile['orders']['first_order']} "
        f"and {profile['orders']['last_order']}"
    )
    lines.append("")
    lines.append("Empty cells per product column:")
    lines.append("")
    lines.append("| Column | Empty rows |")
    lines.append("|---|---|")
    for column, count in profile["products"]["nulls"].items():
        lines.append(f"| {column} | {count:,} |")
    lines.append("")

    lines.append("## Findings")
    lines.append("")
    for finding in payload["findings"]:
        lines.append(f"### {finding['title']}")
        lines.append("")
        lines.append(
            f"**{finding['severity'].upper()}** · {finding['affected']:,} of {finding['population']:,} "
            f"({finding['share'] * 100:.2f}%) · R${finding['revenue_at_risk_brl']:,.2f} at stake · "
            f"dimension: {DIMENSIONS.get(finding['dimension'], finding['dimension'])}"
        )
        lines.append("")
        lines.append(finding["description"])
        lines.append("")
        if finding["evidence"]:
            lines.extend(_md_table(finding["evidence"], list(finding["evidence"][0].keys())))
            lines.append("")
        lines.append(f"**Fix:** {finding['remediation']}")
        lines.append("")

    lines.append("## Categories carrying the most flagged products")
    lines.append("")
    lines.append("A total is a headline; a category is something someone can be handed on a Monday.")
    lines.append("")
    lines.append("| Category | Products | Flagged | Flagged share | Revenue | Flagged revenue |")
    lines.append("|---|---|---|---|---|---|")
    for row in payload["categories_at_risk"]:
        lines.append(
            f"| {row['category']} | {row['products']:,} | {row['flagged']:,} | "
            f"{row['flagged_share'] * 100:.1f}% | R${row['revenue_brl']:,.2f} | R${row['flagged_revenue_brl']:,.2f} |"
        )
    lines.append("")

    lines.append("## Checks that came back clean")
    lines.append("")
    for check in payload["clean_checks"]:
        lines.append(f"- {check['title']} (checked {check['population']:,} rows, found nothing)")
    lines.append("")

    decisions = payload["decisions"]
    lines.append("## Decisions")
    lines.append("")
    lines.append("### 1. Fix first")
    lines.append("")
    for index, decision in enumerate(decisions["fix_first"]["decisions"], start=1):
        lines.append(
            f"{index}. **{decision['finding']}** ({decision['affected']:,} rows, "
            f"R${decision['revenue_at_risk_brl']:,.2f} at stake). {decision['action']}"
        )
    lines.append("")
    if decisions["fix_first"]["folded"]:
        lines.append("Folded into the list above because they describe the same rows:")
        lines.append("")
        for folded in decisions["fix_first"]["folded"]:
            lines.append(f"- {folded['finding']} ({folded['affected']:,} rows) → {folded['folded_into']}")
        lines.append("")

    lines.append("### 2. Discontinue")
    lines.append("")
    for key in ("never_shipped", "stale_single_sale"):
        block = decisions["discontinue"][key]
        lines.append(f"**{block['title']}: {block['count']:,} products** ({block['rule']}).")
        lines.append("")
        if block["examples"]:
            lines.extend(_md_table(block["examples"][:5], list(block["examples"][0].keys())))
            lines.append("")

    lines.append("### 3. Merge")
    lines.append("")
    block = decisions["merge"]
    lines.append(
        f"**{block['groups']:,} groups covering {block['products']:,} products** "
        f"({block['rule']}), R${block['revenue_brl']:,.2f} of revenue between them."
    )
    lines.append("")
    if block["examples"]:
        lines.extend(_md_table(block["examples"][:5], list(block["examples"][0].keys())))
        lines.append("")

    lines.append("## How to reproduce")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 scripts/fetch_data.py --out data/raw")
    lines.append("python3 -m catalog_doctor report --data data/raw --out reports")
    lines.append("```")
    lines.append("")
    lines.append(
        "Method and scoring formula: `docs/method.md`. Every finding lists its rows in `reports/evidence/`."
    )
    lines.append("")
    return "\n".join(lines)


def write_report(catalog: Catalog, out_dir: str | Path, html: bool = True) -> dict:
    """Run the checks and write markdown, json, evidence and optionally html."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    payload = build_report(catalog)
    write_json(payload, out_dir / "catalog_report.json")
    (out_dir / "catalog_report.md").write_text(render_markdown(payload), encoding="utf-8")
    write_evidence(payload, out_dir)

    if html:
        from .html_report import render_html

        (out_dir / "catalog_report.html").write_text(render_html(payload), encoding="utf-8")
    return payload
