# What the Olist catalog actually looked like

The Olist dataset is a Brazilian marketplace's export: 32,951 products, 112,650
order lines, 99,441 orders and 3,095 sellers, covering 4 September 2016 to 17
October 2018. It is the closest thing to a real store catalog that is public and
free, which makes it the right thing to point a catalog audit at.

Catalog Doctor scores it **80.2 out of 100**. That is not a bad catalog. It is a
catalog with a handful of concentrated problems, and the point of the exercise
is that you can see exactly where they are.

## The product table is the order history

Every one of the 32,951 products appears in at least one order line. There is no
dead stock in the export, because the export is derived from what sold. That
changes how "unsellable" has to be measured: not by absence of sales, but by
what happened to the sales that exist.

The shape of the sales is steep. The median product earned R$136.75. Half of the
catalog sold exactly one unit: 18,117 products, 21.47% of revenue between them.
The top 1% of products took 24.47% of revenue. Any catalog cleanup has to respect
that: a defect on a top-1% product costs more than a hundred defects in the tail.

## One import gap, not six hundred mistakes

610 products have no category. On their own that reads like 610 forgotten
fields. It is not. The same 610 rows also have no name length, no description
length and no photo count, while their weight and dimensions are present on 609
of them. Four content columns empty at once, on the same rows, with the shipping
columns intact, is the signature of a feed that landed without its content half.

Those rows carry R$179,535 of revenue, 1.32% of the catalog, and no category
page can show any of it. It is one fix: re-import the block with its content
columns.

## Weight and dimensions that cannot both be true

Weight divided by volume gives a density. Across the catalog the median product
is 0.117 g/cm3 and 99% sit between 0.012 and 1.22. 217 products fall outside the
0.005 to 2.0 band. One is 0.0004 g/cm3, which is lighter than air for the box it
ships in. Another is 7.3, denser than cast iron. In each case at least one of the
two measurements is wrong.

That matters more than it sounds. Freight is 16.6% of item revenue in this
catalog (R$2.26M against R$13.59M of items), so a wrong weight is a wrong quote
on every one of those orders, and R$92,061 of revenue sits behind those 217
products.

## A thousand products that might be the same product twice

463 groups of ids share all eight attributes the catalog lets us compare:
category, name length, description length, photo count, weight and the three
dimensions. 1,158 products in total, R$266,460 of revenue between them. The
largest single group has 16 products in `beleza_saude`, all 150 g.

This is a review list, not a verdict. Two genuine variants can share eight
numbers, especially when the difference lives in a name we only have the length
of. The report says so, and the merge decision names which id to keep: the one
with the sales history.

## Orders that exist and never shipped

549 order lines ended canceled or unavailable. For 222 products that is every
line they have: they are in the catalog, they appear in orders, and no unit ever
reached a customer. A further 775 orders contain no line items at all: a
customer, a status, a date, and nothing to ship.

## The taxonomy is nearly complete, which makes the gaps visible

73 categories are in use and 71 have an English translation. The two that do not,
`pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`, cover 13 products
and appear nowhere else: their products are flagged at 100%, because one missing
translation row is a defect on every product that uses it.

The same concentration shows up elsewhere. `fashion_calcados` is 61.9% flagged:
107 of its 173 products carry a duplicate-attribute or density finding. The
catalog-wide rate is 6.3%. When a category is ten times worse than the catalog,
the problem is in how that category's data was entered, not in the products.

## What I would do on Monday

1. Re-import the 610-row block with its content columns. R$179,535 of revenue
   becomes visible to navigation and to category reporting.
2. Re-measure the 217 products whose density is impossible. R$92,061, and every
   freight quote on them stops being a guess.
3. Work the 463 duplicate groups, largest revenue first. R$266,460 is split
   across ids that probably belong together.
4. Decide the 222 products that never shipped. R$57,008, and a catalog entry that
   has never produced a delivery.
5. Add the two missing translation rows. Thirteen products, two rows of data.
6. Reconcile the 775 empty orders with the order system before anyone reports on
   revenue by order.

## What this does not measure

The catalog has no stock field, no price list (price lives on order lines), no
images and no description text, only lengths. So Catalog Doctor can tell you the
catalog is structurally sound or not, which products are mispriced, duplicated,
uncategorised or unsellable. It cannot tell you whether the products are good,
whether the descriptions are any good, or whether anything is in stock. Those
need a different source, and pretending otherwise would be the kind of confident
answer that gets a store owner in trouble.

The full report, including every row behind every number here, is in
`reports/catalog_report.html` and `reports/evidence/`.
