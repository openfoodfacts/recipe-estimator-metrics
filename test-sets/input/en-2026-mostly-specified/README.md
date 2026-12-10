# en-2026-mostly-specified

Products sold in English speaking countries with an ingredients list in English, with a specified percent for at least 90% of the top level ingredients (almost complete recipes)

Generated on 2026-12-07 from `candidates-20261005.jsonl.gz` with:

```
./scripts/build_test_set.py --preset en-2026-mostly-specified --candidates candidates/candidates-20261005.jsonl.gz
```

## Selection criteria

- ingredients_lc: ['en']
- countries: ['en:united-kingdom', 'en:ireland', 'en:united-states', 'en:canada', 'en:australia', 'en:new-zealand']
- max_products: 1000
- per_category_max: 20
- min_specified_percent_n: 1
- max_unknown_ingredients_ratio: 0.2
- min_specified_coverage: 0.9

## Selection statistics

- candidates: 350315
- rejected: incomplete_nutrition: 18427
- rejected: ingredients_lc: 269543
- rejected: not_enough_specified_coverage: 26896
- rejected: single_ingredient: 1406
- rejected: countries: 26484
- rejected: not_enough_specified_percents: 6783
- rejected: too_many_unknown_ingredients: 179
- matching the criteria: 597
- after limiting products per category: 558
- rejected: not enough specified coverage after parsing: 45
- rejected: inconsistent specified percents: 34
- rejected: single top level ingredient after parsing: 5
- rejected: no specified percent after parsing: 1
- saved: 473
- inconsistent: minimum sum of percents: 33
- inconsistent: is greater than previous: 18
- inconsistent: percent <= 0: 2

## Products

- number of products: 473
- ingredients languages: {'en': 473}
- number of ingredients with specified percent (5 = 5 or more): {2: 171, 3: 104, 4: 72, 5: 126}
- products with specified quantities for 100 g of product: 0

### Category groups

- meals: 46
- fats: 27
- breakfast cereals: 20
- beverages: 19
- plant-based milks: 16
- dried fruits and vegetables: 14
- spreads: 13
- biscuits and cakes: 12
- sauces: 10
- fishes and seafood: 8
- chocolates: 8
- yogurts and dairy desserts: 8
- crisps: 7
- cheeses: 5
- soups: 4
- jams: 1
- breads: 1
- processed meats: 1

### Most frequent categories

- en:vegetable-oils: 19
- none: 17
- en:mueslis-with-fruits: 9
- en:pastas: 9
- en:mixed-nuts: 8
- en:snacks: 8
- en:baby-foods: 8
- en:frozen-mixed-vegetables: 7
- en:mixed-nuts-and-dried-fruits: 7
- en:puffed-rice-cakes-with-black-chocolate: 5
- en:puffed-rice-cakes-with-milk-chocolate: 5
- en:baked-beans-in-tomato-sauce: 5
- en:chocolate-candies: 5
- en:plant-based-beverages: 5
- en:microwave-meals: 5
- en:confectioneries: 4
- en:seeds: 4
- en:frozen-vegetables: 4
- en:nuts: 4
- en:groceries: 4
- en:tomato-sauces: 4
- en:crunchy-peanut-butters: 3
- en:fruit-snack: 3
- en:candies: 3
- en:mixed-seeds: 3
- en:peanut-butters: 3
- en:frozen-potato-fries: 3
- en:meals-with-chicken: 3
- en:quinoa: 3
- en:pork-ribs: 3
