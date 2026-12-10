# Environmental impact metrics of the estimated recipes (2026-12-08)

The share error (sum of |estimated − declared| recipe share per product, in pp) treats all ingredients alike.
These metrics weight the errors by the environmental impact of the ingredients, with AGRIBALYSE 3.2 factors per kg matched through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the Open Food Facts ingredients taxonomy.
They are computed per product by `scripts/compute_metrics.py` (stored in `ingredients_metrics.impact`) and reported by `scripts/summary_table.py --sections impact`. The shared code is in `scripts/impact.py`.

Indicators: **EF 3.1 single score** (mPt/kg, total from farm to consumption, AGRIBALYSE summary sheet) and **climate change, agriculture stage** (kg CO₂ eq/kg).
The agriculture stage is closest to the farm-to-retail commodity impacts used by Clark et al. Other indicators can be configured in `impact.INDICATORS`.

## Metrics

**A. Impact ratio** (Clark et al. 2022, PNAS): impact per kg of the estimated recipe ÷ impact per kg of the declared recipe.
Reported: mean |ln ratio|, mean signed relative difference, % of products within 10% and 25%, % outside [2/3, 3/2] and [1/2, 2].
Only for complete declared recipes (all top level percents declared, or all but one, the missing one being 100 − the sum of the others),
where ingredients with an impact factor make up ≥ 75% of the declared mass (Clark et al.'s rule; water counts as matched).

**B. Impact-weighted share error**: Σ over the declared ingredients of |estimated share − declared share| × impact factor.
- **B absolute**, in indicator units per kg of product: on every product with ≥ 1 declared percent. It uses the same declared percents as the share error: recipe share basis (`label_basis.py`), percents kept by `--keep-percents` excluded.
- **B relative** = B ÷ declared impact, on the complete recipes used for A, computed over the complete top level recipe.
  By the triangle inequality, B relative ≥ |ratio − 1| (unit test in `tests/test_impact.py`; it holds on all 39,001 stored product × indicator values).
- No relative version on partial labels: divided by the impact of the declared ingredients alone, it explodes when a declared ingredient has a low impact (e.g. salt 2%).

**Why both.** A lets errors cancel between ingredients with similar factors. Example: an apple and pear compote declared 70% apple, 30% pear, estimated 30% / 70%.
With the AGRIBALYSE factors (apple 0.0439, pear 0.0493 mPt/kg), A = 1.05, within 10%; B relative = 82% (2 × 40 pp of misattributed mass).
On the agriculture-stage CO₂ (apple 0.092, pear 0.069 kg CO₂ eq/kg), A = 0.89 and B relative = 76%.
A answers "is the product's impact right?" and is comparable with Clark et al.; B answers "is the impact attributed to the right ingredients?", which matters for ingredient-level uses (hotspots, substitutions, origins).

**Details.**
- Ingredients without a factor (additives, flavourings, water, unmatched ingredients) count as 0. A top level ingredient without a code takes the mean factor of its sub-ingredients, weighted by their estimated shares (as in `impact_metric.py`). The weights depend on the model, so the declared impact of a product can differ slightly between models. CIQUAL codes are read from the result products. For ingredients whose CIQUAL code has no AGRIBALYSE entry, the `agribalyse_food_code` and `agribalyse_proxy_food_code` properties of the ingredients taxonomy (70 entries, e.g. cream → 19410) are used; order: `agribalyse_food_code`, `ciqual_food_code`, `agribalyse_proxy_food_code`, `ciqual_proxy_food_code`, first code found in AGRIBALYSE.
- Estimated shares are the `percent_estimate` values, rescaled so that top level ingredients sum to 100%, as in the share metric. This matters for GLOP, which returns sums of 0 or 200 for 93 of 5,473 products.
- Products that lose moisture: when the declared basis is per 100 g of finished product (`per_100g`), `quantity_estimate` is compared and the missing percent cannot be imputed. Products with an ambiguous basis are excluded, as from the share metric (37–229 per OFF test set; none in the foodDB sets). No product of these test sets is on the `per_100g` basis.
- Paired comparisons: each table uses the products that have the metric for all compared models. "Excluded by the 75% rule" counts complete recipes that fail the rule for at least one model.
- `scripts/impact_metric.py` now uses the same functions. Before the taxonomy codes were added, it selected on `uk-fooddb-2019-all-but-one-specified` the same 870 products as in `clark-oxford-comparison.md` section 2.4 (setting `OFF_INGREDIENTS_TAXONOMY` to a missing file restores this).
  With the taxonomy codes, 898 products are eligible (cream and other ingredients with an `agribalyse_proxy_food_code` are now matched), so the A percentages below differ by up to 1.4 pt from those computed with CIQUAL codes alone.
  Without the taxonomy codes, 3 of 32 cells differed from section 2.4 by 0.1–0.3 pt (CVXPY Pass 1 outside [2/3, 3/2] 8.2 → 8.5%, CVXPY within 25% 83.2 → 83.1%, prior 0.1 within 10% 57.5 → 57.6%).
  The cause is the rescaling of estimates to 100%: stored estimates are rounded to 3 significant figures and sum to 99.8–100.3, and a few products are at a threshold. Per-product ratios differ by ≤ 0.2%.

## Results

Runs of 2026-12-07 for the OFF test sets, 2026-12-08 for the foodDB (UK 2019) sets (no GLOP run). EF single score; the agriculture-stage CO₂ tables are in the detailed sections and give the same ranking.

**A, % of products within 10% of the declared impact (EF single score)**

| Test set | Eligible products | Ordering only | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) | CVXPY prior 0.1 |
|---|---|---|---|---|---|---|
| fr-2026-specified (complete recipes only) | 125 | 32.0% | 59.2% | 65.6% | 62.4% | **68.0%** |
| en-2026-specified (complete recipes only) | 94 | 42.6% | 62.8% | **69.1%** | 63.8% | 68.1% |
| fr-2026-mostly-specified | 732 | 42.1% | 52.0% | 56.7% | 60.4% | **62.8%** |
| en-2026-mostly-specified | 363 | 44.1% | 52.6% | 57.0% | **59.2%** | 57.3% |
| other-2026-mostly-specified | 693 | 49.4% | 57.6% | 62.2% | 61.5% | **64.8%** |
| uk-fooddb-2019-all-but-one-specified | 898 | 42.8% | 58.8% | – | 60.7% | **63.3%** |

