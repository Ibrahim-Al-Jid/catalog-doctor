# How Catalog Doctor decides what is wrong

Catalog Doctor reads four files from the Olist catalog export, runs thirteen
checks over them, and turns what it finds into one score and three lists of
decisions. Nothing in the report is typed in by hand: every number is computed
from the files, and every finding names the rows behind it in
`reports/evidence/`.

## What it reads

| File | Used for |
|---|---|
| `olist_products_dataset.csv` | the catalog itself: category, content lengths, photos, weight, dimensions |
| `product_category_name_translation.csv` | Portuguese to English category names |
| `olist_order_items_dataset.csv` | every line sold, its price and freight |
| `olist_orders_dataset.csv` | order status and dates, used to tell sold from shipped |

The product file keeps Olist's own column spelling, including
`product_name_lenght`, so each column can be checked against the source. The
loader renames them to `name_length`, `weight_g`, `length_cm` and so on.

## The checks

Each check has a severity, a population (what it counts against) and a
tolerance: the share of the population at which that defect counts as fully
broken. Tolerances exist because a 0.01% rate and a 20% rate are not the same
problem, and because a catalog is never perfect.

| Check | Rule | Severity | Tolerance |
|---|---|---|---|
| `malformed_product_ids` | product id is not 32 lowercase hex characters | critical | 0.1% |
| `duplicate_product_ids` | the same id appears on more than one row | critical | 0.1% |
| `orphan_order_items` | an order line points at a product the catalog does not have | high | 0.5% |
| `missing_category` | no category on the row | high | 5% |
| `untranslated_categories` | category used by products but absent from the translation table | medium | 2% |
| `blank_content_block` | category, name length, description length and photo count all empty on one row | high | 5% |
| `missing_shipping_attributes` | no weight, or a missing dimension | critical | 1% |
| `zero_weight` | weight recorded as 0 | high | 1% |
| `implausible_density` | weight ÷ volume outside 0.005 to 2.0 g/cm³ | medium | 5% |
| `duplicate_attribute_rows` | two or more ids sharing category, content lengths, photo count, weight and dimensions | medium | 10% |
| `orders_without_items` | an order with no line items | high | 5% |
| `unsellable_products` | every order line for a product ended canceled or unavailable | high | 5% |
| `price_anomalies` | a line priced at or below zero, or one product sold at prices more than 3x apart | medium | 5% |

The density band comes from the data's own physics: 99% of measured products
land between 0.012 and 1.22 g/cm³. A product at 0.0004 g/cm³ is lighter than
air for its box; one at 7 g/cm³ is denser than cast iron. Either way one of the
two numbers is wrong.

`duplicate_attribute_rows` is a review list, not proof. Two genuine variants
can share eight numbers, so the report calls them candidates and the merge
decision names which id to keep (the one with the sales history).

## The score

The score starts at 100 and loses points per dimension. Weights:

| Dimension | Weight |
|---|---|
| Identifiers and references | 15 |
| Categories | 15 |
| Shipping attributes | 15 |
| Content completeness | 15 |
| Duplicated entries | 10 |
| Orders and sellability | 10 |
| Pricing | 10 |
| Revenue exposure | 10 |

Inside a dimension only the worst finding counts, so ten checks that describe
the same broken rows cannot punish the catalog ten times. A finding's deduction
is:

```
deduction = dimension weight × severity multiplier × min(1, share / tolerance)

severity multiplier: critical 1.0, high 0.7, medium 0.4, low 0.2
share = affected rows / the check's population
```

Revenue exposure is the eighth dimension and it is not a defect check: it is
the revenue of every product flagged by at least one finding, as a share of
total item revenue, saturating at 5%. Counting each product once matters: two
findings that describe the same 610 rows must not count that money twice.

Grades: A ≥ 90, B 80–89, C 70–79, D 60–69, F below 60.

## The decisions

**Fix first** ranks the findings by the revenue behind them. Duplication is left
out because the merge list covers it, and a finding whose rows are a subset of a
higher-ranked finding is folded into it, so the same 610 rows are not asked to
be fixed twice.

**Discontinue** names two groups with their rules: products where every order
line ended canceled or unavailable (no unit ever shipped), and products that
sold one unit with the last sale at least a year before the catalog's last order
date.

**Merge** lists the duplicate-attribute groups, the number of ids in each, the
revenue between them, and which id to keep.

## What it cannot tell you

- Whether a price is *right*, only that it moved by a factor of three or more.
- Whether a product is still stocked. The catalog has no stock field.
- Which of two duplicate ids is the "real" one beyond keeping the one with sales.
- Anything about images or description text: the export carries lengths, not content.
