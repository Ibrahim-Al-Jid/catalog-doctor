"""Render the report payload as one self-contained HTML page.

No JavaScript, no external assets: the file opens from disk and reads the same
numbers as the Markdown and JSON versions.
"""

from __future__ import annotations

import html

from .detectors import DIMENSIONS

CSS = """
:root {
  --ink: #101828; --muted: #667085; --line: #e4e7ec; --bg: #f8f9fb; --card: #ffffff;
  --critical: #b42318; --high: #c2410c; --medium: #0b7285; --low: #475467;
  --accent: #1d4ed8; --good: #067647;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
  font: 16px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
.wrap { max-width: 1040px; margin: 0 auto; padding: 40px 24px 80px; }
header.page { border-bottom: 1px solid var(--line); padding-bottom: 24px; margin-bottom: 32px; }
.eyebrow { text-transform: uppercase; letter-spacing: .12em; font-size: 12px; color: var(--muted); margin: 0 0 8px; }
h1 { font-size: 30px; line-height: 1.2; margin: 0 0 12px; }
h2 { font-size: 20px; margin: 40px 0 12px; }
h3 { font-size: 17px; margin: 0 0 6px; }
p.lede { color: var(--muted); margin: 0; max-width: 62ch; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 20px 22px; }
.score { display: flex; gap: 28px; align-items: center; flex-wrap: wrap; }
.dial { --value: 0; width: 132px; height: 132px; border-radius: 50%; flex: none;
  background: conic-gradient(var(--accent) calc(var(--value) * 1%), #e9edf5 0);
  display: grid; place-items: center; position: relative; }
.dial::before { content: ""; position: absolute; inset: 12px; background: var(--card); border-radius: 50%; }
.dial span { position: relative; font-size: 34px; font-weight: 650; letter-spacing: -.02em; }
.dial small { position: relative; display: block; text-align: center; color: var(--muted); font-size: 12px; }
.score-copy { flex: 1 1 320px; }
.score-copy .grade { font-size: 15px; color: var(--muted); margin: 0 0 6px; }
.score-copy p { margin: 0; }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-top: 20px; }
.kpi { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; }
.kpi b { display: block; font-size: 20px; letter-spacing: -.01em; }
.kpi span { color: var(--muted); font-size: 13px; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); font-weight: 600; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
.bar { height: 6px; background: #eef1f6; border-radius: 99px; overflow: hidden; min-width: 80px; }
.bar i { display: block; height: 100%; background: var(--accent); }
.finding { margin-bottom: 16px; }
.finding-top { display: flex; gap: 10px; align-items: baseline; flex-wrap: wrap; }
.badge { font-size: 11px; text-transform: uppercase; letter-spacing: .08em; padding: 2px 8px; border-radius: 99px;
  color: #fff; font-weight: 600; }
.badge.critical { background: var(--critical); } .badge.high { background: var(--high); }
.badge.medium { background: var(--medium); } .badge.low { background: var(--low); }
.stats { color: var(--muted); font-size: 13px; margin: 6px 0 10px; }
.finding p { margin: 0 0 12px; }
.fix { border-left: 3px solid var(--accent); padding: 2px 0 2px 12px; color: var(--ink); }
.clean { color: var(--muted); font-size: 14px; }
.clean li { margin-bottom: 4px; }
.stack .card { margin-bottom: 16px; }
.tablewrap { overflow-x: auto; }
ol.decisions { padding-left: 20px; margin: 0; }
ol.decisions li { margin-bottom: 12px; }
code { background: #eef1f6; padding: 1px 5px; border-radius: 5px; font-size: 13px; }
footer { margin-top: 48px; border-top: 1px solid var(--line); padding-top: 16px; color: var(--muted); font-size: 13px; }
"""


def _e(value) -> str:
    return html.escape("" if value is None else str(value))


def _short(value) -> str:
    """Long ids wrap badly in a table; the full id is in the JSON and evidence CSV."""
    text = "" if value is None else str(value)
    return f"{text[:12]}…" if len(text) == 32 and all(c in "0123456789abcdef" for c in text) else text


def _money(value: float) -> str:
    return f"R${value:,.2f}"