**B relative on the same products, mean (median), % of the declared impact (EF single score)**

| Test set | Ordering only | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) | CVXPY prior 0.1 |
|---|---|---|---|---|---|
| fr-2026-specified (complete recipes only) | 38.3 (27.2) | 23.9 (16.7) | 22.7 (11.9) | 22.4 (11.2) | **20.1** (12.5) |
| en-2026-specified (complete recipes only) | 35.3 (28.5) | 25.7 (17.5) | 29.2 (19.7) | 28.8 (22.0) | **25.1** (18.4) |
| fr-2026-mostly-specified | 37.3 (30.0) | 33.0 (26.6) | 31.0 (24.3) | 30.8 (22.7) | **28.5** (21.3) |
| en-2026-mostly-specified | 37.7 (32.9) | 33.9 (32.0) | 34.7 (26.7) | 31.8 (26.9) | **30.8** (26.5) |
| other-2026-mostly-specified | 35.0 (30.7) | 31.4 (28.6) | 29.9 (22.8) | 29.4 (23.4) | **26.9** (22.3) |
| uk-fooddb-2019-all-but-one-specified | 41.7 (33.2) | 33.6 (25.2) | – | 35.9 (24.6) | **32.3** (23.5) |

**B absolute on all products with ≥ 1 declared percent, mean (median), mPt/kg (EF single score)**

| Test set | Products | Ordering only | CVXPY Pass 1 only | GLOP | CVXPY (Pass 1 + 2) | CVXPY prior 0.1 |
|---|---|---|---|---|---|---|
| fr-2026-specified | 1,284 | 0.068 (0.031) | 0.055 (0.023) | 0.059 (0.021) | 0.051 (0.020) | **0.046** (0.019) |
| en-2026-specified | 1,271 | 0.066 (0.023) | 0.057 (0.020) | 0.058 (0.021) | 0.055 (0.019) | **0.052** (0.017) |
| fr-2026-mostly-specified | 928 | 0.111 (0.065) | 0.095 (0.045) | 0.095 (0.043) | 0.088 (0.039) | **0.083** (0.039) |
| en-2026-mostly-specified | 436 | 0.121 (0.075) | 0.113 (0.061) | 0.123 (0.056) | 0.104 (0.052) | **0.100** (0.052) |
| other-2026-mostly-specified | 905 | 0.129 (0.069) | 0.124 (0.060) | 0.115 (0.052) | 0.117 (0.053) | **0.109** (0.049) |
| uk-fooddb-2019-all-but-one-specified | 1,230 | 0.080 (0.046) | 0.070 (0.037) | – | 0.072 (0.037) | **0.067** (0.033) |
| uk-fooddb-2019-specified | 1,495 | 0.098 (0.033) | 0.092 (0.029) | – | **0.081** (0.024) | 0.082 (0.024) |

- **CVXPY is better than ordering only** on A and B, on all sets and both indicators. On UK partial labels, Pass 1 alone brings a small gain (B: −0.006 [−0.009, −0.003] mPt/kg) and Pass 2 most of it (−0.017 [−0.022, −0.012]).
  CVXPY prior 0.1 (PR #187) has the lowest mean B on 12 of 14 set × indicator pairs, with 95% CIs of the difference vs. ordering that exclude 0.
  On UK partial labels, CVXPY (Pass 1 + 2) is lowest, 0.001 mPt/kg and 0.005 kg CO₂ eq/kg below prior 0.1.
- **A is lenient.** With CVXPY prior 0.1, 57–68% of products are within 10% of the declared impact (EF), while B relative is 20–32% on average:
  about a quarter of the declared impact is attributed to the wrong ingredients, but errors of opposite sign cancel in the product total.
- **GLOP** has high "within 10%" values but the worst mean |ln ratio| (0.22–0.80, vs 0.09–0.16 for CVXPY prior 0.1). This is because some products have no estimate (ratio 0, ln floored at 10⁻⁶): 8, 22 and 7 eligible products in the FR, EN and other mostly specified sets.
- **Means are dominated by high-impact products.** The mean B is 1.6–3.4 times the median for the EF score, and 2.6–6.1 times for agriculture CO₂ (e.g. fr-2026-mostly-specified, CVXPY prior 0.1: mean 0.444, median 0.127 kg CO₂ eq/kg). The ratio is highest on UK partial labels: a few meat and dairy products weigh most.

- **Effect of the taxonomy AGRIBALYSE codes.** Compared with CIQUAL codes alone, 2–41 more products per set are eligible for A (e.g. 870 → 898 on the UK set), and B absolute is higher because errors on cream and the other ingredients matched through the taxonomy now count: e.g. uk-fooddb-2019-specified, ordering only, 0.055 → 0.098 mPt/kg. Model rankings are unchanged, except that Pass 1 alone is now better than ordering on UK partial labels.

## Limitations

- **On partial labels, B only covers the declared ingredients.** These are mostly the characterising ingredients (QUID), which are not a random subset. The models do not know which ingredients have declared percents, since all percents are removed before the run.
- **Large-impact products dominate the means**, so medians and P90 are also given.
- **Coverage of impact factors.** 15–25% of the complete recipes fail the 75% rule (e.g. 177 of 909 in fr-2026-mostly-specified, 306 of 1,204 in the UK set). Two causes:
  - ingredients without a CIQUAL code: pork, beef, whey, milk proteins, whey protein, peas, barley, radicchio;
  - CIQUAL codes with no AGRIBALYSE 3.2 entry and no AGRIBALYSE proxy in the taxonomy: cashew nuts (15055), pumpkin seeds (15064, new in CIQUAL 2025), pork meat and cooked ham (28205), orange juice (2070). These are mostly "average" CIQUAL foods; AGRIBALYSE proxies for them are to be added to the taxonomy.
  These ingredients count as 0 in B on all products, so B misses the errors on them (e.g. the pork share of a processed meat).
- The EF single score is the total impact of each ingredient as a retail product (including its processing, packaging and transport), not only its agricultural production. The agriculture-stage CO₂ excludes these stages.
- Differences with Clark et al. (impact factors, indicators, product sets): see `clark-oxford-comparison.md` section 2.4.

## Reproduce

```bash
for m in product_opener cvxpy_pass1 glop cvxpy cvxpy_prior0.1; do ./scripts/compute_metrics_for_model_on_test_sets.py ${m}_20261207 fr-2026-specified en-2026-specified fr-2026-mostly-specified en-2026-mostly-specified other-2026-mostly-specified; done
for m in product_opener cvxpy_pass1 cvxpy cvxpy_prior0.1; do ./scripts/compute_metrics_for_model_on_test_sets.py ${m}_20261208 uk-fooddb-2019-all-but-one-specified uk-fooddb-2019-specified; done
./scripts/summary_table.py --sections impact --models product_opener_20261207,cvxpy_pass1_20261207,glop_20261207,cvxpy_20261207,cvxpy_prior0.1_20261207 --labels "Ordering only (Product Opener)","CVXPY Pass 1 only","GLOP","CVXPY (Pass 1 + 2)","CVXPY prior 0.1 (PR #187)" --test-sets fr-2026-specified,en-2026-specified,fr-2026-mostly-specified,en-2026-mostly-specified,other-2026-mostly-specified
./scripts/summary_table.py --sections impact --models product_opener_20261208,cvxpy_pass1_20261208,cvxpy_20261208,cvxpy_prior0.1_20261208 --labels "Ordering only (Product Opener)","CVXPY Pass 1 only","CVXPY (Pass 1 + 2)","CVXPY prior 0.1 (PR #187)" --test-sets uk-fooddb-2019-all-but-one-specified,uk-fooddb-2019-specified
python3 -m pytest tests
```

Run with the system `python3` (numpy). AGRIBALYSE files: `AGRIBALYSE_PATH` (default: the Product Opener checkout, `external-data/environmental_score/agribalyse`). Indicators: `IMPACT_INDICATORS` (default `ef_score,agriculture_co2`). Ingredients taxonomy: `OFF_INGREDIENTS_TAXONOMY` (default: the Product Opener checkout, `taxonomies/food/ingredients.txt`).
The foodDB test sets and their results are git-ignored (licence, see `fooddb-licence.md`); the tables below contain only aggregate statistics.

# Detailed tables

## fr-2026-specified: environmental impact

AGRIBALYSE 3.2, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).

