# Catalog Doctor

Catalog Doctor reads an online store's product catalog and tells you what is
wrong with it, what it is costing you, and what to do next.

It was built and run against the public Olist Brazilian e-commerce dataset:
32,951 products, 112,650 order lines, 99,441 orders, R$13,591,643.70 of item
revenue. Every number below comes from that data.

![Catalog Doctor report](docs/report-screenshot.png)

The report from the real catalog is committed, so you can look at the output
before installing anything: open `reports/catalog_report.html`.

## What it produces

Three things, from the same run:

- **A score**, 0 to 100, with the arithmetic shown: which dimension lost how
  many points and which finding caused it.
- **A ranked list of findings.** Each finding says how many rows are affected,
  out of what, how much revenue sits behind them, a sample of the actual rows,
  and how to fix it.
- **Three decisions:** what to fix first, what to discontinue, what to merge.

Plus the evidence: one CSV per finding listing every affected product id, so
any count can be checked.

## What was actually wrong with the Olist catalog

The catalog scores **80.2 / 100 (grade B)**. Ten findings, three checks clean.
2,083 products carry at least one finding, holding R$592,018 of revenue, 4.36%
of the catalog.

- **610 products have no category.** They are also missing name length,
  description length and photo count, all on the same rows, while their weight
  and dimensions are present on 609 of them. That is a partial import, not 610
  separate mistakes. R$179,535 of revenue sits on rows no category page can show.
- **217 products have weight and dimensions that contradict each other.** Their
  weight divided by their volume falls outside 0.005 to 2 g/cm3, which is
  lighter than air or denser than cast iron. One of the two numbers is wrong, so
  every freight quote for them is wrong. R$92,061.
- **222 products never shipped a single unit.** Every order line they appear on
  ended canceled or unavailable. R$57,008.
- **775 orders contain no line items at all.** A customer, a status, a date and
  nothing to ship.
- **1,158 products sit in 463 groups with identical category, content lengths,
  photos, weight and dimensions.** Most likely the same product entered twice,
  splitting its sales history. R$266,460 between them.
- **17 products sold at prices more than 3x apart**, one of them from R$19 to
  R$190, which usually means two different products share one id.
- **13 products in 2 categories that have no English translation**
  (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`), so an
  English-facing store shows a raw slug.
- **2 products have no weight or dimensions, and 4 weigh zero**, which no
  freight calculator can price.
- **5,459 products sold exactly one unit** with the last sale a year or more
  before the catalog's last order date: the long tail to review in bulk.

What came back clean: no malformed product ids, no duplicate ids, and no order
line pointing at a product the catalog does not have. Those checks appear in the
report with zero rows, because a report that only lists problems cannot show you
what was checked and passed.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

python3 scripts/fetch_data.py --out data/raw   # downloads the Olist CSVs, records checksums
catalog-doctor report --data data/raw --out reports
python3 -m pytest
```

Then open `reports/catalog_report.html`. `make data`, `make scan`, `make test`
do the same three steps.

Other commands:

```bash
catalog-doctor profile --data data/raw    # sizes, empty cells, ranges, money
catalog-doctor scan --data data/raw       # the findings, one line each
```

## What a run writes

| File | What is in it |
|---|---|
| `reports/catalog_report.html` | the whole report as one page, no external assets |
| `reports/catalog_report.md` | the same report as Markdown |
| `reports/catalog_report.json` | the same report as data, for anything downstream |
| `reports/evidence/*.csv` | every product id behind every finding |

## How it decides

Thirteen checks, each with a severity and a tolerance (the share of rows at
which that defect counts as fully broken). Inside a dimension only the worst
finding counts, so two checks that describe the same 610 rows cannot take points
twice. Revenue exposure counts each flagged product once, for the same reason.

The full rules, the weights, the score formula and the limits of the method are
in [docs/method.md](docs/method.md). The score is arithmetic, not opinion: the
report prints the numbers so you can recompute it.

## Repository layout

```
src/catalog_doctor/
  loader.py       read the four Olist files, coerce types, fail loudly
  profile.py      what the catalog contains: sizes, empty cells, ranges, money
  detectors.py    the thirteen checks
  scoring.py      the score and its per-dimension arithmetic
  decisions.py    fix first / discontinue / merge
  report.py       markdown, json and the evidence CSVs
  html_report.py  the local page
  cli.py          profile, scan, report
scripts/fetch_data.py   download the Olist CSVs, write checksums.json
tests/                  35 tests over a real 15-row slice of the catalog
notebook/               the same analysis, step by step, with outputs
docs/method.md          the rules, the weights, what it cannot tell you
reports/                the report generated from the real catalog
WRITEUP.md              what the catalog looked like, in prose
```

## Data

The [Olist dataset](https://github.com/olist/work-at-olist-data/tree/master/datasets)
is public and free. `scripts/fetch_data.py` downloads five CSVs from that
repository and writes their SHA-256 checksums to `data/raw/checksums.json`, so a
report can be traced back to exact input files. Raw data is not committed; the
report is.

Nothing here calls a paid service, needs an API key or spends money.

## License

MIT, see [LICENSE](LICENSE).
