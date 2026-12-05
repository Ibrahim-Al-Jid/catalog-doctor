# Catalog Doctor report: Olist Brazilian e-commerce catalog

Generated 2026-12-05T20:18:01+00:00 from the public Olist dataset, catalog as of 2018-10-17.

## Score: 80.2 / 100 (grade B, sound with material gaps)

19.82 points lost across 8 dimensions. R$592,018.04 of revenue sits behind flagged rows, 4.36% of the R$13,591,643.70 in the catalog.

| Dimension | Weight | Points lost | Worst finding |
|---|---|---|---|
| Identifiers and references | 15 | 0.00 |  |
| Categories | 15 | 3.89 | Products with no category (1.85% of a 5% tolerance) |
| Shipping attributes | 15 | 0.79 | Weight and dimensions that contradict each other (0.66% of a 5% tolerance) |
| Content completeness | 15 | 3.89 | Rows where every content field is empty at once (1.85% of a 5% tolerance) |
| Duplicated entries | 10 | 1.41 | Distinct ids that describe the same product (3.51% of a 10% tolerance) |
| Orders and sellability | 10 | 1.09 | Orders that contain no line items (0.78% of a 5% tolerance) |
| Pricing | 10 | 0.04 | Prices that cannot be trusted (0.05% of a 5% tolerance) |
| Revenue exposure | 10 | 8.71 | Revenue sitting behind flagged rows (4.36% of a 5% tolerance) |

## What the catalog contains

- 32,951 products, 32,951 distinct ids
- 73 categories in use, 71 in the translation table
- 112,650 order lines, 3,095 sellers, R$13,591,643.70 of item revenue
- 99,441 orders between 2016-09-04 and 2018-10-17

Empty cells per product column:

| Column | Empty rows |
|---|---|
| product_id | 0 |
| category | 610 |
| name_length | 610 |
| description_length | 610 |
| photos_qty | 610 |
| weight_g | 2 |
| length_cm | 2 |
| height_cm | 2 |
| width_cm | 2 |

## Findings

### Products with no weight or no dimensions

**CRITICAL** · 2 of 32,951 (0.01%) · R$2,497.00 at stake · dimension: Shipping attributes

Without weight and dimensions the product cannot be quoted for freight, cannot be packed and cannot be sold for delivery without a manual quote.

| product_id | category | weight_g | length_cm | height_cm | width_cm |
|---|---|---|---|---|---|
| 09ff539a6217… | bebes |  |  |  |  |
| 5eb564652db7… |  |  |  |  |  |

**Fix:** Weigh and measure the product, or take the values from the supplier's datasheet.

### Orders that contain no line items

**HIGH** · 775 of 99,441 (0.78%) · R$0.00 at stake · dimension: Orders and sellability

An order with no line items has a customer, a status and a date but nothing to ship. Whatever revenue reporting runs on order lines loses these orders silently.

| order_status | orders |
|---|---|
| unavailable | 603 |
| canceled | 164 |
| created | 5 |
| invoiced | 2 |
| shipped | 1 |

**Fix:** Confirm whether the lines were dropped in export or the orders are genuinely empty, then reconcile with the order system.

### Rows where every content field is empty at once

**HIGH** · 610 of 32,951 (1.85%) · R$179,535.28 at stake · dimension: Content completeness

A row that has an id and shipping measurements but no category, no name length, no description length and no photo count is the signature of a partial import: the feed landed without its content columns.

| product_id | weight_g | length_cm | photos_qty |
|---|---|---|---|
| a41e356c76fa… | 650.00 | 17.00 |  |
| d8dee61c2034… | 300.00 | 16.00 |  |
| 56139431d72c… | 200.00 | 20.00 |  |
| 46b48281eb6d… | 18,500.00 | 41.00 |  |
| 5fb61f482620… | 300.00 | 35.00 |  |

**Fix:** Re-import these rows with their content columns, or set them aside until the source feed is fixed.

### Products with no category

**HIGH** · 610 of 32,951 (1.85%) · R$179,535.28 at stake · dimension: Categories

A product with no category cannot be placed in navigation, cannot be browsed, and cannot be reported on by category. The revenue on these rows is invisible to every category view.

| product_id | weight_g | photos_qty | description_length |
|---|---|---|---|
| a41e356c76fa… | 650.00 |  |  |
| d8dee61c2034… | 300.00 |  |  |
| 56139431d72c… | 200.00 |  |  |
| 46b48281eb6d… | 18,500.00 |  |  |
| 5fb61f482620… | 300.00 |  |  |

**Fix:** Assign a category to each row, either from the supplier feed or by mapping its sibling rows.

### Products whose every order line was canceled or unavailable

**HIGH** · 222 of 32,951 (0.67%) · R$57,008.51 at stake · dimension: Orders and sellability

These products appear in orders, but no unit ever reached a customer: every line they appear on ended as canceled or unavailable. They occupy catalog space and shipping data without ever selling.