### fr-2026-specified: EF 3.1 single score, total (farm to consumption) (mPt/kg)

**B, impact-weighted share error** (mPt/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1284 products with 3906 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.068 [0.062, 0.075] | 0.031 | 0.177 | (baseline) |
| CVXPY Pass 1 only | 0.055 [0.050, 0.061] | 0.023 | 0.140 | -0.013 [-0.017, -0.009] |
| GLOP | 0.059 [0.053, 0.066] | 0.021 | 0.143 | -0.009 [-0.015, -0.003] |
| CVXPY (Pass 1 + 2) | 0.051 [0.046, 0.056] | 0.020 | 0.122 | -0.017 [-0.023, -0.012] |
| CVXPY prior 0.1 (PR #187) | 0.046 [0.041, 0.051] | 0.019 | 0.107 | -0.022 [-0.027, -0.017] |

**Complete declared recipes** (all top level percents declared, or all but one): 154 products; 29 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **125 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 38.3 [34.1, 42.8] | 27.2 | 77.8 | (baseline) |
| CVXPY Pass 1 only | 23.9 [19.6, 28.2] | 16.7 | 62.1 | -14.4 [-19.1, -10.1] |
| GLOP | 22.7 [18.0, 27.5] | 11.9 | 60.1 | -15.6 [-21.4, -10.0] |
| CVXPY (Pass 1 + 2) | 22.4 [17.5, 27.8] | 11.2 | 55.1 | -15.9 [-22.7, -9.6] |
| CVXPY prior 0.1 (PR #187) | 20.1 [16.2, 24.1] | 12.5 | 50.8 | -18.3 [-22.9, -13.7] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.184 [0.163, 0.208] | (baseline) | -3.0 [-6.8, +0.8] | 32.0% | 83.2% | 4.0% | 0.8% |
| CVXPY Pass 1 only | 0.105 [0.082, 0.129] | -0.080 [-0.104, -0.056] | +3.5 [+0.4, +6.9] | 59.2% | 86.4% | 3.2% | 0.0% |
| GLOP | 0.221 [0.094, 0.453] | +0.037 [-0.098, +0.273] | +0.2 [-3.5, +3.8] | 65.6% | 81.6% | 4.0% | 0.8% |
| CVXPY (Pass 1 + 2) | 0.103 [0.081, 0.128] | -0.081 [-0.114, -0.051] | +2.2 [-0.9, +5.7] | 62.4% | 89.6% | 4.0% | 0.0% |
| CVXPY prior 0.1 (PR #187) | 0.090 [0.071, 0.111] | -0.094 [-0.120, -0.068] | +3.2 [+0.5, +6.1] | 68.0% | 89.6% | 2.4% | 0.0% |

### fr-2026-specified: Climate change, agriculture stage (kg CO2 eq/kg)

**B, impact-weighted share error** (kg CO2 eq/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1284 products with 3906 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.383 [0.331, 0.438] | 0.110 | 0.926 | (baseline) |
| CVXPY Pass 1 only | 0.311 [0.269, 0.357] | 0.078 | 0.758 | -0.072 [-0.107, -0.046] |
| GLOP | 0.345 [0.289, 0.410] | 0.067 | 0.692 | -0.038 [-0.082, +0.003] |
| CVXPY (Pass 1 + 2) | 0.284 [0.245, 0.330] | 0.070 | 0.604 | -0.100 [-0.138, -0.066] |
| CVXPY prior 0.1 (PR #187) | 0.261 [0.222, 0.304] | 0.063 | 0.558 | -0.123 [-0.162, -0.089] |

**Complete declared recipes** (all top level percents declared, or all but one): 154 products; 29 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **125 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 45.8 [38.2, 54.7] | 28.4 | 94.3 | (baseline) |
| CVXPY Pass 1 only | 25.6 [20.9, 30.5] | 16.8 | 65.9 | -20.2 [-28.7, -12.6] |
| GLOP | 24.0 [19.5, 28.9] | 13.7 | 60.0 | -21.9 [-31.7, -13.5] |
| CVXPY (Pass 1 + 2) | 23.8 [18.6, 29.4] | 13.2 | 57.7 | -22.0 [-31.8, -13.0] |
| CVXPY prior 0.1 (PR #187) | 20.9 [17.1, 24.8] | 14.3 | 50.7 | -24.9 [-34.3, -16.9] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.234 [0.196, 0.275] | (baseline) | +5.8 [-2.0, +14.5] | 30.4% | 78.4% | 12.8% | 6.4% |
| CVXPY Pass 1 only | 0.123 [0.097, 0.153] | -0.110 [-0.150, -0.071] | +4.7 [+0.6, +9.2] | 59.2% | 84.8% | 4.8% | 1.6% |
| GLOP | 0.241 [0.110, 0.492] | +0.007 [-0.133, +0.244] | -0.6 [-4.5, +3.2] | 57.6% | 78.4% | 6.4% | 1.6% |
| CVXPY (Pass 1 + 2) | 0.124 [0.099, 0.151] | -0.110 [-0.157, -0.064] | +1.2 [-2.3, +5.1] | 60.0% | 84.0% | 5.6% | 0.0% |
| CVXPY prior 0.1 (PR #187) | 0.104 [0.083, 0.127] | -0.130 [-0.175, -0.088] | +3.1 [-0.1, +6.3] | 63.2% | 88.8% | 3.2% | 0.0% |

## en-2026-specified: environmental impact

AGRIBALYSE 3.2, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).

### en-2026-specified: EF 3.1 single score, total (farm to consumption) (mPt/kg)

**B, impact-weighted share error** (mPt/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1271 products with 3029 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.066 [0.059, 0.074] | 0.023 | 0.168 | (baseline) |
| CVXPY Pass 1 only | 0.057 [0.051, 0.064] | 0.020 | 0.145 | -0.009 [-0.012, -0.006] |
| GLOP | 0.058 [0.052, 0.065] | 0.021 | 0.146 | -0.008 [-0.014, -0.002] |
| CVXPY (Pass 1 + 2) | 0.055 [0.050, 0.062] | 0.019 | 0.135 | -0.011 [-0.016, -0.006] |
| CVXPY prior 0.1 (PR #187) | 0.052 [0.046, 0.058] | 0.017 | 0.123 | -0.014 [-0.019, -0.010] |

**Complete declared recipes** (all top level percents declared, or all but one): 113 products; 19 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **94 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 35.3 [31.0, 39.8] | 28.5 | 60.2 | (baseline) |
| CVXPY Pass 1 only | 25.7 [21.1, 30.8] | 17.5 | 53.9 | -9.6 [-14.2, -5.6] |
| GLOP | 29.2 [22.3, 36.9] | 19.7 | 67.0 | -6.1 [-13.3, +0.8] |
| CVXPY (Pass 1 + 2) | 28.8 [23.3, 34.5] | 22.0 | 63.7 | -6.5 [-13.4, +0.2] |
| CVXPY prior 0.1 (PR #187) | 25.1 [20.5, 29.9] | 18.4 | 55.9 | -10.2 [-15.8, -5.0] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.162 [0.136, 0.190] | (baseline) | -2.7 [-6.6, +1.4] | 42.6% | 84.0% | 7.4% | 1.1% |
| CVXPY Pass 1 only | 0.104 [0.081, 0.129] | -0.058 [-0.080, -0.037] | +0.5 [-2.6, +3.8] | 62.8% | 88.3% | 4.3% | 0.0% |
| GLOP | 0.263 [0.090, 0.592] | +0.100 [-0.072, +0.405] | -1.0 [-6.2, +4.8] | 69.1% | 85.1% | 7.4% | 3.2% |
| CVXPY (Pass 1 + 2) | 0.116 [0.088, 0.146] | -0.046 [-0.075, -0.015] | +0.1 [-3.5, +3.9] | 63.8% | 85.1% | 6.4% | 0.0% |
| CVXPY prior 0.1 (PR #187) | 0.105 [0.077, 0.133] | -0.057 [-0.085, -0.029] | -1.0 [-4.4, +2.4] | 68.1% | 88.3% | 5.3% | 0.0% |

### en-2026-specified: Climate change, agriculture stage (kg CO2 eq/kg)

**B, impact-weighted share error** (kg CO2 eq/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1271 products with 3029 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.428 [0.366, 0.498] | 0.082 | 0.964 | (baseline) |
| CVXPY Pass 1 only | 0.360 [0.302, 0.421] | 0.067 | 0.823 | -0.068 [-0.097, -0.044] |
| GLOP | 0.360 [0.309, 0.419] | 0.065 | 0.855 | -0.068 [-0.124, -0.016] |
| CVXPY (Pass 1 + 2) | 0.332 [0.282, 0.386] | 0.068 | 0.767 | -0.096 [-0.141, -0.058] |
| CVXPY prior 0.1 (PR #187) | 0.319 [0.269, 0.375] | 0.058 | 0.710 | -0.109 [-0.147, -0.074] |

**Complete declared recipes** (all top level percents declared, or all but one): 113 products; 19 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **94 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 40.9 [33.4, 49.9] | 28.7 | 66.0 | (baseline) |
| CVXPY Pass 1 only | 26.3 [21.4, 31.6] | 18.9 | 58.0 | -14.6 [-24.1, -7.0] |
| GLOP | 30.2 [22.7, 38.7] | 20.5 | 66.5 | -10.7 [-21.1, +0.3] |
| CVXPY (Pass 1 + 2) | 29.3 [23.5, 35.2] | 20.7 | 77.2 | -11.6 [-22.4, -2.5] |
| CVXPY prior 0.1 (PR #187) | 25.7 [20.4, 31.1] | 15.0 | 61.4 | -15.2 [-25.6, -6.5] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.216 [0.172, 0.265] | (baseline) | +3.4 [-4.6, +12.6] | 37.2% | 78.7% | 13.8% | 6.4% |
| CVXPY Pass 1 only | 0.133 [0.101, 0.168] | -0.083 [-0.126, -0.047] | +1.1 [-3.4, +5.8] | 58.5% | 84.0% | 7.4% | 2.1% |
| GLOP | 0.295 [0.121, 0.613] | +0.079 [-0.108, +0.407] | -1.9 [-8.4, +6.4] | 58.5% | 83.0% | 11.7% | 3.2% |
| CVXPY (Pass 1 + 2) | 0.153 [0.118, 0.191] | -0.064 [-0.116, -0.015] | +0.1 [-4.5, +4.9] | 52.1% | 78.7% | 9.6% | 2.1% |
| CVXPY prior 0.1 (PR #187) | 0.137 [0.104, 0.174] | -0.079 [-0.128, -0.035] | -1.1 [-5.6, +4.0] | 61.7% | 80.9% | 7.4% | 2.1% |

## fr-2026-mostly-specified: environmental impact

AGRIBALYSE 3.2, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).

### fr-2026-mostly-specified: EF 3.1 single score, total (farm to consumption) (mPt/kg)

**B, impact-weighted share error** (mPt/kg): sum over the declared percents of |estimated − declared share| × impact factor. 928 products with 3453 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.111 [0.101, 0.121] | 0.065 | 0.243 | (baseline) |
| CVXPY Pass 1 only | 0.095 [0.086, 0.105] | 0.045 | 0.234 | -0.015 [-0.021, -0.010] |
| GLOP | 0.095 [0.086, 0.107] | 0.043 | 0.238 | -0.015 [-0.025, -0.006] |
| CVXPY (Pass 1 + 2) | 0.088 [0.079, 0.099] | 0.039 | 0.214 | -0.022 [-0.031, -0.014] |
| CVXPY prior 0.1 (PR #187) | 0.083 [0.075, 0.093] | 0.039 | 0.198 | -0.027 [-0.034, -0.021] |

**Complete declared recipes** (all top level percents declared, or all but one): 909 products; 177 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **732 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 37.3 [35.3, 39.2] | 30.0 | 70.6 | (baseline) |
| CVXPY Pass 1 only | 33.0 [30.0, 36.4] | 26.6 | 64.1 | -4.3 [-6.7, -1.1] |
| GLOP | 31.0 [28.9, 33.4] | 24.3 | 70.8 | -6.2 [-8.8, -3.6] |
| CVXPY (Pass 1 + 2) | 30.8 [27.8, 34.2] | 22.7 | 66.2 | -6.5 [-9.8, -2.8] |
| CVXPY prior 0.1 (PR #187) | 28.5 [26.0, 32.0] | 21.3 | 58.6 | -8.7 [-11.3, -5.2] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.168 [0.158, 0.178] | (baseline) | +1.5 [-0.3, +3.5] | 42.1% | 79.6% | 5.5% | 0.7% |
| CVXPY Pass 1 only | 0.136 [0.123, 0.149] | -0.033 [-0.043, -0.022] | +3.9 [+1.5, +7.4] | 52.0% | 84.3% | 4.8% | 1.4% |
| GLOP | 0.285 [0.195, 0.385] | +0.117 [+0.029, +0.213] | -1.5 [-3.4, +0.3] | 56.7% | 80.1% | 9.7% | 3.3% |
| CVXPY (Pass 1 + 2) | 0.138 [0.123, 0.154] | -0.030 [-0.046, -0.014] | +2.7 [+0.1, +5.9] | 60.4% | 84.2% | 7.2% | 2.3% |
| CVXPY prior 0.1 (PR #187) | 0.117 [0.105, 0.130] | -0.051 [-0.062, -0.039] | +2.5 [+0.1, +5.7] | 62.8% | 88.4% | 4.0% | 1.1% |

### fr-2026-mostly-specified: Climate change, agriculture stage (kg CO2 eq/kg)

**B, impact-weighted share error** (kg CO2 eq/kg): sum over the declared percents of |estimated − declared share| × impact factor. 928 products with 3453 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.587 [0.506, 0.681] | 0.222 | 1.226 | (baseline) |
| CVXPY Pass 1 only | 0.504 [0.430, 0.587] | 0.155 | 1.152 | -0.084 [-0.116, -0.056] |
| GLOP | 0.492 [0.417, 0.580] | 0.131 | 1.133 | -0.096 [-0.164, -0.026] |
| CVXPY (Pass 1 + 2) | 0.469 [0.399, 0.548] | 0.124 | 1.070 | -0.119 [-0.180, -0.056] |
| CVXPY prior 0.1 (PR #187) | 0.444 [0.372, 0.526] | 0.127 | 0.997 | -0.143 [-0.191, -0.094] |

**Complete declared recipes** (all top level percents declared, or all but one): 908 products; 177 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **731 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 41.4 [38.8, 44.2] | 30.0 | 79.0 | (baseline) |
| CVXPY Pass 1 only | 33.3 [31.1, 35.7] | 26.3 | 68.2 | -8.1 [-11.0, -5.4] |
| GLOP | 32.1 [29.6, 34.4] | 24.8 | 72.1 | -9.3 [-12.6, -6.0] |
| CVXPY (Pass 1 + 2) | 30.5 [28.2, 32.9] | 22.7 | 64.0 | -11.0 [-14.4, -7.6] |
| CVXPY prior 0.1 (PR #187) | 28.3 [26.3, 30.3] | 20.9 | 61.9 | -13.1 [-16.0, -10.4] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.211 [0.196, 0.226] | (baseline) | +5.7 [+3.0, +8.4] | 35.8% | 74.7% | 13.1% | 4.0% |
| CVXPY Pass 1 only | 0.163 [0.150, 0.177] | -0.047 [-0.063, -0.032] | +3.4 [+1.3, +5.5] | 45.8% | 79.6% | 8.6% | 2.2% |
| GLOP | 0.316 [0.227, 0.417] | +0.105 [+0.016, +0.209] | -2.0 [-4.1, +0.1] | 51.6% | 74.6% | 12.2% | 4.7% |
| CVXPY (Pass 1 + 2) | 0.166 [0.149, 0.184] | -0.045 [-0.066, -0.025] | +0.6 [-1.5, +2.7] | 51.7% | 79.5% | 9.0% | 3.1% |
| CVXPY prior 0.1 (PR #187) | 0.143 [0.131, 0.157] | -0.068 [-0.083, -0.051] | +0.9 [-0.6, +2.8] | 54.2% | 84.5% | 7.4% | 1.5% |

## en-2026-mostly-specified: environmental impact

AGRIBALYSE 3.2, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).

### en-2026-mostly-specified: EF 3.1 single score, total (farm to consumption) (mPt/kg)

**B, impact-weighted share error** (mPt/kg): sum over the declared percents of |estimated − declared share| × impact factor. 436 products with 1629 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.121 [0.107, 0.137] | 0.075 | 0.267 | (baseline) |
| CVXPY Pass 1 only | 0.113 [0.099, 0.130] | 0.061 | 0.272 | -0.008 [-0.014, -0.003] |
| GLOP | 0.123 [0.108, 0.139] | 0.056 | 0.351 | +0.002 [-0.013, +0.015] |
| CVXPY (Pass 1 + 2) | 0.104 [0.090, 0.120] | 0.052 | 0.233 | -0.017 [-0.027, -0.008] |
| CVXPY prior 0.1 (PR #187) | 0.100 [0.086, 0.116] | 0.052 | 0.220 | -0.022 [-0.030, -0.014] |

**Complete declared recipes** (all top level percents declared, or all but one): 429 products; 66 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **363 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 37.7 [35.3, 40.4] | 32.9 | 72.4 | (baseline) |
| CVXPY Pass 1 only | 33.9 [31.4, 36.3] | 32.0 | 64.3 | -3.8 [-5.5, -2.2] |
| GLOP | 34.7 [31.5, 37.9] | 26.7 | 79.7 | -3.1 [-6.9, +0.7] |
| CVXPY (Pass 1 + 2) | 31.8 [28.9, 35.1] | 26.9 | 65.7 | -5.9 [-9.1, -2.7] |
| CVXPY prior 0.1 (PR #187) | 30.8 [28.2, 33.4] | 26.5 | 57.0 | -6.9 [-9.5, -4.4] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.161 [0.146, 0.176] | (baseline) | +2.1 [-0.1, +4.5] | 44.1% | 79.9% | 6.3% | 0.6% |
| CVXPY Pass 1 only | 0.135 [0.123, 0.149] | -0.026 [-0.035, -0.016] | +1.7 [-0.3, +3.8] | 52.6% | 82.6% | 4.4% | 0.3% |
| GLOP | 0.768 [0.498, 1.096] | +0.607 [+0.333, +0.943] | -5.7 [-8.7, -2.9] | 57.0% | 81.5% | 11.0% | 5.8% |
| CVXPY (Pass 1 + 2) | 0.128 [0.113, 0.145] | -0.033 [-0.050, -0.015] | +0.6 [-1.8, +3.0] | 59.2% | 87.1% | 6.1% | 0.8% |
| CVXPY prior 0.1 (PR #187) | 0.124 [0.109, 0.140] | -0.037 [-0.050, -0.023] | +1.6 [-0.5, +4.0] | 57.3% | 86.8% | 4.4% | 0.8% |

### en-2026-mostly-specified: Climate change, agriculture stage (kg CO2 eq/kg)

**B, impact-weighted share error** (kg CO2 eq/kg): sum over the declared percents of |estimated − declared share| × impact factor. 436 products with 1629 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.799 [0.659, 0.951] | 0.271 | 1.967 | (baseline) |
| CVXPY Pass 1 only | 0.723 [0.594, 0.874] | 0.232 | 1.872 | -0.077 [-0.124, -0.037] |
| GLOP | 0.738 [0.613, 0.888] | 0.230 | 1.736 | -0.061 [-0.166, +0.045] |
| CVXPY (Pass 1 + 2) | 0.678 [0.539, 0.837] | 0.195 | 1.397 | -0.122 [-0.200, -0.045] |
| CVXPY prior 0.1 (PR #187) | 0.642 [0.510, 0.796] | 0.194 | 1.309 | -0.157 [-0.232, -0.086] |

**Complete declared recipes** (all top level percents declared, or all but one): 428 products; 65 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **363 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 40.8 [37.5, 44.8] | 33.1 | 75.3 | (baseline) |
| CVXPY Pass 1 only | 34.4 [31.8, 36.9] | 31.5 | 63.9 | -6.5 [-9.6, -3.8] |
| GLOP | 35.4 [31.8, 39.0] | 26.6 | 80.3 | -5.5 [-10.5, -0.7] |
| CVXPY (Pass 1 + 2) | 32.1 [29.1, 35.2] | 24.5 | 69.1 | -8.8 [-13.0, -4.7] |
| CVXPY prior 0.1 (PR #187) | 31.1 [28.5, 34.1] | 26.3 | 62.5 | -9.7 [-13.1, -6.3] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.208 [0.186, 0.231] | (baseline) | +5.2 [+1.6, +9.3] | 38.8% | 76.3% | 13.2% | 4.4% |
| CVXPY Pass 1 only | 0.167 [0.151, 0.184] | -0.040 [-0.056, -0.026] | +2.3 [-0.3, +5.0] | 43.5% | 77.1% | 9.9% | 1.1% |
| GLOP | 0.804 [0.517, 1.120] | +0.597 [+0.316, +0.914] | -5.9 [-9.4, -2.3] | 50.4% | 74.4% | 14.3% | 8.5% |
| CVXPY (Pass 1 + 2) | 0.158 [0.140, 0.177] | -0.050 [-0.074, -0.028] | +0.3 [-2.5, +3.2] | 49.3% | 82.1% | 9.1% | 3.0% |
| CVXPY prior 0.1 (PR #187) | 0.154 [0.137, 0.172] | -0.053 [-0.073, -0.035] | +1.4 [-1.2, +4.3] | 48.5% | 81.0% | 7.4% | 1.7% |

## other-2026-mostly-specified: environmental impact

AGRIBALYSE 3.2, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).

### other-2026-mostly-specified: EF 3.1 single score, total (farm to consumption) (mPt/kg)

**B, impact-weighted share error** (mPt/kg): sum over the declared percents of |estimated − declared share| × impact factor. 905 products with 3630 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.129 [0.118, 0.142] | 0.069 | 0.327 | (baseline) |
| CVXPY Pass 1 only | 0.124 [0.113, 0.136] | 0.060 | 0.326 | -0.005 [-0.011, -0.000] |
| GLOP | 0.115 [0.103, 0.127] | 0.052 | 0.291 | -0.015 [-0.025, -0.005] |
| CVXPY (Pass 1 + 2) | 0.117 [0.104, 0.130] | 0.053 | 0.292 | -0.013 [-0.023, -0.003] |
| CVXPY prior 0.1 (PR #187) | 0.109 [0.098, 0.121] | 0.049 | 0.292 | -0.020 [-0.028, -0.012] |

**Complete declared recipes** (all top level percents declared, or all but one): 894 products; 201 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **693 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 35.0 [33.2, 36.8] | 30.7 | 64.7 | (baseline) |
| CVXPY Pass 1 only | 31.4 [29.7, 33.1] | 28.6 | 59.6 | -3.6 [-5.0, -2.2] |
| GLOP | 29.9 [27.9, 32.1] | 22.8 | 67.4 | -5.0 [-7.5, -2.5] |
| CVXPY (Pass 1 + 2) | 29.4 [27.5, 31.3] | 23.4 | 64.0 | -5.6 [-8.1, -3.2] |
| CVXPY prior 0.1 (PR #187) | 26.9 [25.2, 28.7] | 22.3 | 58.0 | -8.0 [-9.9, -6.2] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.144 [0.133, 0.155] | (baseline) | +1.1 [-0.5, +2.7] | 49.4% | 83.1% | 5.3% | 0.7% |
| CVXPY Pass 1 only | 0.123 [0.113, 0.133] | -0.021 [-0.028, -0.013] | +1.0 [-0.5, +2.4] | 57.6% | 87.0% | 3.6% | 0.4% |
| GLOP | 0.230 [0.151, 0.319] | +0.087 [+0.009, +0.182] | -1.7 [-3.3, -0.0] | 62.2% | 82.5% | 7.5% | 2.7% |
| CVXPY (Pass 1 + 2) | 0.126 [0.113, 0.138] | -0.018 [-0.032, -0.005] | +0.2 [-1.2, +1.7] | 61.5% | 85.9% | 5.1% | 2.3% |
| CVXPY prior 0.1 (PR #187) | 0.107 [0.097, 0.117] | -0.037 [-0.047, -0.026] | +0.9 [-0.4, +2.3] | 64.8% | 89.3% | 3.6% | 0.4% |

### other-2026-mostly-specified: Climate change, agriculture stage (kg CO2 eq/kg)

**B, impact-weighted share error** (kg CO2 eq/kg): sum over the declared percents of |estimated − declared share| × impact factor. 905 products with 3630 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.898 [0.792, 1.011] | 0.280 | 2.322 | (baseline) |
| CVXPY Pass 1 only | 0.848 [0.747, 0.956] | 0.248 | 2.377 | -0.050 [-0.098, -0.008] |
| GLOP | 0.767 [0.660, 0.883] | 0.209 | 2.020 | -0.131 [-0.235, -0.035] |
| CVXPY (Pass 1 + 2) | 0.796 [0.681, 0.924] | 0.199 | 1.966 | -0.102 [-0.190, -0.009] |
| CVXPY prior 0.1 (PR #187) | 0.745 [0.649, 0.850] | 0.204 | 1.826 | -0.153 [-0.224, -0.087] |

**Complete declared recipes** (all top level percents declared, or all but one): 893 products; 200 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **693 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 38.1 [35.7, 40.8] | 30.0 | 70.9 | (baseline) |
| CVXPY Pass 1 only | 33.6 [31.3, 36.3] | 28.8 | 63.3 | -4.5 [-6.8, -1.9] |
| GLOP | 31.6 [29.1, 34.4] | 22.0 | 69.8 | -6.5 [-9.8, -3.3] |
| CVXPY (Pass 1 + 2) | 31.2 [28.6, 34.2] | 23.5 | 66.4 | -6.9 [-10.2, -3.6] |
| CVXPY prior 0.1 (PR #187) | 29.0 [26.4, 31.9] | 22.3 | 61.8 | -9.1 [-11.9, -6.1] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.188 [0.174, 0.203] | (baseline) | +4.7 [+2.2, +7.4] | 41.1% | 76.0% | 11.4% | 2.5% |
| CVXPY Pass 1 only | 0.159 [0.146, 0.172] | -0.030 [-0.041, -0.018] | +3.4 [+1.3, +6.3] | 48.9% | 79.4% | 8.5% | 1.3% |
| GLOP | 0.264 [0.187, 0.358] | +0.076 [-0.003, +0.173] | -1.1 [-3.5, +1.3] | 56.4% | 77.5% | 11.0% | 5.2% |
| CVXPY (Pass 1 + 2) | 0.152 [0.137, 0.168] | -0.036 [-0.054, -0.019] | +1.8 [-0.7, +4.8] | 56.0% | 81.2% | 7.8% | 3.5% |
| CVXPY prior 0.1 (PR #187) | 0.138 [0.126, 0.152] | -0.050 [-0.064, -0.036] | +2.9 [+0.6, +5.7] | 56.3% | 83.4% | 6.1% | 1.4% |


## uk-fooddb-2019-all-but-one-specified: environmental impact

AGRIBALYSE 3.2, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).

### uk-fooddb-2019-all-but-one-specified: EF 3.1 single score, total (farm to consumption) (mPt/kg)

**B, impact-weighted share error** (mPt/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1230 products with 3570 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.080 [0.074, 0.085] | 0.046 | 0.194 | (baseline) |
| CVXPY Pass 1 only | 0.070 [0.065, 0.076] | 0.037 | 0.183 | -0.009 [-0.012, -0.007] |
| CVXPY (Pass 1 + 2) | 0.072 [0.067, 0.078] | 0.037 | 0.198 | -0.007 [-0.011, -0.003] |
| CVXPY prior 0.1 (PR #187) | 0.067 [0.061, 0.072] | 0.033 | 0.181 | -0.013 [-0.016, -0.009] |

**Complete declared recipes** (all top level percents declared, or all but one): 1204 products; 306 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **898 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 41.7 [38.7, 45.2] | 33.2 | 75.3 | (baseline) |
| CVXPY Pass 1 only | 33.6 [30.7, 36.8] | 25.2 | 69.2 | -8.1 [-10.4, -6.1] |
| CVXPY (Pass 1 + 2) | 35.9 [32.9, 39.5] | 24.6 | 81.4 | -5.7 [-8.5, -3.2] |
| CVXPY prior 0.1 (PR #187) | 32.3 [29.1, 35.7] | 23.5 | 66.6 | -9.4 [-11.9, -7.3] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.177 [0.164, 0.190] | (baseline) | +3.2 [+0.4, +6.6] | 42.8% | 83.6% | 7.8% | 2.6% |
| CVXPY Pass 1 only | 0.132 [0.120, 0.144] | -0.045 [-0.054, -0.036] | +4.4 [+2.1, +7.2] | 58.8% | 85.4% | 6.6% | 2.6% |
| CVXPY (Pass 1 + 2) | 0.149 [0.134, 0.166] | -0.028 [-0.042, -0.015] | +1.7 [-0.6, +4.6] | 60.7% | 82.9% | 9.0% | 3.6% |
| CVXPY prior 0.1 (PR #187) | 0.129 [0.115, 0.142] | -0.048 [-0.059, -0.038] | +3.0 [+0.6, +5.6] | 63.3% | 86.3% | 6.8% | 2.7% |

### uk-fooddb-2019-all-but-one-specified: Climate change, agriculture stage (kg CO2 eq/kg)

**B, impact-weighted share error** (kg CO2 eq/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1230 products with 3570 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.434 [0.379, 0.491] | 0.141 | 0.919 | (baseline) |
| CVXPY Pass 1 only | 0.377 [0.326, 0.433] | 0.104 | 0.833 | -0.057 [-0.075, -0.041] |
| CVXPY (Pass 1 + 2) | 0.377 [0.328, 0.428] | 0.096 | 0.931 | -0.057 [-0.088, -0.027] |
| CVXPY prior 0.1 (PR #187) | 0.359 [0.310, 0.411] | 0.090 | 0.847 | -0.075 [-0.102, -0.049] |

**Complete declared recipes** (all top level percents declared, or all but one): 1202 products; 304 excluded because ingredients with an impact factor make up < 75% of the declared mass (for at least one model); **898 eligible**.

B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.

| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 46.2 [42.5, 50.5] | 33.0 | 85.8 | (baseline) |
| CVXPY Pass 1 only | 35.1 [32.2, 38.6] | 24.2 | 74.8 | -11.1 [-14.3, -8.3] |
| CVXPY (Pass 1 + 2) | 36.2 [33.1, 39.8] | 23.2 | 80.9 | -9.9 [-13.2, -6.8] |
| CVXPY prior 0.1 (PR #187) | 33.3 [30.3, 36.7] | 22.6 | 72.6 | -12.9 [-16.0, -10.2] |

A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.

| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |
|---|---|---|---|---|---|---|---|
| Ordering only (Product Opener) | 0.219 [0.203, 0.236] | (baseline) | +8.2 [+4.5, +12.4] | 34.9% | 77.5% | 11.7% | 4.7% |
| CVXPY Pass 1 only | 0.160 [0.146, 0.176] | -0.059 [-0.073, -0.046] | +5.8 [+3.0, +8.9] | 53.3% | 81.3% | 8.9% | 3.3% |
| CVXPY (Pass 1 + 2) | 0.171 [0.153, 0.189] | -0.048 [-0.065, -0.031] | +0.2 [-2.5, +3.3] | 54.7% | 82.0% | 10.2% | 4.2% |
| CVXPY prior 0.1 (PR #187) | 0.156 [0.140, 0.171] | -0.064 [-0.078, -0.050] | +2.7 [+0.1, +5.9] | 56.3% | 83.6% | 8.7% | 2.8% |

## uk-fooddb-2019-specified: environmental impact

AGRIBALYSE 3.2, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).

### uk-fooddb-2019-specified: EF 3.1 single score, total (farm to consumption) (mPt/kg)

**B, impact-weighted share error** (mPt/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1495 products with 2584 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.098 [0.090, 0.106] | 0.033 | 0.263 | (baseline) |
| CVXPY Pass 1 only | 0.092 [0.085, 0.100] | 0.029 | 0.253 | -0.006 [-0.009, -0.003] |
| CVXPY (Pass 1 + 2) | 0.081 [0.075, 0.088] | 0.024 | 0.212 | -0.017 [-0.022, -0.012] |
| CVXPY prior 0.1 (PR #187) | 0.082 [0.075, 0.089] | 0.024 | 0.216 | -0.016 [-0.020, -0.012] |

### uk-fooddb-2019-specified: Climate change, agriculture stage (kg CO2 eq/kg)

**B, impact-weighted share error** (kg CO2 eq/kg): sum over the declared percents of |estimated − declared share| × impact factor. 1495 products with 2584 declared percents. Difference vs. baseline: paired (negative = better than baseline).

| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |
|---|---|---|---|---|
| Ordering only (Product Opener) | 0.694 [0.620, 0.771] | 0.140 | 1.800 | (baseline) |
| CVXPY Pass 1 only | 0.648 [0.578, 0.725] | 0.121 | 1.511 | -0.046 [-0.068, -0.024] |
| CVXPY (Pass 1 + 2) | 0.587 [0.524, 0.656] | 0.096 | 1.367 | -0.107 [-0.143, -0.074] |
| CVXPY prior 0.1 (PR #187) | 0.592 [0.527, 0.661] | 0.099 | 1.372 | -0.102 [-0.134, -0.073] |


