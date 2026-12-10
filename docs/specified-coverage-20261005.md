# Products with most of their ingredients specified

Source: `../candidates/candidates-20261005.jsonl.gz` (products with at least one specified percent) and `../candidates/category-distribution-20261005.json` (all products).

Eligible products: complete nutrition facts per 100 g, at least 2 top level ingredients, at most 20% unknown ingredients.
Coverage is computed on the top level ingredients (percents parsed in the export, before re-parsing and consistency checks).

## Number of products

| Scope | All products with ingredients | Eligible with ≥1 specified | ≥50% | ≥75% | ≥90% | 100% | All but one specified | Specified sum ≥90% |
|---|---|---|---|---|---|---|---|---|
| world | 1140995 | 173421 | 26387 | 9570 | 6895 | 6847 | 15917 | 37526 |
| france | 315259 | 70661 | 13266 | 4491 | 3187 | 3171 | 7663 | 18711 |
| english_speaking | 489239 | 27455 | 2800 | 1074 | 736 | 728 | 1818 | 4625 |
| europe | 650561 | 159886 | 25193 | 9093 | 6535 | 6490 | 15073 | 35482 |

Number of top level ingredients of products with ≥90% specified (10 = 10 or more): 2: 3250, 3: 1593, 4: 895, 5: 508, 6: 260, 7: 137, 8: 76, 9: 52, 10: 124

## Category groups, world

Share of products (and of unique scans) in each category group, for products with ≥90% of their ingredients specified, and for all products with an ingredients list. Ratio = share in ≥90% specified / share in all products (> 1: over-represented, < 1: under-represented). A product can be in several groups.

| Category group | ≥90% specified: products | share | all products: share | ratio | ≥90% specified: share of scans | all products: share of scans | ratio |
|---|---|---|---|---|---|---|---|
| other | 3650 | 52.9% | 51.9% | 1.02 | 47.0% | 29.5% | 1.59 |
| beverages | 377 | 5.5% | 9.3% | 0.59 | 5.0% | 11.6% | 0.43 |
| biscuits and cakes | 124 | 1.8% | 6.2% | 0.29 | 1.3% | 8.7% | 0.15 |
| meals | 762 | 11.1% | 5.8% | 1.89 | 8.0% | 7.4% | 1.08 |
| sauces | 94 | 1.4% | 4.7% | 0.29 | 0.8% | 5.6% | 0.15 |
| cheeses | 100 | 1.5% | 3.6% | 0.40 | 1.3% | 5.6% | 0.24 |
| spreads | 277 | 4.0% | 3.4% | 1.17 | 6.5% | 7.4% | 0.87 |
| plant-based milks | 289 | 4.2% | 3.4% | 1.23 | 4.2% | 5.0% | 0.84 |
| processed meats | 79 | 1.1% | 3.2% | 0.36 | 0.5% | 2.8% | 0.17 |
| yogurts and dairy desserts | 144 | 2.1% | 2.9% | 0.72 | 1.3% | 6.3% | 0.20 |
| breads | 48 | 0.7% | 2.7% | 0.26 | 0.6% | 5.5% | 0.11 |
| fishes and seafood | 554 | 8.0% | 2.3% | 3.49 | 10.0% | 3.1% | 3.24 |
| chocolates | 89 | 1.3% | 1.8% | 0.72 | 0.9% | 3.4% | 0.26 |
| breakfast cereals | 236 | 3.4% | 1.4% | 2.38 | 6.5% | 4.1% | 1.59 |
| crisps | 221 | 3.2% | 1.3% | 2.40 | 8.4% | 2.5% | 3.36 |
| soups | 40 | 0.6% | 1.1% | 0.52 | 0.4% | 1.4% | 0.26 |
| fats | 64 | 0.9% | 1.0% | 0.94 | 0.7% | 2.2% | 0.34 |
| jams | 72 | 1.0% | 0.8% | 1.27 | 0.5% | 1.3% | 0.40 |
| dried fruits and vegetables | 210 | 3.0% | 0.5% | 6.64 | 3.7% | 0.6% | 5.95 |

