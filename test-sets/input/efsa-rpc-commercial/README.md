# efsa-rpc-commercial

1,634 complete recipes of commercial products from the EFSA Raw Primary Commodity (RPC) model 2 disaggregation table
(Annex B, Table B.5.1, CC BY 4.0, https://zenodo.org/records/19455832). It covers every food group: all commercial recipes are
kept, except prepared foods, recipes with fewer than 3 components, and recipes whose nutrients can't be computed (see below).

See docs/reference-recipes-evaluation.md for the evaluation of this source.

## Where the recipes come from, and why there are no label nutrients

- **How EFSA built the recipes:** Annex A (technical documentation) of RPC model 2, §2.4.2, describes this.
  - Commercial-product recipes are mostly built from package labels in the Mintel Global New Products Database (GNPD).
  - EFSA reads the ingredient order and the declared percents (QUID), then estimates the other shares.
  - The nutrient profile computed from the recipe with composition tables must match the label nutrients within about 5 %.
- **What Annex B contains:** Table B.5.1 has only these columns:
  - FoodEx2 base term, food name and facets;
  - component base term, name and facets;
  - termType, ACTION and Add_ingredient;
  - Percentage, Probability and Probabilitygroup;
  - Source(s), Reference(s) and two reference links.

  It has no nutrient column, and nothing records which shares were declared on the label.
- **What the references point to:** of the commercial recipes (Source(s) includes "Commercial product"), 2,737 cite Mintel GNPD
  in Reference(s), for example `Mintel GNPD, Maria Biscuits (ID = 10656888)`. About 30 cite retailer or manufacturer websites.
- **Why the label nutrients are missing:** GNPD is a subscription database. Its labels and nutrition facts are not redistributable, so
  EFSA publishes only the recipes and the GNPD product names and IDs. The IDs are not EANs, so the products can't be matched to
  Open Food Facts products to get real nutrition facts.

See docs/reference-recipes-evaluation.md, sections "How the recipes were derived" and "The nutrition facts problem", for more details.

## What this test set measures

The nutrients here are computed from each recipe with the CIQUAL 2025 profiles that the recipe estimator uses ("oracle"
nutrients). This is circular:
- With these exact nutrients, the test set measures how well the recipe can be identified from its nutrients, i.e. the solver's
  own error. It is not an accuracy benchmark on real labels.
- It favors pure nutrient fitting over prior knowledge. Read it as a diagnostic next to the real-label test sets.
- `efsa-rpc-commercial-noisy10` is the same set with ±10 % noise on each nutrient, which is closer to real labels.

## Fields

- `percent`: the recipe shares of the EFSA recipe, which the metrics treat as the reference.
  - They are expert estimates fitted to Mintel GNPD labels and nutrients, not measured recipes.
  - The ingredients text has no percents.
- `ingredients[].mapping` says how the EFSA component was matched to an OFF ingredient:
  - `curated`: the converter's curated mapping.
  - `name`: the name or a synonym in the taxonomy.
  - `name+source`: a generic component with its fruit or vegetable taken from the EFSA facet, for example "Dried vegetables"
    with garlic as source → `en:dried-garlic`.
  - `ciqual:<code>`: the FoodEx2 → CIQUAL table, then the taxonomy entry with that code.
  - `unknown`: no match. The ingredient keeps an id the taxonomy doesn't know, made from the EFSA name (for example
    `en:carrot-juice-concentrate`), like unrecognized ingredients of OFF products.
- Components that map to the same ingredient are merged, as on a label; `efsa_component` lists them all.
- `nutriments`: computed from the recipe (oracle). Each ingredient's profile comes from, in order:
  1. its CIQUAL code in the estimator's taxonomy, with fallback to parents (`ciqual_food_code_used`);
  2. the CIQUAL code of the FoodEx2 component in the FoodEx2 → Agribalyse table (`ciqual_food_code_from_foodex2`);
  3. for a specific ingredient unknown to the taxonomy, the profile of its generic version (`nutrient_profile_from`), for
     example fruit purée for banana purée.

  Ingredients of at most 2 % with no profile count as 0. Recipes with a larger ingredient that has no profile are left out.
  In cases 2 and 3, the estimator doesn't have the profile used for the nutrients, as with real products.