| product_id | order_id | order_status | price |
|---|---|---|---|
| 03dc797f6faa… | 0691511b757c… | canceled | 199.00 |
| 0350ac874c89… | 263f5778d113… | canceled | 19.90 |
| 0418d6ca9336… | 54a8822ca8bf… | canceled | 339.00 |
| 01886ce599b5… | 82b564e3b8ef… | canceled | 40.00 |
| 03b10f5e3ef0… | 891e419a9019… | canceled | 425.00 |

**Fix:** Confirm the products are still stocked; discontinue the ones that keep failing to ship.

### Products recorded as weighing nothing

**HIGH** · 4 of 32,951 (0.01%) · R$949.50 at stake · dimension: Shipping attributes

A weight of zero is not a measurement. Freight calculators treat it as weightless and quote a price that the carrier will not honour.

| product_id | category | weight_g | length_cm | height_cm | width_cm |
|---|---|---|---|---|---|
| 81781c0fed9f… | cama_mesa_banho | 0.00 | 30.00 | 25.00 | 30.00 |
| 8038040ee2a7… | cama_mesa_banho | 0.00 | 30.00 | 25.00 | 30.00 |
| 36ba42dd1870… | cama_mesa_banho | 0.00 | 30.00 | 25.00 | 30.00 |
| e673e90efa65… | cama_mesa_banho | 0.00 | 30.00 | 25.00 | 30.00 |

**Fix:** Replace the zero with the real weight.

### Distinct ids that describe the same product

**MEDIUM** · 1,158 of 32,951 (3.51%) · R$266,459.61 at stake · dimension: Duplicated entries

Two ids with identical category, content lengths, photo count, weight and dimensions are most likely one product entered twice. Each copy splits the sales history and the stock.

| products | category | weight_g | revenue_brl | product_ids | more_ids |
|---|---|---|---|---|---|
| 16 | beleza_saude | 150.00 | 17,761.52 | c589625c8ccc…, 4f0abfbee756…, aa70ae9ee9a7…, 3a362c0e7f9a… | 12 |
| 2 | cama_mesa_banho | 800.00 | 7,824.62 | ec2d43cc5976…, 553e0e7590d3… | 0 |
| 8 | beleza_saude | 200.00 | 7,501.76 | 8ceb6a29cf06…, 2dd91cf063cf…, 3258acb04d37…, 832b74a0faa3… | 4 |

**Fix:** Review each group and merge the ids onto the row with the sales history.

### Weight and dimensions that contradict each other

**MEDIUM** · 217 of 32,945 (0.66%) · R$92,061.22 at stake · dimension: Shipping attributes

Weight divided by volume gives a density. Real goods land between 0.005 and 2.0 g/cm3; outside that band at least one of the two numbers is wrong, so the shipping quote will be wrong as well.

| product_id | category | weight_g | volume_cm3 | density_g_cm3 |
|---|---|---|---|---|
| 0d94e21c8156… | cool_stuff | 50.00 | 226,981.00 | 0.00 |
| 5adec7749899… | ferramentas_jardim | 50.00 | 180,180.00 | 0.00 |
| 5837bba0ce6e… | moveis_decoracao | 2.00 | 6,292.00 | 0.00 |
| 8aae4df46baf… | moveis_decoracao | 2.00 | 6,292.00 | 0.00 |
| ad7d07f5775f… | moveis_decoracao | 2.00 | 6,292.00 | 0.00 |

**Fix:** Re-measure the flagged products; usually one dimension is off by a factor of ten.

### Prices that cannot be trusted

**MEDIUM** · 17 of 32,951 (0.05%) · R$16,942.44 at stake · dimension: Pricing

A line priced at zero or below cannot be invoiced. The same product sold at prices more than 3x apart usually means two different products share one id, or one price was typed wrong.

| product_id | min_price_brl | max_price_brl | price_ratio | lines |
|---|---|---|---|---|
| 613a1da144b1… | 19.00 | 190.00 | 10.00 | 3 |
| 668627d7997b… | 6.33 | 49.89 | 7.88 | 2 |
| d41d8cd98f00… | 39.99 | 259.90 | 6.50 | 13 |
| d69e906470f9… | 17.00 | 89.90 | 5.29 | 7 |
| f03859e4cc21… | 35.00 | 159.99 | 4.57 | 15 |

**Fix:** Check the flagged products against the price list and split ids that cover two products.

### Categories used by products but missing from the translation table

**MEDIUM** · 13 of 32,951 (0.04%) · R$5,514.48 at stake · dimension: Categories

The catalog ships Portuguese category names plus an English translation table. A category used by products but absent from that table has no English label, so any English-facing surface shows a raw slug or nothing.

| category | products | revenue_brl |
|---|---|---|
| portateis_cozinha_e_preparadores_de_alimentos | 10 | 3,968.53 |
| pc_gamer | 3 | 1,545.95 |

**Fix:** Add the missing categories to the translation table, or map them onto existing ones.

## Categories carrying the most flagged products

A total is a headline; a category is something someone can be handed on a Monday.

