## fr-2026-mostly-specified

928 products with 3453 declared percents (recipe share basis), hidden from the models and compared to their estimates. Error per product = sum over the declared percents of the product of |estimated − declared| recipe share, in percentage points (pp). 95% confidence intervals from 2000 bootstrap samples. Difference vs. baseline: paired, on the same products (negative = better than baseline).

| Model | Mean error per product (pp) [95% CI] | Median (pp) | P90 (pp) | Mean error per declared percent (pp) | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|---|
| Ordering only (Product Opener) | 39.8 [38.6, 41.1] | 40.2 | 64.9 | 10.7 | (baseline) |
| CVXPY Pass 1 only | 33.7 [32.3, 35.3] | 33.0 | 63.1 | 9.1 | -6.1 [-7.1, -5.1] |
| GLOP | 35.0 [33.1, 36.7] | 30.4 | 74.4 | 9.4 | -4.8 [-7.0, -2.6] |
| CVXPY (Pass 1 + 2) | 32.0 [30.4, 33.6] | 29.0 | 64.8 | 8.6 | -7.8 [-9.6, -5.9] |

### fr-2026-mostly-specified: mean error per product (pp) by category group

Category groups with at least 10 products. A product can be in several groups. Products that lose moisture (biscuits, breads, crisps, dried products...) are mostly not on the recipe share basis and are reported with the specified quantities metrics.

| Category group | Products | Ordering only (Product Opener) | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) |
|---|---|---|---|---|---|
| other | 508 | 39.6 | 33.3 | 33.0 | **30.7** |
| meals | 117 | 46.4 | 42.5 | 42.6 | **41.1** |
| fishes and seafood | 92 | 39.4 | 27.2 | 27.0 | **25.0** |
| spreads | 69 | 37.4 | 30.5 | 19.6 | **19.1** |
| beverages | 66 | 35.0 | **33.3** | 53.9 | 36.5 |
| plant-based milks | 56 | 33.4 | **31.8** | 55.2 | 35.2 |
| yogurts and dairy desserts | 26 | 35.9 | **32.6** | 43.6 | 43.9 |
| jams | 23 | 33.2 | 31.3 | **21.8** | **21.8** |
| breakfast cereals | 20 | 46.5 | **44.8** | 47.0 | 45.6 |
| cheeses | 16 | 46.7 | **37.4** | 38.1 | 45.3 |
| fats | 11 | 28.4 | **25.3** | 46.7 | 26.0 |
| all products | 928 | 39.8 | 33.7 | 35.0 | 32.0 |

### fr-2026-mostly-specified: mean error per product (pp) by number of top level ingredients

| Top level ingredients | Products | Mean declared percents per product | Ordering only (Product Opener) | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) |
|---|---|---|---|---|---|---|
| 2 | 430 | 2.6 | 34.1 | 26.4 | 28.0 | **24.9** |
| 3-4 | 350 | 3.8 | 42.5 | 36.6 | 38.0 | **34.8** |
| 5-7 | 120 | 5.8 | 48.8 | 47.8 | 50.0 | **46.5** |
| 8 or more | 28 | 10.7 | 56.1 | 49.7 | **40.3** | 43.8 |

## en-2026-mostly-specified

436 products with 1629 declared percents (recipe share basis), hidden from the models and compared to their estimates. Error per product = sum over the declared percents of the product of |estimated − declared| recipe share, in percentage points (pp). 95% confidence intervals from 2000 bootstrap samples. Difference vs. baseline: paired, on the same products (negative = better than baseline).

| Model | Mean error per product (pp) [95% CI] | Median (pp) | P90 (pp) | Mean error per declared percent (pp) | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|---|
| Ordering only (Product Opener) | 39.5 [37.7, 41.2] | 40.1 | 62.0 | 10.6 | (baseline) |
| CVXPY Pass 1 only | 35.5 [33.6, 37.5] | 36.3 | 63.0 | 9.5 | -4.0 [-5.3, -2.8] |
| GLOP | 37.9 [35.0, 40.8] | 32.9 | 86.2 | 10.1 | -1.6 [-5.0, +1.6] |
| CVXPY (Pass 1 + 2) | 32.8 [30.5, 35.1] | 30.6 | 61.5 | 8.8 | -6.7 [-9.1, -4.3] |

### en-2026-mostly-specified: mean error per product (pp) by category group

Category groups with at least 10 products. A product can be in several groups. Products that lose moisture (biscuits, breads, crisps, dried products...) are mostly not on the recipe share basis and are reported with the specified quantities metrics.

