"""Command line interface: profile, scan, report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .detectors import build_context, run_detectors
from .loader import CatalogError, load_catalog
from .profile import profile
from .report import build_report, write_report


def _load(data: str):
    try:
        return load_catalog(data)
    except CatalogError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)


def cmd_profile(args) -> int:
    catalog = _load(args.data)
    result = profile(catalog)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    print(f"products           {result['products']['rows']:,} ({result['products']['distinct_ids']:,} distinct ids)")
    print(f"categories in use  {result['categories']['used_in_products']} ({result['categories']['in_translation_table']} translated)")
    print(f"order lines        {result['items']['rows']:,}")
    print(f"orders             {result['orders']['rows']:,} ({result['orders']['first_order']} to {result['orders']['last_order']})")
    print(f"item revenue       R${result['items']['units_revenue_brl']:,.2f}")
    print("empty cells per product column:")
    for column, count in result["products"]["nulls"].items():
        print(f"  {column:<26} {count:>7,}")
    return 0


def cmd_scan(args) -> int:
    catalog = _load(args.data)
    ctx = build_context(catalog)
    findings = run_detectors(ctx)
    flagged = [finding for finding in findings if finding.affected]
    if args.json:
        print(json.dumps([finding.to_dict() for finding in flagged], indent=2, ensure_ascii=False))
        return 0
    for finding in flagged:
        print(
            f"{finding.severity:<8} {finding.title:<62} {finding.affected:>6,} rows "
            f"({finding.share * 100:5.2f}%) R${finding.revenue_at_risk:,.2f}"
        )
    clean = [finding for finding in findings if not finding.affected]
    print(f"\n{len(flagged)} findings, {len(clean)} checks clean")
    return 0


def cmd_report(args) -> int:
    catalog = _load(args.data)
    payload = write_report(catalog, args.out, html=not args.no_html)
    score = payload["score"]
    print(f"score {score['score']} / 100 (grade {score['grade']}, {score['label']})")
    print(f"{len(payload['findings'])} findings, {len(payload['clean_checks'])} checks clean")
    for name in ("catalog_report.md", "catalog_report.json", "catalog_report.html"):
        path = Path(args.out) / name
        if path.exists():
            print(f"wrote {path}")
    print(f"evidence rows in {Path(args.out) / 'evidence'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="catalog-doctor",
        description="Audit an e-commerce product catalog: find what is broken, score it, and decide what to do.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    profile_parser = sub.add_parser("profile", help="describe the catalog: sizes, gaps, ranges, money")
    profile_parser.add_argument("--data", default="data/raw", help="directory holding the Olist CSVs")
    profile_parser.add_argument("--json", action="store_true", help="print the profile as JSON")
    profile_parser.set_defaults(func=cmd_profile)

    scan_parser = sub.add_parser("scan", help="run the detectors and list what they found")
    scan_parser.add_argument("--data", default="data/raw", help="directory holding the Olist CSVs")
    scan_parser.add_argument("--json", action="store_true", help="print the findings as JSON")
    scan_parser.set_defaults(func=cmd_scan)

    report_parser = sub.add_parser("report", help="write the full report: markdown, json, evidence, html")
    report_parser.add_argument("--data", default="data/raw", help="directory holding the Olist CSVs")
    report_parser.add_argument("--out", default="reports", help="directory to write the report into")
    report_parser.add_argument("--no-html", action="store_true", help="skip the HTML page")
    report_parser.set_defaults(func=cmd_report)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