| Category | Products | Flagged | Flagged share | Revenue | Flagged revenue |
|---|---|---|---|---|---|
| cama_mesa_banho | 3,029 | 202 | 6.7% | R$1,036,988.68 | R$65,199.80 |
| beleza_saude | 2,444 | 103 | 4.2% | R$1,258,681.34 | R$47,829.46 |
| moveis_decoracao | 2,657 | 191 | 7.2% | R$729,762.49 | R$34,840.73 |
| informatica_acessorios | 1,639 | 64 | 3.9% | R$911,954.32 | R$28,708.69 |
| esporte_lazer | 2,867 | 107 | 3.7% | R$988,048.97 | R$25,766.93 |
| cool_stuff | 789 | 40 | 5.1% | R$635,290.85 | R$25,372.59 |
| automotivo | 1,900 | 63 | 3.3% | R$592,720.11 | R$22,311.07 |
| relogios_presentes | 1,329 | 32 | 2.4% | R$1,205,005.68 | R$17,913.10 |
| fashion_calcados | 173 | 107 | 61.9% | R$23,562.77 | R$14,256.52 |
| telefonia | 1,134 | 114 | 10.1% | R$323,667.53 | R$13,998.38 |

## Checks that came back clean

- The same product id listed more than once (checked 32,951 rows, found nothing)
- Product ids that are not 32-character lowercase hex (checked 32,951 rows, found nothing)
- Order lines that point at a product the catalog does not have (checked 112,650 rows, found nothing)

## Decisions

### 1. Fix first

1. **Products with no category** (610 rows, R$179,535.28 at stake). Assign a category to each row, either from the supplier feed or by mapping its sibling rows.
2. **Weight and dimensions that contradict each other** (217 rows, R$92,061.22 at stake). Re-measure the flagged products; usually one dimension is off by a factor of ten.
3. **Products whose every order line was canceled or unavailable** (222 rows, R$57,008.51 at stake). Confirm the products are still stocked; discontinue the ones that keep failing to ship.
4. **Prices that cannot be trusted** (17 rows, R$16,942.44 at stake). Check the flagged products against the price list and split ids that cover two products.
5. **Categories used by products but missing from the translation table** (13 rows, R$5,514.48 at stake). Add the missing categories to the translation table, or map them onto existing ones.
6. **Products with no weight or no dimensions** (2 rows, R$2,497.00 at stake). Weigh and measure the product, or take the values from the supplier's datasheet.

Folded into the list above because they describe the same rows:

- Rows where every content field is empty at once (610 rows) → Products with no category

### 2. Discontinue

**Products no unit of which ever shipped: 222 products** (every order line for the product ended canceled or unavailable).

| product_id | units | revenue_brl | last_sale | days_since_last_sale | order_statuses |
|---|---|---|---|---|---|
| 3db0b74faf0d… | 4 | 9,199.80 | 2018-07-12 | 97 | canceled |
| 8397dc503d1a… | 6 | 1,854.00 | 2017-04-24 | 541 | canceled |
| 66b1f09e746c… | 5 | 1,795.00 | 2018-07-22 | 86 | canceled |
| 650e39eebfbf… | 1 | 1,669.87 | 2018-07-29 | 80 | canceled |
| 8db17861b9c5… | 1 | 1,449.80 | 2017-04-17 | 547 | canceled |

**Products that sold once and have been quiet since: 5,459 products** (one unit sold, last sale at least 365 days before 2018-10-17).

| product_id | units | revenue_brl | last_sale | days_since_last_sale | order_statuses |
|---|---|---|---|---|---|
| 489ae2aa008f… | 1 | 6,735.00 | 2017-02-12 | 611 | delivered |
| 1bdf5e673158… | 1 | 6,499.00 | 2017-05-24 | 510 | delivered |
| a6492cc69376… | 1 | 4,799.00 | 2017-04-01 | 564 | delivered |
| c3ed642d5925… | 1 | 4,690.00 | 2017-04-18 | 546 | delivered |
| 6902c1962dd1… | 1 | 3,999.90 | 2017-03-18 | 577 | delivered |

### 3. Merge

**463 groups covering 1,158 products** (identical category, content lengths, photo count, weight and dimensions), R$266,459.61 of revenue between them.

| products | category | weight_g | revenue_brl | keep | merge_ids |
|---|---|---|---|---|---|
| 16 | beleza_saude | 150.00 | 17,761.52 | f889fb87b505… | c589625c8ccc…, 4f0abfbee756…, aa70ae9ee9a7…, 3a362c0e7f9a…, 43b54d1fc56f… |
| 2 | cama_mesa_banho | 800.00 | 7,824.62 | ec2d43cc5976… | 553e0e7590d3… |
| 8 | beleza_saude | 200.00 | 7,501.76 | 0a4f9f421af6… | 8ceb6a29cf06…, 2dd91cf063cf…, 3258acb04d37…, 832b74a0faa3…, 4713819035a9… |
| 2 | beleza_saude | 30,000.00 | 6,080.00 | 1d16c0509e70… | d15010eecc80… |
| 2 |  | 450.00 | 5,074.13 | ad88641611c3… | 8d39a63db6a9… |

## How to reproduce

```bash
python3 scripts/fetch_data.py --out data/raw
python3 -m catalog_doctor report --data data/raw --out reports
```

Method and scoring formula: `docs/method.md`. Every finding lists its rows in `reports/evidence/`.