- `efsa_rpc`: the FoodEx2 code and facets, the food group, the source reference, and the nutrients from the recipe and from the
  matched CIQUAL composite food, when there is one.
- `categories_tags`: OFF categories mapped from the FoodEx2 food group, used for the category group results. Products of some
  small groups have no categories.

## How it was generated (2026-12-07)

- Converter: `scripts/efsa_rpc_to_test_set.py` (all food groups by default, `--target-groups-only` for the 16 groups of
  the first version).
- Name mapping (`--taxonomy`): the OFF static ingredients taxonomy of 2026-12-03.
  - This taxonomy, not the PR one, is used because the `ciqual:` mapping step matches the CIQUAL 2020 codes of the
    FoodEx2 → Agribalyse 3.2 table.
- CIQUAL codes for the nutrients (`--ciqual-taxonomy`): the same taxonomy with the `ciqual_*` properties of
  openfoodfacts-server PR #15785 at commit b1822ae (CIQUAL 2025 only). It was built with `scripts/overlay_taxonomy_ciqual.py`.
  - The overlay replaced the `ciqual_*` properties of 5,876 entries; 19 entries of the .txt were not matched.
  - All 1,092 codes in the result are CIQUAL 2025 codes.
- Profiles (`--ciqual`): `ciqual_ingredients.json` of recipe-estimator PR #187 (commit 99793ac).

```
./scripts/efsa_rpc_to_test_set.py --annex-b annexB.xlsx --agribalyse-matching agb.xlsx --decomposition decomp.xlsx \
    --taxonomy ingredients.static-20261203.json --ciqual-taxonomy ingredients.pr15785.json \
    --ciqual ciqual_ingredients.json --output test-sets/input/efsa-rpc-commercial --per-group 100000
./scripts/add_nutrient_noise.py test-sets/input/efsa-rpc-commercial test-sets/input/efsa-rpc-commercial-noisy10
```

What happened to the 2,766 commercial recipes (out of 5,754 recipes in all):

| Outcome | Recipes |
|---|---:|
| Written | 1,634 |
| Skipped: an ingredient above 2 % has no profile at all (whey powder, milk proteins, gluten, maltodextrin…) | 526 |
| Skipped: fewer than 3 components | 364 |
| Skipped: prepared food (process facet, e.g. cooked pasta) | 242 |

- 1,066 products have all their ingredients known to the taxonomy.
- 568 have at least one ingredient unknown to the taxonomy.

The products are spread across about 40 FoodEx2 groups; the largest are breakfast cereals, fermented milks, confectionery,
cheeses, fine bakery wares, hot drinks (tea and infusion blends) and condiments.

## Variant

`efsa-rpc-commercial-noisy10` has the same products. Each nutrient is multiplied by a uniform factor in [0.9, 1.1],
with seed 42, and rounded as on a label (`scripts/add_nutrient_noise.py`).

## First results (cvxpy, average error per product in pp, 1,609 products)

The error is the sum over the ingredients of |estimate − EFSA share|, from `total_difference` in `products_stats.csv`.
Both servers used the same taxonomy and CIQUAL assets.

| Subset | Products | `main` exact | PR #187 exact | `main` ±10 % | PR #187 ±10 % |
|---|---:|---:|---:|---:|---:|
| All | 1,609 | **14.76** | 23.60 | **20.79** | 24.51 |
| All ingredients known | 1,052 | **8.71** | 18.25 | **16.19** | 19.47 |
| With unknown ingredients | 557 | **26.18** | 33.69 | **29.47** | 34.01 |

- `main` is recipe-estimator cdb1438, PR #187 is 99793ac.
- 25 products were skipped by the metrics for "inconsistent specified percents", caused by the rounding of sub-ingredients.
- With exact nutrients, the largest errors of `main` are on hot drinks (38.4, mostly tea and herbal infusion blends with
  almost no nutrients), juices and nectars (26.9), and milk and cream (23.8).
