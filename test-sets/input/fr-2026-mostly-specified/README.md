# fr-2026-mostly-specified

Products sold in France with an ingredients list in French, with a specified percent for at least 90% of the top level ingredients (almost complete recipes)

Generated on 2026-12-07 from `candidates-20261005.jsonl.gz` with:

```
./scripts/build_test_set.py --preset fr-2026-mostly-specified --candidates candidates/candidates-20261005.jsonl.gz
```

## Selection criteria

- ingredients_lc: ['fr']
- countries: ['en:france']
- max_products: 1000
- per_category_max: 20
- min_specified_percent_n: 1
- max_unknown_ingredients_ratio: 0.2
- min_specified_coverage: 0.9

## Selection statistics

- candidates: 350315
- rejected: ingredients_lc: 223491
- rejected: not_enough_specified_coverage: 72390
- rejected: single_ingredient: 3063
- rejected: not_enough_specified_percents: 9363
- rejected: incomplete_nutrition: 20162
- rejected: too_many_unknown_ingredients: 820
- rejected: countries: 18207
- matching the criteria: 2819
- after limiting products per category: 2260
- rejected: inconsistent specified percents: 43
- rejected: no specified percent after parsing: 4
- rejected: single top level ingredient after parsing: 7
- rejected: not enough specified coverage after parsing: 19
- saved: 1000
- inconsistent: is greater than previous: 22
- inconsistent: minimum sum of percents: 39
- inconsistent: percent <= 0: 1

## Products

- number of products: 1000
- ingredients languages: {'fr': 1000}
- number of ingredients with specified percent (5 = 5 or more): {2: 360, 3: 235, 4: 157, 5: 248}
- products with specified quantities for 100 g of product: 5

### Category groups

- meals: 118
- fishes and seafood: 93
- spreads: 70
- beverages: 66
- plant-based milks: 56
- dried fruits and vegetables: 28
- crisps: 26
- yogurts and dairy desserts: 26
- jams: 23
- breakfast cereals: 20
- cheeses: 16
- fats: 11
- processed meats: 9
- sauces: 8
- breads: 8
- biscuits and cakes: 6
- soups: 4
- chocolates: 2

### Most frequent categories

- en:smoked-trouts: 2
- en:potato-crisps-in-sunflower-oil: 2
- en:smoked-salmons-from-farming: 2
- en:crunchy-peanut-butters: 2
- en:mueslis-with-fruits: 2
- en:salted-peanuts: 2
- en:puffed-corn-cakes: 2
- en:frozen-mixed-vegetables: 2
- none: 2
- en:frozen-potato-fries: 2
- en:groceries: 2
- en:salted-pistachios: 2
- en:herbal-teas: 2
- en:squeezed-multifruit-juices: 2
- en:smoked-salmons: 2
- en:mixed-nuts: 2
- en:frozen-french-fries-to-roast: 2
- en:nuts: 2
- en:frozen-vegetables: 2
- en:peanut-butters: 2
- en:quinoa: 2
- en:blend-of-rolled-cereal-flakes: 2
- en:extruded-crispbreads: 2
- en:smoked-atlantic-herring-fillet: 2
- en:farmer-s-crisps: 2
- en:potato-crisps: 2
- fr:Mélanges de noix: 2
- fr:Autres produits: 2
- en:honey-and-royal-jelly-mixtures: 2
- en:frozen-peppers: 2