| Category group | Products | Ordering only (Product Opener) | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) |
|---|---|---|---|---|---|
| other | 277 | 41.3 | 37.5 | 34.9 | **33.7** |
| meals | 45 | 48.7 | 44.3 | **40.3** | 46.7 |
| fats | 27 | **17.0** | 18.2 | 81.7 | 18.9 |
| breakfast cereals | 20 | 37.3 | 34.7 | **30.8** | 35.1 |
| beverages | 19 | 28.6 | **23.2** | 32.1 | 23.7 |
| plant-based milks | 16 | 25.5 | **20.0** | 32.5 | 22.3 |
| spreads | 12 | 41.4 | 10.6 | 14.0 | **8.0** |
| sauces | 10 | 49.5 | 47.0 | **32.6** | 34.0 |
| all products | 436 | 39.5 | 35.5 | 37.9 | 32.8 |

### en-2026-mostly-specified: mean error per product (pp) by number of top level ingredients

| Top level ingredients | Products | Mean declared percents per product | Ordering only (Product Opener) | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) |
|---|---|---|---|---|---|---|
| 2 | 213 | 2.5 | 34.1 | 27.7 | 36.3 | **26.9** |
| 3-4 | 141 | 3.6 | 43.7 | 41.1 | **34.8** | 35.2 |
| 5-7 | 61 | 5.8 | 44.1 | 44.3 | 47.7 | **43.5** |
| 8 or more | 21 | 10.9 | 52.4 | 51.3 | **45.5** | 45.7 |

## other-2026-mostly-specified

905 products with 3630 declared percents (recipe share basis), hidden from the models and compared to their estimates. Error per product = sum over the declared percents of the product of |estimated − declared| recipe share, in percentage points (pp). 95% confidence intervals from 2000 bootstrap samples. Difference vs. baseline: paired, on the same products (negative = better than baseline).

| Model | Mean error per product (pp) [95% CI] | Median (pp) | P90 (pp) | Mean error per declared percent (pp) | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|---|
| Ordering only (Product Opener) | 40.7 [39.3, 42.2] | 40.0 | 68.6 | 10.2 | (baseline) |
| CVXPY Pass 1 only | 37.3 [35.8, 38.8] | 34.5 | 69.7 | 9.3 | -3.4 [-4.3, -2.5] |
| GLOP | 37.1 [35.2, 39.0] | 32.0 | 80.0 | 9.3 | -3.6 [-5.7, -1.7] |
| CVXPY (Pass 1 + 2) | 35.5 [33.8, 37.2] | 30.0 | 74.2 | 8.8 | -5.3 [-7.0, -3.4] |

### other-2026-mostly-specified: mean error per product (pp) by category group

Category groups with at least 10 products. A product can be in several groups. Products that lose moisture (biscuits, breads, crisps, dried products...) are mostly not on the recipe share basis and are reported with the specified quantities metrics.

| Category group | Products | Ordering only (Product Opener) | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) |
|---|---|---|---|---|---|
| other | 507 | 39.8 | 35.1 | 34.4 | **32.2** |
| meals | 130 | 48.5 | 47.5 | **42.4** | 46.4 |
| beverages | 65 | 32.5 | **28.7** | 37.9 | 36.0 |
| plant-based milks | 55 | 33.1 | **29.5** | 38.4 | 36.7 |
| fishes and seafood | 44 | 38.9 | 38.2 | 38.7 | **33.6** |
| spreads | 43 | 45.4 | 42.4 | 40.3 | **38.9** |
| breakfast cereals | 35 | 35.0 | 33.5 | 36.7 | **32.4** |
| yogurts and dairy desserts | 26 | **32.8** | 33.0 | 33.4 | 36.8 |
| processed meats | 22 | **51.5** | 53.5 | 61.7 | 55.5 |
| sauces | 19 | 54.2 | 50.5 | 44.0 | **43.1** |
| chocolates | 19 | 45.5 | 43.2 | 30.2 | **27.4** |
| cheeses | 14 | 40.4 | 34.5 | 39.5 | **31.3** |
| all products | 905 | 40.7 | 37.3 | 37.1 | 35.5 |

### other-2026-mostly-specified: mean error per product (pp) by number of top level ingredients

| Top level ingredients | Products | Mean declared percents per product | Ordering only (Product Opener) | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) |
|---|---|---|---|---|---|---|
| 2 | 489 | 2.9 | 35.4 | 32.4 | 32.7 | **31.7** |
| 3-4 | 269 | 4.2 | 46.1 | 40.4 | 38.3 | **36.0** |
| 5-7 | 113 | 6.3 | 46.5 | 46.6 | 48.1 | **46.3** |
| 8 or more | 34 | 10.3 | 56.3 | 53.2 | 55.8 | **50.6** |