## Category groups, europe

Share of products (and of unique scans) in each category group, for products with ≥90% of their ingredients specified, and for all products with an ingredients list. Ratio = share in ≥90% specified / share in all products (> 1: over-represented, < 1: under-represented). A product can be in several groups.

| Category group | ≥90% specified: products | share | all products: share | ratio | ≥90% specified: share of scans | all products: share of scans | ratio |
|---|---|---|---|---|---|---|---|
| other | 3445 | 52.7% | 45.3% | 1.16 | 47.0% | 28.4% | 1.66 |
| beverages | 354 | 5.4% | 9.8% | 0.55 | 5.0% | 11.2% | 0.45 |
| meals | 726 | 11.1% | 7.4% | 1.50 | 8.0% | 8.1% | 0.99 |
| biscuits and cakes | 114 | 1.7% | 6.2% | 0.28 | 1.3% | 8.8% | 0.15 |
| spreads | 270 | 4.1% | 4.7% | 0.87 | 6.5% | 7.5% | 0.87 |
| sauces | 89 | 1.4% | 4.1% | 0.33 | 0.8% | 5.5% | 0.15 |
| processed meats | 77 | 1.2% | 4.1% | 0.28 | 0.5% | 3.1% | 0.16 |
| cheeses | 98 | 1.5% | 4.1% | 0.37 | 1.4% | 5.5% | 0.25 |
| plant-based milks | 273 | 4.2% | 3.9% | 1.07 | 4.2% | 5.1% | 0.82 |
| yogurts and dairy desserts | 140 | 2.1% | 3.6% | 0.59 | 1.3% | 6.1% | 0.21 |
| fishes and seafood | 542 | 8.3% | 3.0% | 2.78 | 10.1% | 3.2% | 3.12 |
| breads | 45 | 0.7% | 2.9% | 0.24 | 0.6% | 5.8% | 0.10 |
| chocolates | 77 | 1.2% | 2.6% | 0.45 | 0.8% | 3.5% | 0.23 |
| breakfast cereals | 228 | 3.5% | 1.8% | 1.91 | 6.3% | 4.2% | 1.49 |
| crisps | 220 | 3.4% | 1.5% | 2.23 | 8.5% | 2.4% | 3.52 |
| jams | 71 | 1.1% | 1.3% | 0.84 | 0.5% | 1.3% | 0.39 |
| soups | 36 | 0.6% | 1.1% | 0.50 | 0.4% | 1.4% | 0.24 |
| fats | 36 | 0.6% | 1.0% | 0.57 | 0.7% | 2.1% | 0.34 |
| dried fruits and vegetables | 206 | 3.2% | 0.7% | 4.79 | 3.7% | 0.7% | 5.66 |

## Category groups, france

Share of products (and of unique scans) in each category group, for products with ≥90% of their ingredients specified, and for all products with an ingredients list. Ratio = share in ≥90% specified / share in all products (> 1: over-represented, < 1: under-represented). A product can be in several groups.

