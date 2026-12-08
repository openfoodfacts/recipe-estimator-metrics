# other-2026-mostly-specified

Products with an ingredients list in other languages than French and English, with a specified percent for at least 90% of the top level ingredients (almost complete recipes)

Generated on 2026-12-07 from `candidates-20261005.jsonl.gz` with:

```
./scripts/build_test_set.py --preset other-2026-mostly-specified --candidates candidates/candidates-20261005.jsonl.gz
```

## Selection criteria

- ingredients_lc: ['de', 'es', 'it', 'nl', 'pl', 'pt', 'cs', 'sv', 'da', 'fi', 'nb', 'hu', 'ro', 'bg', 'hr', 'sk', 'sl', 'el', 'lt', 'lv', 'et']
- max_products: 1000
- per_category_max: 20
- min_specified_percent_n: 1
- max_unknown_ingredients_ratio: 0.2
- min_specified_coverage: 0.9

## Selection statistics

- candidates: 350315
- rejected: ingredients_lc: 225281
- rejected: incomplete_nutrition: 30153
- rejected: not_enough_specified_percents: 9497
- rejected: not_enough_specified_coverage: 79827
- rejected: single_ingredient: 2183
- rejected: too_many_unknown_ingredients: 857
- matching the criteria: 2517
- after limiting products per category: 2385
- rejected: inconsistent specified percents: 60
- rejected: single top level ingredient after parsing: 14
- rejected: not enough specified coverage after parsing: 34
- rejected: no specified percent after parsing: 2
- saved: 1000
- inconsistent: is greater than previous: 24
- inconsistent: minimum sum of percents: 58

## Products

- number of products: 1000
- ingredients languages: {'de': 501, 'es': 136, 'it': 111, 'pl': 69, 'nl': 54, 'pt': 30, 'sv': 28, 'bg': 21, 'cs': 9, 'nb': 9, 'da': 9, 'fi': 8, 'hu': 7, 'hr': 5, 'ro': 2, 'el': 1}
- number of ingredients with specified percent (5 = 5 or more): {2: 321, 3: 212, 4: 145, 5: 322}
- products with specified quantities for 100 g of product: 0

### Category groups

- meals: 133
- beverages: 65
- plant-based milks: 55
- fishes and seafood: 44
- spreads: 43
- breakfast cereals: 35
- dried fruits and vegetables: 32
- yogurts and dairy desserts: 27
- crisps: 25
- biscuits and cakes: 23
- processed meats: 22
- chocolates: 19
- sauces: 19
- cheeses: 14
- breads: 13
- fats: 8
- soups: 8
- jams: 8

### Most frequent categories

- en:mixed-dried-fruits: 5
- en:mixed-nuts-and-dried-fruits: 4
- en:mueslis: 3
- en:frozen-vegetables: 3
- en:frozen-potato-fries: 3
- en:microwave-meals: 3
- en:roasted-pistachios: 3
- en:raviolis: 3
- en:corn-chips: 2
- en:nuts: 2
- en:puffed-corn-cakes: 2
- en:puffed-rice-cakes: 2
- none: 2
- en:salted-butters: 2
- en:pflanzliche-lebensmittel-und-getranke: 2
- en:extruded-cereals: 2
- en:shelled-nuts: 2
- en:spanish-omelettes: 2
- en:tortelloni: 2
- en:puffed-rice-cakes-with-milk-chocolate: 2
- en:nut-butters: 2
- en:crunchy-peanut-butters: 2
- en:puffed-rice-cakes-with-black-chocolate: 2
- en:tinned-mackerels: 2
- en:fruit-mousses: 2
- en:compotes: 2
- en:mueslis-with-chocolate: 2
- en:peanut-butters: 2
- en:puffed-lentil-cakes: 2
- en:potato-crisps: 2
