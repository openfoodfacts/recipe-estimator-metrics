# Reference recipes as a test set for the Recipe Estimator

*Evaluation done on 2026-12-07 for FOODTURE deliverable D1.1. Reviewers asked for validation on complete recipes with known quantities, stratified by food category.*

## Summary

- **Complete recipes are scarce in Open Food Facts.** About 0.6 % of products declare at least 90 % of their ingredients. Those products are mostly simple ones such as canned fish, berry mixes, compotes and crisps. In the existing `fr-les-mousquetaires-all-specified` set, 74 of the 100 products have a single ingredient.
- **The EFSA RPC model 2 disaggregation table is the best open source of complete recipes for complex processed foods.** It contains 5,754 recipes for FoodEx2 foods, under CC BY 4.0, in an 8 MB xlsx file. 2,766 of them are recipes of commercial products derived from package labels. They cover the categories that OFF test sets lack: chocolate and confectionery (249), cheese (164), fine bakery wares (150), bread (114), sausages (64), sauces and condiments (120), breakfast cereals (273) and dairy desserts (93).
- **These recipes are not measured ground truth.** EFSA built each commercial-product recipe from a Mintel GNPD label: the ingredient order, the declared percents and the nutrition facts. It then adjusted the recipe until the nutrients computed with composition tables were within about 5 % of the label. This is the same problem the Recipe Estimator solves, done by hand by experts. The EFSA recipes are therefore an expert-estimate benchmark, anchored on the label's declared percents. The undeclared shares are estimates, and the file does not say which shares were declared. Additives, flavourings and raising agents are usually left out.
- **The nutrition facts are the critical issue.** The Mintel label nutrients are proprietary and are not in the EFSA data, so they must be rebuilt:
  - **Nutrients computed from the recipe with the CIQUAL profiles the estimator uses ("oracle").** These are consistent with the recipe but circular. They measure how well the composition can be identified from the nutrients, not how accurate the estimator is on real products. In the prototype the estimator's error is **4.9 pp per product**, against about 32 pp on real OFF products.
  - **The same oracle nutrients with ±10 % noise**, which mimics label rounding and real profiles that differ from CIQUAL: **12.5 pp**.
  - **Nutrients of the generic CIQUAL composite food** matched to the FoodEx2 food. These are independent of the recipe, but they don't match the specific product. On the same 20 products the error rises from 5.3 pp to **36.6 pp**, so the result mostly measures the mismatch, not the estimator.
- **The other sources are weaker for this purpose.**
  - AGRIBALYSE's open per-ingredient table has impacts, not masses.
  - USDA FNDDS has open recipes with ingredient weights in grams, but they are US foods, mostly dishes.
  - UK CoFID and Danish Frida recipes are not available as structured, downloadable ingredient weights, as far as I could verify.
  - Manufacturer data, like the Mousquetaires set, is real but sparse and simple.
