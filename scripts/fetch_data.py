#!/usr/bin/env python3
"""Download the Olist catalog CSVs and record their checksums.

Usage:
    python3 scripts/fetch_data.py --out data/raw

The files are public data published by Olist for the Brazilian e-commerce
dataset: https://github.com/olist/work-at-olist-data/tree/master/datasets
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

BASE_URL = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"
FILES = [
    "olist_products_dataset.csv",
    "product_category_name_translation.csv",
    "olist_order_items_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_sellers_dataset.csv",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/raw", help="directory to write the CSVs into")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    checksums = {}
    for name in FILES:
        target = out / name
        url = f"{BASE_URL}/{name}"
        print(f"fetching {name} ...", flush=True)
        urllib.request.urlretrieve(url, target)
        checksums[name] = {"sha256": sha256(target), "bytes": target.stat().st_size, "url": url}
        print(f"  {target.stat().st_size:,} bytes  {checksums[name]['sha256'][:16]}...", flush=True)

    (out / "checksums.json").write_text(json.dumps(checksums, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out / 'checksums.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