def _evidence_table(rows: list[dict]) -> str:
    if not rows:
        return ""
    columns = list(rows[0].keys())
    head = "".join(f"<th>{_e(column)}</th>" for column in columns)
    body = []
    shortened = False
    for row in rows:
        cells = []
        for column in columns:
            value = row.get(column)
            if isinstance(value, float):
                cells.append(f'<td class="num">{value:,.2f}</td>')
            elif isinstance(value, list):
                short = [_short(v) for v in value]
                shortened = shortened or short != [str(v) for v in value]
                cells.append(f"<td>{_e(', '.join(short))}</td>")
            elif isinstance(value, int) and not isinstance(value, bool):
                cells.append(f'<td class="num">{value:,}</td>')
            else:
                short = _short(value)
                shortened = shortened or short != ("" if value is None else str(value))
                cells.append(f"<td>{_e(short)}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    note = (
        '<p class="stats">Ids shortened here; full ids and every row are in <code>reports/evidence/</code> and the JSON.</p>'
        if shortened
        else ""
    )
    return (
        f'<div class="tablewrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
        + note
    )


def render_html(payload: dict) -> str:
    profile = payload["profile"]
    score = payload["score"]
    decisions = payload["decisions"]

    dimension_rows = []
    for dimension in score["dimensions"]:
        share = (dimension["deduction"] / dimension["weight"] * 100) if dimension["weight"] else 0
        driver = dimension["driver"]
        note = _e(driver["title"]) if driver else ""
        dimension_rows.append(
            "<tr>"
            f"<td>{_e(dimension['label'])}</td>"
            f'<td class="num">{dimension["weight"]}</td>'
            f'<td class="num">{dimension["deduction"]:.2f}</td>'
            f'<td><div class="bar"><i style="width:{share:.0f}%"></i></div></td>'
            f"<td>{note}</td>"
            "</tr>"
        )

    finding_cards = []
    for finding in payload["findings"]:
        finding_cards.append(
            '<article class="card finding">'
            '<div class="finding-top">'
            f'<span class="badge {_e(finding["severity"])}">{_e(finding["severity"])}</span>'
            f"<h3>{_e(finding['title'])}</h3>"
            "</div>"
            f'<p class="stats">{finding["affected"]:,} of {finding["population"]:,} rows '
            f'({finding["share"] * 100:.2f}%) · {_money(finding["revenue_at_risk_brl"])} at stake · '
            f'{_e(DIMENSIONS.get(finding["dimension"], finding["dimension"]))}</p>'
            f"<p>{_e(finding['description'])}</p>"
            f"{_evidence_table(finding['evidence'])}"
            f'<p class="fix"><strong>Fix:</strong> {_e(finding["remediation"])}</p>'
            "</article>"
        )

    category_rows = "".join(
        "<tr>"
        f"<td>{_e(row['category'])}</td>"
        f'<td class="num">{row["products"]:,}</td>'
        f'<td class="num">{row["flagged"]:,}</td>'
        f'<td class="num">{row["flagged_share"] * 100:.1f}%</td>'
        f'<td class="num">{_money(row["revenue_brl"])}</td>'
        f'<td class="num">{_money(row["flagged_revenue_brl"])}</td>'
        "</tr>"
        for row in payload.get("categories_at_risk", [])
    )

    clean_items = "".join(
        f"<li>{_e(check['title'])}: checked {check['population']:,} rows, found nothing</li>"
        for check in payload["clean_checks"]
    )

    fix_items = "".join(
        f"<li><strong>{_e(decision['finding'])}</strong> · {decision['affected']:,} rows · "
        f"{_money(decision['revenue_at_risk_brl'])} at stake<br>{_e(decision['action'])}</li>"
        for decision in decisions["fix_first"]["decisions"]
    )
    folded = decisions["fix_first"]["folded"]
    folded_note = (
        '<p class="stats">Same rows as the list above, so not asked for twice: '
        + _e(", ".join(item["finding"] for item in folded))
        + "</p>"
        if folded
        else ""
    )

    discontinue_blocks = []
    for key, headline in (
        ("never_shipped", "Discontinue: no unit ever shipped"),
        ("stale_single_sale", "Long tail: sold once, quiet for a year"),
    ):
        block = decisions["discontinue"][key]
        discontinue_blocks.append(
            f"<h3>{headline}</h3>"
            f'<p class="stats">{block["count"]:,} products · {_money(block["revenue_brl"])} · {_e(block["rule"])}</p>'
            + _evidence_table(block["examples"][:5])
        )

    merge_block = decisions["merge"]
    merge_html = (
        f'<p class="stats">{merge_block["groups"]:,} groups covering {merge_block["products"]:,} products · '
        f'{_money(merge_block["revenue_brl"])} between them · {_e(merge_block["rule"])}</p>'
        + _evidence_table(merge_block["examples"][:5])
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Catalog Doctor report: Olist</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header class="page">
  <p class="eyebrow">Catalog Doctor</p>
  <h1>Olist Brazilian e-commerce catalog</h1>
  <p class="lede">Generated {_e(payload["generated_at"])} from the public Olist dataset ·
  catalog as of {_e(profile["as_of"])} · {profile["products"]["rows"]:,} products ·
  {profile["items"]["rows"]:,} order lines · {_money(profile["items"]["units_revenue_brl"])} in item revenue</p>
</header>

<section class="card score">
  <div class="dial" style="--value:{score["score"]}"><div><span>{score["score"]:.1f}</span><small>grade {_e(score["grade"])}</small></div></div>
  <div class="score-copy">
    <p class="grade">{_e(score["label"])}</p>
    <p>{score["total_deduction"]} points lost across {len(score["dimensions"])} dimensions.
    {score["flagged_products"]:,} products carry at least one finding, holding
    {_money(score["revenue_at_risk_brl"])}, {score["revenue_exposure_share"] * 100:.2f}% of catalog revenue.</p>
  </div>
</section>

<div class="kpis">
  <div class="kpi"><b>{profile["products"]["rows"]:,}</b><span>products</span></div>
  <div class="kpi"><b>{profile["categories"]["used_in_products"]}</b><span>categories in use</span></div>
  <div class="kpi"><b>{profile["orders"]["rows"]:,}</b><span>orders</span></div>
  <div class="kpi"><b>{len(payload["findings"])}</b><span>findings</span></div>
  <div class="kpi"><b>{len(payload["clean_checks"])}</b><span>checks clean</span></div>
</div>

<h2>Where the points went</h2>
<div class="card">
<table>
<thead><tr><th>Dimension</th><th class="num">Weight</th><th class="num">Lost</th><th>Share of weight</th><th>Worst finding</th></tr></thead>
<tbody>{"".join(dimension_rows)}</tbody>
</table>
</div>

<h2>Findings</h2>
{"".join(finding_cards)}

<h2>Categories carrying the most flagged products</h2>
<div class="card">
<p class="stats">A total is a headline; a category is something someone can be handed on a Monday.</p>
<div class="tablewrap"><table>
<thead><tr><th>Category</th><th class="num">Products</th><th class="num">Flagged</th><th class="num">Flagged share</th><th class="num">Revenue</th><th class="num">Flagged revenue</th></tr></thead>
<tbody>{category_rows}</tbody>
</table></div>
</div>

<h2>Checks that came back clean</h2>
<div class="card clean"><ul>{clean_items}</ul></div>

<h2>Decisions</h2>
<div class="stack">
  <div class="card"><h3>1. Fix first</h3><ol class="decisions">{fix_items}</ol>{folded_note}</div>
  <div class="card"><h3>2. Discontinue</h3>{"".join(discontinue_blocks)}</div>
  <div class="card"><h3>3. Merge</h3>{merge_html}</div>
</div>

<h2>What the catalog contains</h2>
<div class="card">
<table>
<thead><tr><th>Product column</th><th class="num">Empty rows</th></tr></thead>
<tbody>{"".join(f'<tr><td><code>{_e(column)}</code></td><td class="num">{count:,}</td></tr>' for column, count in profile["products"]["nulls"].items())}</tbody>
</table>
</div>

<footer>
Source: public Olist Brazilian e-commerce dataset (github.com/olist/work-at-olist-data), files fetched by
<code>scripts/fetch_data.py</code>. Every number on this page is computed by the detectors in
<code>src/catalog_doctor/detectors.py</code>; the rows behind each finding are listed in <code>reports/evidence/</code>.
Scoring method: <code>docs/method.md</code>.
</footer>
</div>
</body>
</html>
"""