| Category group | ≥90% specified: products | share | all products: share | ratio | ≥90% specified: share of scans | all products: share of scans | ratio |
|---|---|---|---|---|---|---|---|
| other | 1664 | 52.2% | 41.0% | 1.27 | 46.5% | 26.3% | 1.77 |
| beverages | 204 | 6.4% | 10.1% | 0.64 | 5.7% | 10.9% | 0.52 |
| meals | 252 | 7.9% | 9.0% | 0.88 | 6.6% | 9.3% | 0.71 |
| biscuits and cakes | 16 | 0.5% | 7.6% | 0.07 | 0.1% | 10.0% | 0.01 |
| spreads | 172 | 5.4% | 5.4% | 1.00 | 7.0% | 7.8% | 0.90 |
| processed meats | 32 | 1.0% | 5.1% | 0.20 | 0.3% | 3.1% | 0.09 |
| plant-based milks | 146 | 4.6% | 4.2% | 1.09 | 5.0% | 5.1% | 0.98 |
| cheeses | 62 | 1.9% | 4.1% | 0.48 | 1.5% | 5.7% | 0.27 |
| sauces | 41 | 1.3% | 4.0% | 0.32 | 0.6% | 5.2% | 0.11 |
| yogurts and dairy desserts | 47 | 1.5% | 3.8% | 0.39 | 0.7% | 6.5% | 0.11 |
| fishes and seafood | 416 | 13.1% | 3.7% | 3.53 | 14.1% | 3.7% | 3.82 |
| chocolates | 2 | 0.1% | 2.8% | 0.02 | 0.0% | 3.5% | 0.01 |
| breads | 18 | 0.6% | 2.4% | 0.24 | 0.5% | 5.7% | 0.09 |
| jams | 61 | 1.9% | 1.7% | 1.12 | 0.8% | 1.5% | 0.51 |
| breakfast cereals | 75 | 2.4% | 1.6% | 1.51 | 4.5% | 4.0% | 1.12 |
| crisps | 121 | 3.8% | 1.3% | 3.03 | 10.2% | 2.2% | 4.72 |
| soups | 14 | 0.4% | 1.2% | 0.36 | 0.3% | 1.5% | 0.17 |
| fats | 20 | 0.6% | 1.1% | 0.59 | 0.2% | 2.1% | 0.11 |
| dried fruits and vegetables | 100 | 3.1% | 0.7% | 4.42 | 3.7% | 0.6% | 5.78 |

## Category groups, english_speaking

Share of products (and of unique scans) in each category group, for products with ≥90% of their ingredients specified, and for all products with an ingredients list. Ratio = share in ≥90% specified / share in all products (> 1: over-represented, < 1: under-represented). A product can be in several groups.

| Category group | ≥90% specified: products | share | all products: share | ratio | ≥90% specified: share of scans | all products: share of scans | ratio |
|---|---|---|---|---|---|---|---|
| other | 437 | 59.4% | 60.2% | 0.99 | 45.6% | 34.6% | 1.32 |
| beverages | 27 | 3.7% | 7.9% | 0.46 | 1.2% | 12.0% | 0.10 |
| sauces | 14 | 1.9% | 5.9% | 0.32 | 1.0% | 7.4% | 0.14 |
| biscuits and cakes | 20 | 2.7% | 5.9% | 0.46 | 3.8% | 6.2% | 0.62 |
| meals | 86 | 11.7% | 4.5% | 2.60 | 10.0% | 5.5% | 1.82 |
| cheeses | 9 | 1.2% | 2.9% | 0.42 | 0.8% | 3.7% | 0.21 |
| breads | 3 | 0.4% | 2.6% | 0.16 | 0.1% | 6.2% | 0.02 |
| plant-based milks | 20 | 2.7% | 2.6% | 1.06 | 1.0% | 4.2% | 0.24 |
| processed meats | 2 | 0.3% | 2.0% | 0.13 | 0.0% | 1.4% | 0.00 |
| spreads | 15 | 2.0% | 1.7% | 1.20 | 5.0% | 6.3% | 0.80 |
| yogurts and dairy desserts | 10 | 1.4% | 1.7% | 0.81 | 0.4% | 5.6% | 0.08 |
| fishes and seafood | 20 | 2.7% | 1.4% | 1.90 | 10.9% | 1.7% | 6.34 |
| soups | 6 | 0.8% | 1.3% | 0.64 | 0.2% | 1.5% | 0.15 |
| crisps | 11 | 1.5% | 1.2% | 1.30 | 6.9% | 3.4% | 2.02 |
| breakfast cereals | 27 | 3.7% | 1.0% | 3.63 | 10.9% | 5.3% | 2.08 |
| fats | 29 | 3.9% | 1.0% | 4.00 | 0.4% | 2.4% | 0.15 |
| chocolates | 17 | 2.3% | 0.7% | 3.33 | 2.2% | 2.8% | 0.81 |
| dried fruits and vegetables | 18 | 2.4% | 0.2% | 10.06 | 3.8% | 0.8% | 4.73 |
| jams | 2 | 0.3% | 0.2% | 1.50 | 0.8% | 0.8% | 1.06 |