- **Recommendation.** Use the EFSA RPC recipes as a **complementary, stratified "complete recipe" test set**, reported separately from the label-based sets. Treat it as a controlled benchmark:
  1. Report it under oracle, noisy and composite nutrients. The gap between the conditions separates the estimator's identifiability error from the error caused by nutrient data.
  2. Use it to compare models and to catch regressions on complex categories.
  3. Don't present it as accuracy against measured recipes.

  For external validation on real products, the best next step is to ask manufacturers or retailers (as was done with Les Mousquetaires) for full recipes of complex products, with label nutrition. A small FOODTURE partner data request targeted at biscuits, chocolates, cheeses, processed meats, sauces and breads would close the gap.

  A prototype converter and a 58-product sample are included (see [Prototype](#prototype)). The effort to make them production-ready is about 3 to 5 days (see [Recommended approach and effort](#recommended-approach-and-effort)).

## 1. EFSA Raw Primary Commodity (RPC) model

### What it is

The RPC model converts the food consumption records of EFSA's Comprehensive European Food Consumption Database into amounts of raw primary commodities, such as wheat grain, cow milk or pig meat. EFSA uses these amounts for dietary exposure to pesticide residues, contaminants and other chemicals that are measured on raw commodities. Each FoodEx2 food goes through three steps:

1. **Disaggregation.** Composite foods are split into ingredients, either RPC derivatives such as wheat flour, butter or sugar, or RPCs. Each ingredient has a percentage. This step uses the **disaggregation table**, which holds the recipes.
2. **Probability assignment.** Generic codes, such as "olive oils" or "cow milk" without a fat level, are split into specific codes with probabilities.
3. **Conversion.** RPC derivatives are converted into RPC equivalents with **reverse yield factors**, for example 1.28 kg of wheat grain per kg of white flour. These factors are in a separate conversion table.

So **the disaggregation percentages are recipe shares, not RPC equivalents.** The technical documentation (Annex A, §2.4.1.1) defines each ratio as the quantity of the component in grams divided by the sum of all components in grams, × 100. The recipes use raw ingredients "as added", like a mixing bowl: a croissant is flour 38.8 %, butter 26.6 %, water 22.6 %, egg 5.3 %, sugar 4.9 %, salt 1.1 % and yeast 0.6 %. That is the definition of `percent_estimate` in the Recipe Estimator, which is the recipe share before water loss. Reverse yield factors (kg of wheat per kg of flour, kg of pork per kg of salami) are applied only in the conversion step. Ignoring that table is enough to avoid them.

There are two caveats:

- An **auxiliary disaggregation table** (Table B.5.2, 135 rows) adds water and fat that are absorbed during home cooking, for example 110 % water for dried pasta. As a result, the recipes of cooked foods (FoodEx2 `PROCESS.` facets such as "cooking in water" or "stewing") can sum to more than 100 % or include cooking water. The prototype skips foods with process facets.
- For commercial products, EFSA writes that the recipes are developed from ingredient lists, "accounting for moisture changes especially in heat-treated foods". In practice, label-based biscuit recipes sum to 100 % without water, as in the Maria biscuits example below. Bread recipes include the dough water: 30 % water for a sliced white bread. This is consistent with the estimator's recipe share before water loss.

### Versions and files

| | RPC model 1 (2019) | RPC model 2 (2026) |
|---|---|---|
| Report | [EFSA Supporting Publications EN-1532](https://efsa.onlinelibrary.wiley.com/doi/10.2903/sp.efsa.2019.EN-1532) | [Di Piazza et al. 2026, EN-10066](https://efsa.onlinelibrary.wiley.com/doi/10.2903/sp.efsa.2026.EN-10066) |
| Data | [Zenodo 2537954](https://zenodo.org/records/2537954): Annex A, 0.8 MB xlsx | [Zenodo 19455832](https://zenodo.org/records/19455832): Annex B "Input tables", 8.1 MB xlsx; Annex A, technical documentation PDF; Annex C, summary statistics, 37 MB |
| Licence | CC BY 4.0 | CC BY 4.0 |
| Food classification | FoodEx1, with additional codes | FoodEx2 (base terms and facets) |
| Disaggregation table | Table A.4, 5,174 rows | Table B.5.1, 40,319 rows, **5,754 recipes** on 996 FoodEx2 base terms. A recipe is a base term plus facets, for example "Biscuits, sweet, plain" with `INGRED.Maize starch$INGRED.Palm oil/fat`. |

RPC model 1 is superseded. Its recipes were updated, re-coded to FoodEx2 and re-validated in RPC model 2.

A derived dataset, [Zenodo 20025350](https://zenodo.org/records/20025350) (CC BY 4.0, October 2025), re-uses the RPC model 1 decompositions. It provides a FoodEx2 → AGRIBALYSE 3.2 matching table. Since AGRIBALYSE codes are CIQUAL codes, this maps FoodEx2 foods and components to CIQUAL foods. It also provides the FoodEx2 exposure hierarchy, which gives the food group of each recipe. The prototype uses both.

### How the recipes were derived

According to Annex A, §2.4.2:

- **Commercial products, 47 % of the recipes.** Most are based on the **Mintel Global New Products Database**, a proprietary database of package labels. The reference column gives the Mintel product name and ID, for example `Mintel GNPD, Maria Biscuits (ID = 10656888)`. Other sources are commercial websites, Open Food Facts and Open Food Repo. The method is to read the ingredient order and the declared percents (QUID), then estimate the other shares. The nutrient profile computed with composition databases must match the label nutrients within about 5 %.
- **Home and restaurant recipes, 48 %.** These come from online recipe sites (Allrecipes, BBC and others) and are normalised to 100 %.
- PDO, PGI and TSG specifications, the RPC model 1 table, and EFSA dilution factors.
- **Expert assumptions only: 3 % of the recipes.**

Here is an example of a commercial recipe, "Biscuits, sweet, plain" (Mintel, Maria biscuits). The label says *"wheat flour (70%), sugar, sunflower oil (9%), glucose-fructose syrup, whey powder (milk), raising agents (...), salt, emulsifier (...), antioxidant (...), flavouring"*. The EFSA recipe is:

| Ingredient | Recipe share |
|---|---|
| Wheat flour | 70.14 % |
| Sugar | 12.97 % |
| Sunflower oil | 8.65 % |
| Glucose syrup | 4.80 % |
| Whey powder | 2.88 % |
| Salt | 0.56 % |

The example shows three properties of these recipes:

- The declared percents are kept approximately. The 9 % of oil on the label became 8.65 %.
- The undeclared shares are estimates.
- Additives (raising agents, emulsifier, antioxidant, flavouring) are left out. EFSA includes such components "only when their proportion in the product was sufficiently high that omitting them would bias the overall recipe".

### Coverage by food group

These are the recipes in RPC model 2, by FoodEx2 level 2 group. "Commercial" means that the source of the recipe is a commercial product label.

| FoodEx2 group (level 2) | Recipes | Commercial |
|---|---:|---:|
| Breakfast cereals | 371 | 273 |
| Confectionery including chocolate | 270 | 249 |
| Fermented milk or cream | 240 | 236 |
| Processed fruit products | 262 | 177 |
| Cheese | 171 | 164 |
| Hot drinks and similar | 212 | 161 |
| Fine bakery wares | 859 | 150 |
| Condiments (including table-top formats) | 287 | 120 |
| Bread and similar products | 397 | 114 |
| Fruit / vegetable juices and nectars | 139 | 101 |
| Water based beverages | 99 | 99 |
| Dairy dessert and similar | 238 | 93 |
| Fat emulsions and blended fats | 81 | 80 |
| Processed or preserved vegetables | 110 | 74 |
| Ready to eat meals | 555 | 66 |
| Sausages | 219 | 64 |
| Meat and dairy imitates | 68 | 60 |
| Fish and seafood processed | 64 | 59 |
| Soups and salads | 218 | 35 |
| Processed whole meat products / meat specialties | 60 | 39 |
| other groups | 554 | 291 |
| **Total** | **5,754** | **2,766** |

Other properties of the recipes:

- **Granularity.** These are generic foods refined by facets, not branded products. One FoodEx2 food can have several recipe variants, one per facet combination. Many commercial recipes come from a single Mintel product. The Mintel ID identifies the product in the proprietary database, but there is no EAN, so recipes can't be linked to OFF products directly.
- **Structure.** Components that are themselves composite are marked "to be further disaggregated (d)" and have their own recipe, for example milk chocolate in a biscuit or jam in a bun. This gives up to two levels of ingredients, like the OFF ingredients tree.
- **Probability groups.** 600 recipes have alternative components with probabilities, for example olive oil 43 % or sunflower oil 57 % for the 38 % of oil in a pesto. Their percentages then sum to more than 100 % before the alternatives are resolved.
- **Simplifications.**
  - Some cheeses are a single component, such as "cheese curd 90.7 %" plus herbs. A cheese is not broken down into milk, salt and ferments.
  - Sugar is a "(d)" component that EFSA splits into beet sugar and cane sugar.
  - Additives are usually missing.

### Can it become a test set?

**Yes. The recipe structure maps well to the OFF input format, but the nutrition facts must be rebuilt.**

| Question | Answer |
|---|---|
| Can the components be matched to OFF taxonomy ids? | Mostly. FoodEx2 component names are generic ("Wheat flour white", "Pig fresh meat", "Peppercorn (black, green and white) and similar-"). A curated table of about 110 names covers most of the volume. Two automatic steps add coverage: exact matching of names and synonyms, and FoodEx2 → AGRIBALYSE/CIQUAL code → the OFF ingredient with that CIQUAL code. In the prototype, 1,918 commercial recipes are in the target groups. 579 of them still have an unmapped component, mostly vegetable juice concentrates, maize semolina, candied and dried fruits, juice concentrates and dried herbs. More curation would recover most of them. |
| Are the percents recipe shares? | Yes, mass shares of the raw ingredients, which matches `percent_estimate`. Reverse yield factors are in a separate table and are not used. Cooked foods (`PROCESS.` facets, absorbed cooking water from the auxiliary table) should be excluded. |
| Are the recipes ordered like a label? | They are not ordered in the file. They can be sorted by decreasing share, which is consistent with the labels they come from. |
| Where do nutrition facts come from? | See [The nutrition facts problem](#the-nutrition-facts-problem). This is the main limit. |
| Is it ground truth? | No. Only the shares declared on the source labels are real, and the file does not keep them. The other shares are EFSA expert estimates fitted to the label nutrients. |
| Can recipes be linked to real OFF products? | Not directly, because Mintel IDs are not EANs. Two indirect options:<br>1. Search OFF for the product name and brand in the Mintel reference. Many references are generic, like "Sliced White Bread", so few would match.<br>2. Pair the recipe with typical products of the matching OFF category. Their median nutrients don't match the specific recipe, the same problem as composite nutrients, but they would be real label values. |

### The nutrition facts problem

The estimator infers the shares from the nutrition facts, so the source of the nutrients decides what a test set measures:

1. **Computed from the recipe with the estimator's own CIQUAL profiles ("oracle").**
   - This is perfectly consistent with the recipe, and fully circular. The true recipe reproduces the nutrients exactly, apart from rounding and minor ingredients without a CIQUAL profile.
   - It measures **identifiability**: whether the nutrients plus the ingredient order determine the shares, and whether the solver finds them. It also measures the effect of priors and constraints.
   - It is a useful regression and stress test. For example, milk + water vs. milk powder, or two oils with similar profiles, are ambiguous even with perfect data. It is also an upper bound on accuracy.
   - The EFSA recipes were fitted to the real label nutrients within about 5 % using composition tables, so the oracle nutrients are plausibly close to the label values. They remain more consistent with CIQUAL than real labels are.
2. **Oracle plus noise.** Rounding to label precision plus a random ±5 to 20 % error per nutrient simulates the differences between the real ingredients and their CIQUAL profiles. This is cheap, and a sweep over noise levels makes the sensitivity explicit.
3. **Composite profiles.** The CIQUAL or other composition-table profile of the composite food matched to the FoodEx2 food (FoodEx2 → AGRIBALYSE/CIQUAL matching). These nutrients are independent of the recipe. But the matching ignores facets, so "butter, half fat" gets the profile of an 82 % fat butter, and the composite is a different product from the Mintel product of the recipe. The error is then dominated by the mismatch.
4. **Real labels.** The Mintel product's own nutrition facts, which EFSA used, are not redistributable. In OFF, the same products can rarely be found.

The prototype results below quantify these options.

## 2. Other sources of complete recipes

| Source | What it contains | Licence and format | Usable as a test set? |
|---|---|---|---|
| **AGRIBALYSE 3.x**, the recipes of AGRIBALYSE and CIQUAL composite foods | AGRIBALYSE models about 2,500 foods. For composite foods, its LCA models use recipes: ingredient masses including losses, plus transformation and packaging steps. The open per-ingredient table, [AGRIBALYSE – Détail par ingrédient](https://www.data.gouv.fr/datasets/agribalyse-detail-par-ingredient), covers 1,085 foods and 8,882 rows. It gives the **environmental impacts per ingredient, not the ingredient masses**: for example, butter in a fruit-topped sponge biscuit contributes 1.21 kg CO2e. | Licence Ouverte (Etalab) 2.0, CSV, 2.5 MB | Not directly. The masses could be back-calculated by dividing each ingredient's impact by the impact per kg of the ingredient's AGRIBALYSE process, but that is approximate. It includes losses, and some ingredients are aggregated. The recipes themselves are in the AGRIBALYSE methodology reports and the SimaPro project, not in an open table. The foods are generic, though measured CIQUAL composition exists for the same codes, which is attractive: independent nutrients for the same food. Worth asking ADEME/INRAE whether the recipe table can be shared. |
| **USDA FNDDS 2021–2023**, the [Ingredients file](https://ars.usda.gov/ARSUserFiles/80400530/pdf/fndds/2021_2023_FNDDS_Doc.pdf) | About 5,400 foods reported in WWEIA/NHANES. Each food has ingredients (SR Legacy or FNDDS codes) with **weights in grams**, retention codes, and moisture and fat change adjustments. The food's nutrients are computed from this recipe with USDA SR profiles. | US public domain. Excel, Access and CSV, also on [FoodData Central](https://fdc.nal.usda.gov/download-datasets.html) | Feasible, but of limited value. The foods are mostly US dishes and generic products, with few branded processed foods. The nutrients are computed from the recipe, but with **USDA profiles, not CIQUAL**, which makes this a semi-independent oracle: a realistic test of the mismatch between composition tables. Ingredient codes would need mapping from SR to OFF taxonomy ids, which is about as much work as for FoodEx2. The moisture adjustments must be undone to get recipe shares. A good second source for the noise question. |
| **UK McCance & Widdowson / CoFID** ([GOV.UK](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid)) | More than 3,000 foods, many of them "recipe" foods whose nutrients are computed from ingredient weights. | Open Government Licence, Excel | The downloadable dataset gives nutrient values and a short description. I did not find the **ingredient weights** in a structured download; they are in the printed recipe books and supplements. A [Quadram API](https://fnnbri.quadram.ac.uk/data/) exists. Not usable without extra data. UK FSA/COT also maintains an internal "recipes database" for exposure, which is not public. |
| **Danish Frida** ([frida.fooddata.dk](https://frida.fooddata.dk)) | Composition of about 1,300 foods, including weighed recipe components for 135 fast-food samples. | Downloadable composition data | Recipe ingredients are not available as a structured download, as far as I could verify. Not usable as is. |
| **Manufacturer data**: `fr-les-mousquetaires-all-specified` | 100 Les Mousquetaires private-label products with all percents declared on the label, with OFF nutrition facts. | OFF (ODbL) | Real labels and real nutrients, so the best kind of ground truth. But **74 of the 100 products have a single ingredient** (pasta, juices, plant milks, oils), and complex categories are missing. More manufacturer or retailer data, full recipes of complex products with their label nutrition, would be the most valuable validation data. |
| **OFF products with ≥ 90 % of ingredients declared** (`fr-2026-mostly-specified`, `en-2026-mostly-specified`) | Real labels, about 0.6 % of products. | ODbL | Already used. Biased toward simple products. |

## 3. Prototype

### Converter

[`scripts/efsa_rpc_to_test_set.py`](../scripts/efsa_rpc_to_test_set.py) reads:

- Table B.5.1 of Annex B of RPC model 2.
- The FoodEx2 → AGRIBALYSE matching table and the FoodEx2 hierarchy from Zenodo 20025350.
- The OFF ingredients taxonomy.
- The estimator's CIQUAL profiles and taxonomy.

The source files are not committed. They total 9.5 MB and are all CC BY 4.0; download links are in the script docstring.

For each recipe, the script does the following:

1. It keeps commercial-product recipes in 16 target FoodEx2 groups, mapped to OFF categories so that the `category_groups` metrics work. It skips foods with `PROCESS.` facets, recipes that don't sum to 100 % (±0.5) and recipes with fewer than 3 components.
2. It resolves each probability group to its most probable component and removes duplicated rows.
3. It maps components to OFF ingredient ids in three steps:
   1. A curated table of about 110 FoodEx2 names.
   2. Exact matching of English names and synonyms, after removing the "and similar-" suffix and plurals.
   3. FoodEx2 → AGRIBALYSE/CIQUAL code → the OFF ingredient with that CIQUAL code.

   It skips recipes with an unmapped component.
4. It expands components marked "(d)" that have their own recipe into sub-ingredients with absolute percents, for example milk chocolate in a biscuit. Sugar, syrups, vinegar and butter stay as single ingredients.
5. It sorts ingredients by decreasing percent and stores the EFSA shares in `percent`. The `ingredients_text` has no percents, so models that parse the text don't see them.
6. It computes the nutrients, rounded like a label:
   - By default, from the recipe with the CIQUAL profiles that the estimator would use. These come from the estimator's own taxonomy. Ingredients of at most 2 % without a CIQUAL profile count as 0.
   - With `--nutrients composite`, from the CIQUAL composite food instead.

   Both sets of values, the source and the mapping of each component are kept in an `efsa_rpc` field for diagnostics.

```bash
./scripts/efsa_rpc_to_test_set.py --annex-b "ANNEX B - Input tables.xlsx" \
    --agribalyse-matching Matching_FoodEx2v15.2_Agribalyse_v3.2.xlsx \
    --decomposition Decomposition_FoodWasteFactors_FoodEx2v15.2.xlsx \
    --output test-sets/input/efsa-rpc-sample --per-group 4
```

Funnel for the whole table:

| Step | Recipes |
|---|---:|
| Recipes | 5,754 |
| Recipes of commercial products | 2,766 |
| In the 16 target groups | 1,918 |
| Skipped: cooked or prepared food (`PROCESS.` facet) | 189 |
| Skipped: sum not 100 %, or fewer than 3 components | 198 |
| Skipped: unmapped component | 579 |
| Skipped: ingredient over 2 % without a CIQUAL profile | 214 |
| **Convertible** | **738** |

The 738 convertible recipes have a median of 6 ingredients, and 80 of them have sub-ingredients. By group:

| Group | Recipes |
|---|---:|
| Breakfast cereals | 117 |
| Fine bakery wares | 84 |
| Confectionery and chocolate | 82 |
| Fats and spreads | 71 |
| Condiments and sauces | 69 |
| Fermented milks | 62 |
| Bread | 61 |
| Cheese | 52 |
| Dairy desserts | 44 |
| Processed fruit | 43 |
| Sausages | 21 |
| Processed fish | 13 |
| Meals | 12 |
| Processed meat | 6 |
| Soups | 1 |

The sample set [`test-sets/input/efsa-rpc-sample/`](../test-sets/input/efsa-rpc-sample/) has 58 products, at most 4 per group. All of them pass `specified_percent_check.py`.

> **Update:** the full test set is [`test-sets/input/efsa-rpc-commercial/`](../test-sets/input/efsa-rpc-commercial/), with 1,634 products from all food groups, plus a ±10 % noise variant. Its README has the conversion outcome and the results of `main` and recipe-estimator PR #187. The prototype results below came from a local working tree with unmerged commits. `main` gives 8.7 pp on the products whose ingredients are all known, not 4.9 pp.

### First results

These are the results on the 58-product sample, after hiding all percents. The model is the cvxpy Recipe Estimator from the current working tree of the `recipe-estimator` repository. "Error" is `average_recipe_share_difference`, the sum over the ingredients of |estimate − EFSA share|, in pp per product. The model results are in the scratchpad, not in `test-sets/results/`.

| Test set or condition | Products | Product Opener (ordering only) | cvxpy |
|---|---:|---:|---:|
| EFSA sample, oracle nutrients | 58 | 48.8 | **4.9** |
| EFSA sample, oracle nutrients with ±10 % uniform noise per nutrient | 58 | – | **12.5** |
| EFSA sample, oracle nutrients (the 20 products with a CIQUAL composite match) | 20 | – | 5.3 |
| EFSA sample, CIQUAL composite nutrients (same 20 products) | 20 | – | **36.6** |
| *For reference: `fr-2026-mostly-specified`, real labels* | 928 | 39.8 | 32.0 |

cvxpy error by category group, with oracle nutrients:

| Group | Products | Error (pp) |
|---|---:|---:|
| Cheeses | 4 | 1.0 |
| Processed meats | 9 | 1.2 |
| Breads | 4 | 1.4 |
| Fats | 4 | 1.5 |
| Jams | 4 | 1.2 |
| Meals | 4 | 4.2 |
| Yogurts and dairy desserts | 8 | 6.2 |
| Fishes | 4 | 6.9 |
| Sauces | 4 | 7.4 |
| Breakfast cereals | 4 | 11.6 |
| Biscuits and cakes | 4 | 17.8 |

The largest oracle errors come from ingredients with similar nutrient profiles:

- Several fats in a biscuit (palm fat, rapeseed oil, coconut oil).
- Fruits in small amounts in a dessert.
- Milk chocolate vs. sugar in chocolate-coated cereals.

These are genuine identifiability limits, and they are useful cases for the estimator's priors.

Interpretation:

- The oracle error of 5 pp vs. 32 pp on real labels shows that most of the error on real products comes from data, not from the solver: the CIQUAL profiles differ from the real ingredients, labels are rounded, and parsing and taxonomy have gaps. With 10 % nutrient noise the error more than doubles.
- The composite condition shows that pairing a recipe with generic nutrients is not a meaningful test. Its 36.6 pp error is worse than with real labels.
- So the EFSA set is best used as a **controlled, category-stratified benchmark**, with explicit noise levels. It complements the real-label sets rather than replacing them.

### Side findings

- **The recipe estimator's bundled taxonomy is out of date.** `recipe_estimator/assets/ingredients.json` dates from June 2026. For 222 ingredient ids, its `ciqual_food_code` differs from the November 2026 taxonomy in `taxonomies/ingredients.json`. For example, `en:quark` has no code in the estimator's copy and falls back to the parent's profile, 12999 (cream cheese); the newer taxonomy has 19501. A first run of the prototype that computed nutrients with the newer taxonomy gave the estimator 9.5 pp instead of 4.9 pp. Updating the asset may improve the estimator on real products as well.
- **Common ingredients have no CIQUAL code or proxy code in the OFF taxonomy**, either directly or through a parent: `en:pork`, `en:beef`, `en:whey-powder`, `en:lactose`, `en:gluten`, `en:vanilla`, `en:fruit-puree` and `en:dried-vegetables`. `en:pork-meat` and `en:beef-meat` have one. Products that list "pork" or "whey powder" therefore lose these ingredients in the estimator's nutrient fit.

## 4. Recommended approach and effort

1. **Build an `efsa-rpc` test set**, about 1 to 2 days.
   - Extend the curated mapping to recover most of the 579 recipes with unmapped components, and review the automatic mappings: the CIQUAL-based mapping sometimes picks a close but wrong ingredient, such as sour cream → "liquid 30 % fat UHT cream". This would give 1,000 to 1,200 recipes.
   - Add the missing CIQUAL codes to the OFF taxonomy, which helps the estimator too.
   - Stratify by group, for example at most 30 products per group.
2. **Add noise conditions to the metrics**, about 1 day. Generate the oracle and noisy variants (±5, 10, 20 % and label rounding) as separate input test sets. Report the cvxpy, GLOP and Product Opener baselines by category group. Document that the reference shares are EFSA expert estimates.
3. **Add a semi-independent oracle from FNDDS**, optional, about 2 days. FNDDS nutrients are computed with USDA profiles, so they test the mismatch between composition tables without random noise.
4. **Collect real complete recipes for D1.1**, which is the external validation. Ask FOODTURE industry partners or retailers for 50 to 100 complete recipes of complex products (biscuits, chocolates, cheeses, processed meats, sauces, breads), with label nutrition, under a data-sharing agreement. The existing Mousquetaires set shows that this works, but it was skewed to simple products. In parallel, ask ADEME/INRAE whether the AGRIBALYSE recipe masses can be released, since CIQUAL has measured composition for the same codes.

For the D1.1 response:

- **The EFSA RPC model can supply about 750 to 1,200 complete reference recipes**, stratified by food category, under an open licence.
- **The recipes are themselves label-based estimates**, so they validate the estimator against an independent expert method, not against measured recipes.
- **The nutrition source must be controlled explicitly.** Oracle, noisy and composite nutrients give 5, 12 and 37 pp of error on the prototype.

## Sources

- Di Piazza G. et al. (2026). *The Raw Primary Commodity (RPC) model 2: supporting a flexible use of food consumption data across risk assessment domains.* EFSA Supporting Publications, EN-10066. <https://doi.org/10.2903/sp.efsa.2026.EN-10066>
- Annexes to RPC model 2, version 2.0.0, CC BY 4.0: <https://zenodo.org/records/19455832>
- EFSA (2019). *The raw primary commodity (RPC) model…*, EN-1532: <https://efsa.onlinelibrary.wiley.com/doi/10.2903/sp.efsa.2019.EN-1532>, Annex A: <https://zenodo.org/records/2537954>
- Harmonised dataset for decomposing and matching food items in dietary data (FoodEx2 ↔ AGRIBALYSE 3.2, Ecoinvent, Poore & Nemecek), CC BY 4.0: <https://zenodo.org/records/20025350>
- AGRIBALYSE – Détail par ingrédient: <https://www.data.gouv.fr/datasets/agribalyse-detail-par-ingredient>
- USDA FNDDS 2021–2023 documentation: <https://ars.usda.gov/ARSUserFiles/80400530/pdf/fndds/2021_2023_FNDDS_Doc.pdf>, FoodData Central downloads: <https://fdc.nal.usda.gov/download-datasets.html>
- CoFID: <https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid>, Quadram FNNBRI: <https://fnnbri.quadram.ac.uk/data/>
- DTU Frida: <https://www.food.dtu.dk/english/About-us/Facilities-and-infrastructure/Food-Data-database-on-nutrients-in-food>
