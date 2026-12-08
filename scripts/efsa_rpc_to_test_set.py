#!/usr/bin/python3
"""
efsa_rpc_to_test_set.py --annex-b [Annex B xlsx] --agribalyse-matching [xlsx] --decomposition [xlsx] --output [dir] [options]

Prototype: convert recipes of the EFSA Raw Primary Commodity (RPC) model 2 disaggregation table
into Open Food Facts product JSON files that can be used as an input test set.

See docs/reference-recipes-evaluation.md for the evaluation of this source and the limits of this prototype.

Input files (CC BY 4.0, not committed, download them first):
- Annex B of the RPC model 2 (Table B.5.1 - Disaggregation table):
  https://zenodo.org/records/19455832 ("ANNEX B - Input tables.xlsx", 8 MB)
- FoodEx2 -> Agribalyse 3.2 (= CIQUAL codes) matching table, used to map FoodEx2 components to OFF ingredients
  and composite foods to a CIQUAL composite food:
  https://zenodo.org/records/20025350 ("Matching_FoodEx2v15.2_Agribalyse_v3.2.xlsx")
- FoodEx2 exposure hierarchy (to get the food group of each recipe), from the same Zenodo record:
  "Decomposition_FoodWasteFactors_FoodEx2v15.2.xlsx"

For each selected recipe:
- probability groups (alternative components, e.g. olive oil 43% / sunflower oil 57%) are resolved by keeping the
  most probable component
- all commercial recipes are used (all FoodEx2 food groups, --target-groups-only for the 16 groups of target_groups),
  except prepared foods (process facet) and recipes with fewer than --min-ingredients components
- components are mapped to OFF ingredient taxonomy ids (curated mapping first, then name or synonym, then FoodEx2 -> CIQUAL
  code -> OFF ingredient with that CIQUAL code). Generic components (fruit purée, dried vegetables...) take their fruit or
  vegetable from the RACSOURCE facet. Unmapped components are kept with an id unknown to the taxonomy, made from their name.
  Components mapped to the same ingredient are merged.
- the nutrient profile of each ingredient is its CIQUAL code in --ciqual-taxonomy, else the CIQUAL code of the FoodEx2
  component, else the profile of the generic ingredient; ingredients of at most 2% without a profile count as 0, and recipes
  with a larger ingredient without a profile are skipped
- components that are themselves composite and have their own recipe (e.g. milk chocolate in a biscuit) become
  sub ingredients, with absolute percents
- ingredients are ordered by decreasing percent, as on a label; the EFSA percentages are stored in "percent"
- nutrition facts are computed from the recipe with the CIQUAL profiles of the ingredients (--nutrients recipe, default),
  or taken from the CIQUAL composite food matched to the FoodEx2 food (--nutrients composite).
  Both values are stored in the "efsa_rpc" field for diagnostics.

Example:

./scripts/efsa_rpc_to_test_set.py --annex-b rpc/annexB.xlsx --agribalyse-matching rpc/agb.xlsx \\
    --decomposition rpc/decomp.xlsx --output test-sets/input/efsa-rpc-sample --per-group 4
"""

import argparse
import collections
import hashlib
import json
import os
import re

import openpyxl

# FoodEx2 level 2 (and some level 3) groups of the exposure hierarchy -> OFF categories (used for category_groups)
target_groups = {
    "Confectionery including chocolate": ["en:sweet-snacks", "en:confectioneries"],
    "Fine bakery wares": ["en:sweet-snacks", "en:biscuits-and-cakes"],
    "Bread and similar products": ["en:breads"],
    "Cheese": ["en:dairies", "en:cheeses"],
    "Sausages": ["en:meats", "en:prepared-meats", "en:sausages"],
    "Processed whole meat products": ["en:meats", "en:prepared-meats"],
    "Meat specialties": ["en:meats", "en:prepared-meats"],
    "Condiments (including table-top formats)": ["en:condiments", "en:sauces"],
    "Breakfast cereals": ["en:breakfast-cereals"],
    "Dairy dessert and similar": ["en:dairies", "en:dairy-desserts"],
    "Fermented milk or cream": ["en:dairies", "en:yogurts"],
    "Processed fruit products": ["en:plant-based-foods", "en:jams"],
    "Fat emulsions and blended fats": ["en:fats", "en:spreads"],
    "Dishes, incl. Ready to eat meals (excluding soups and salads)": ["en:meals"],
    "Soups and salads": ["en:soups"],
    "Fish and seafood processed": ["en:seafood", "en:fishes"],
}

# Other FoodEx2 level 2 groups of commercial products -> OFF categories (products of groups not listed here or in
# target_groups are kept, without categories)
other_groups = {
    "Hot drinks and similar (coffee, cocoa, tea and herbal infusions)": ["en:beverages", "en:hot-beverages"],
    "Fruit / vegetable juices and nectars": ["en:beverages", "en:juices-and-nectars"],
    "Water based beverages": ["en:beverages"],
    "Beverages concentrates": ["en:beverages", "en:syrups"],
    "Ingredients for coffee, cocoa, tea, and herbal infusions": ["en:beverage-preparations"],
    "Beer and beer-like beverage": ["en:beverages", "en:alcoholic-beverages", "en:beers"],
    "Unsweetened spirits and liqueurs": ["en:beverages", "en:alcoholic-beverages"],
    "Processed or preserved vegetables and similar": ["en:plant-based-foods", "en:vegetables-based-foods"],
    "Meat and dairy imitates": ["en:plant-based-foods", "en:meat-and-dairy-alternatives"],
    "Fried or extruded cereal, seed or root-based products": ["en:snacks", "en:salty-snacks"],
    "Milk, whey and cream": ["en:dairies"],
    "Pasta, doughs and similar products": ["en:cereals-and-potatoes", "en:pastas"],
    "Savoury extracts and sauce ingredients": ["en:condiments"],
    "Seasonings": ["en:condiments"],
    "Dessert sauces/toppings": ["en:sauces", "en:dessert-sauces"],
    "Processed legumes, nuts, oilseeds and spices": ["en:plant-based-foods"],
    "Nuts, oilseeds and oilfruits": ["en:plant-based-foods", "en:nuts"],
    "Canned-tinned meat": ["en:meats", "en:prepared-meats"],
    "Sugar and other sweetening ingredients (excluding intensive sweeteners)": ["en:sweeteners"],
    "Water-based sweet desserts": ["en:desserts"],
    "Animal and vegetable fats/oils": ["en:fats"],
}

# Curated mapping of frequent FoodEx2 component names (lowercase) to OFF ingredient taxonomy ids.
# Components not listed here are mapped through their CIQUAL code (FoodEx2 -> Agribalyse matching table).
manual_mapping = {
    "wheat flour white": "en:wheat-flour",
    "wheat wholemeal flour": "en:whole-wheat-flour",
    "white sugar": "en:sugar",
    "brown sugar": "en:brown-sugar",
    "unbottled water": "en:water",
    "salt": "en:salt",
    "sunflower seed oil, edible": "en:sunflower-oil",
    "rape seed oil, edible": "en:rapeseed-oil",
    "palm oil/fat": "en:palm-fat",
    "olive oils": "en:olive-oil",
    "olive oil, refined": "en:olive-oil",
    "olive oil, virgin or extra-virgin": "en:extra-virgin-olive-oil",
    "coconut oil/fat": "en:coconut-oil",
    "butter": "en:butter",
    "hen eggs": "en:egg",
    "hen egg yolk": "en:egg-yolk",
    "hen egg white": "en:egg-white",
    "cow milk": "en:milk",
    "skimmed milk powder": "en:skimmed-milk-powder",
    "whole milk powder": "en:whole-milk-powder",
    "whey powder": "en:whey-powder",
    "cream, plain": "en:cream",
    "cocoa butter": "en:cocoa-butter",
    "cocoa mass": "en:cocoa-paste",
    "cocoa powder": "en:cocoa-powder",
    "glucose": "en:glucose",
    "glucose syrup": "en:glucose-syrup",
    "corn syrup": "en:glucose-syrup",
    "honey": "en:honey",
    "maize starch": "en:corn-starch",
    "wheat starch": "en:wheat-starch",
    "potato starch": "en:potato-starch",
    "baking yeast": "en:yeast",
    "pig fresh meat": "en:pork-meat",
    "bovine fresh meat": "en:beef-meat",
    "chicken fresh meat": "en:chicken",
    "turkey fresh meat": "en:turkey",
    "tomatoes": "en:tomato",
    "tomato paste": "en:tomato-concentrate",
    "onions and similar-": "en:onion",
    "garlic and similar-": "en:garlic",
    "peppercorn (black, green and white) and similar-": "en:pepper",
    "paprika powder": "en:paprika",
    "vinegar": "en:vinegar",
    "vinegar, wine": "en:wine-vinegar",
    "mustard seeds and similar-": "en:mustard-seed",
    "hazelnuts": "en:hazelnut",
    "almonds, sweet": "en:almond",
    "oat rolled grains": "en:oat-flakes",
    "rice grain": "en:rice",
    "cheese curd": "en:quark",
    "cream cheese": "en:cream-cheese",
    "milk chocolate": "en:milk-chocolate",
    "dark chocolate": "en:dark-chocolate",
    "chocolate, plain": "en:dark-chocolate",
    "bitter chocolate": "en:dark-chocolate",
    "couverture chocolate": "en:dark-chocolate",
    "syrups": "en:glucose-syrup",
    "yoghurt, cow milk, plain": "en:yogurt",
    "strained yoghurt": "en:greek-yogurt",
    "fruit or fruit-vegetable puree": "en:fruit-puree",
    "fruit juices (100% from named source)": "en:fruit-juice",
    "vanilla pods extract": "en:vanilla-extract",
    "oat rolled grains, wholemeal": "en:oat-flakes",
    "cereal rolled grains": "en:cereal-flakes",
    "strawberries and similar-": "en:strawberry",
    "raspberries and similar-": "en:raspberry",
    "cherries and similar-": "en:cherry",
    "peaches and similar-": "en:peach",
    "blackberries and similar-": "en:blackberry",
    "blueberries": "en:blueberry",
    "currants and similar-": "en:redcurrant",
    "milk protein": "en:milk-proteins",
    "cow milk, semi skimmed (half fat)": "en:semi-skimmed-milk",
    "cow milk, skimmed (low fat)": "en:skimmed-milk",
    "cinnamon bark and similar-": "en:cinnamon",
    "gelatine": "en:e441",
    "turmeric roots and similar-": "en:turmeric",
    "ginger roots and similar-": "en:ginger",
    "ginger roots spice": "en:ginger",
    "hen egg mixed whole, dried": "en:egg-powder",
    "juice concentrate, apple": "en:concentrated-apple-juice",
    "soya proteins": "en:soy-protein",
    "nutmeg seed and similar-": "en:nutmeg",
    "tapioca starch": "en:tapioca",
    "dill leaves": "en:dill",
    "bay leaves, dry": "en:bay-leaf",
    "basil, dry": "en:dried-basil",
    "thyme, dry": "en:dried-thyme",
    "oregano, dry": "en:dried-oregano",
    "rosemary, dry": "en:dried-rosemary",
    "pecans and similar-": "en:pecan-nut",
    "maize semolina": "en:cornmeal",
    "pig liver": "en:pork-liver",
    "canned tunas and similar": "en:tuna",
    "common banana": "en:banana",
    "bottled water": "en:water",
    "firm/semi-hard cheese (gouda and edam type)": "en:gouda",
    "cloves buds and similar-": "en:clove",
    "cumin seed and similar-": "en:cumin",
    "cardamom fruit and similar-": "en:cardamom",
    "anise seed and similar-": "en:aniseed",
    "linseeds and similar-": "en:flax-seed",
    "potatoes and similar-": "en:potato",
    "pig fat tissue": "en:pork-fat",
    "edible casings": "en:casing",
    "head cabbages and similar-": "en:cabbage",
    "inulin and other polyfructoses": "en:inulin",
    "sucralose": "en:e955",
    "flavourings": "en:flavouring",
    "essences and extracts": "en:flavouring",
    "peppers, dried": "en:pepper",
    "vinegar, apple": "en:cider-vinegar",
    "whey, sweet": "en:whey",
    "maize and similar-": "en:corn",
    "spelt rolled grains": "en:spelt-flakes",
    "wine, white": "en:white-wine",
    "mustard and related sauces": "en:mustard",
    "milk powder, skimmed": "en:skimmed-milk-powder",
    "milk powder, full fat": "en:whole-milk-powder",
    "refined beet sugar": "en:sugar",
    "sour cream, plain": "en:sour-cream",
    "wheat rolled grains": "en:wheat-flakes",
}


def name_variants(name):
    """Name of a FoodEx2 component without the "and similar-" suffix, singular etc. for the matching to taxonomy names"""
    base = re.sub(r" and similar-$", "", name.lower()).strip(" ,")
    variants = [base, re.sub(r"s$", "", base), re.sub(r"ies$", "y", base), re.sub(r"es$", "", base)]
    return [v for v in variants if v]

# Composite components that are kept as a single ingredient (not expanded into sub ingredients)
not_expanded = {"white sugar", "brown sugar", "glucose syrup", "corn syrup", "vinegar", "vinegar, wine", "butter"}

# maximum percent of an ingredient without CIQUAL profile, for the computation of nutrients from the recipe
max_percent_without_ciqual = 2

summary_nutrients = ["energy", "fat", "saturated-fat", "carbohydrates", "sugars", "fiber", "proteins", "salt"]


def read_table(path, sheet, header_row):
    """Read a sheet of an xlsx file as a list of dicts, header_row is 1-based"""
    workbook = openpyxl.load_workbook(path, read_only=True)
    rows = workbook[sheet].iter_rows(values_only=True)
    header = None
    table = []
    for i, row in enumerate(rows, start=1):
        if i < header_row:
            continue
        if i == header_row:
            header = [str(c).strip() if c is not None else "" for c in row]
            continue
        if all(c is None for c in row):
            continue
        table.append(dict(zip(header, row)))
    return table


def text(value):
    return "" if value is None else str(value).strip()


def load_recipes(annex_b):
    """Return {(food code, food facets): {"name", "facets_desc", "source", "reference", "components": [...]}}"""
    recipes = {}
    for row in read_table(annex_b, "Table B.5.1", 4):
        key = (text(row["Foodex2 base term"]), text(row["Food facet code"]))
        recipe = recipes.setdefault(key, {
            "name": text(row["Food name"]),
            "facets_desc": text(row["Food facet description"]),
            "source": text(row["Source(s)"]),
            "reference": text(row["Reference(s)"]),
            "components": [],
        })
        recipe["components"].append({
            "code": text(row["Component foodex2 base term"]),
            "name": text(row["Component name"]),
            "facets": text(row["Component facet code"]),
            "facets_desc": text(row["Component facet description"]),
            "action": text(row["ACTION"]),
            "percent": float(row["Percentage"] or 0),
            "probability": row["Probability"],
            "group": row["Probabilitygroup"],
        })
    return recipes


def resolve_components(components):
    """Keep the most probable component of each probability group, and remove duplicated rows"""
    best_in_group = {}
    for component in components:
        if component["group"] is not None and component["probability"] is not None:
            best = best_in_group.get(component["group"])
            if best is None or component["probability"] > best["probability"]:
                best_in_group[component["group"]] = component
    resolved = []
    seen = set()
    for component in components:
        if component["group"] is not None and component["probability"] is not None \
                and best_in_group[component["group"]] is not component:
            continue
        key = (component["code"], component["facets"], component["percent"])
        if key in seen:
            continue
        seen.add(key)
        resolved.append(component)
    return resolved


def load_agribalyse_matching(path):
    """FoodEx2 code -> Agribalyse code (= CIQUAL code)"""
    matching = {}
    for row in read_table(path, "Matching", 1):
        if row.get("agb_code") not in (None, "", "NA"):
            matching[text(row["L7_FoodEx2_code"])] = text(row["agb_code"]).split(".")[0]
    return matching


def load_food_groups(path):
    """FoodEx2 code -> list of names of its ancestors in the exposure hierarchy (level 1 first)"""
    rows = read_table(path, "MainTable", 1)
    name_by_hierarchy_code = {}
    hierarchy_code_by_term = {}
    for row in rows:
        name_by_hierarchy_code.setdefault(text(row["expoHierarchyCode"]), text(row["termName"]))
        hierarchy_code_by_term.setdefault(text(row["termCode"]), text(row["expoHierarchyCode"]))
    groups = {}
    for term, hierarchy_code in hierarchy_code_by_term.items():
        parts = hierarchy_code.split(".")
        groups[term] = [name_by_hierarchy_code.get(".".join(parts[:n]), "") for n in range(1, len(parts) + 1)]
    return groups


class IngredientMapper:
    def __init__(self, taxonomy, agribalyse_matching, ciqual_taxonomy=None):
        self.taxonomy = taxonomy
        # taxonomy used to get the CIQUAL codes of the ingredients for the computation of nutrients:
        # the one of the recipe estimator, so that the nutrients are consistent with the profiles it uses
        self.ciqual_taxonomy = ciqual_taxonomy or taxonomy
        self.agribalyse_matching = agribalyse_matching
        # CIQUAL code -> OFF ingredient ids (English ids first, then shortest)
        self.ids_by_ciqual = collections.defaultdict(list)
        for ingredient_id, ingredient in taxonomy.items():
            code = (ingredient.get("ciqual_food_code") or {}).get("en")
            if code:
                self.ids_by_ciqual[code].append(ingredient_id)
        for ids in self.ids_by_ciqual.values():
            ids.sort(key=lambda i: (not i.startswith("en:"), len(i), i))
        # English names and synonyms -> OFF ingredient id
        self.id_by_name = {}
        for ingredient_id, ingredient in taxonomy.items():
            for name in [(ingredient.get("name") or {}).get("en")] + ((ingredient.get("synonyms") or {}).get("en") or []):
                if name:
                    self.id_by_name.setdefault(name.lower(), ingredient_id)

    def map(self, component):
        """Return (OFF ingredient id, method) or (None, reason)"""
        name = component["name"].lower()
        specific = source_specific_name(component)
        if specific:
            # generic component with the fruit or vegetable in a facet: "Fruit purée" + RACSOURCE.Bananas -> banana purée
            for variant in (specific, specific.replace("purée", "puree")):
                if variant in self.id_by_name:
                    return self.id_by_name[variant], "name+source"
        if name in manual_mapping:
            return manual_mapping[name], "curated"
        # exact match of the name (without "and similar-", plural) with a name or synonym of the taxonomy
        # (names with a comma like "juice, apple" are not matched, as the part before the comma is too generic)
        if "," not in name:
            for variant in name_variants(name):
                if variant in self.id_by_name:
                    return self.id_by_name[variant], "name"
        # "Juice, pineapple" -> "pineapple juice"
        reversed_name = unknown_ingredient_text(name)
        if reversed_name != name and reversed_name in self.id_by_name:
            return self.id_by_name[reversed_name], "name"
        ciqual_code = self.agribalyse_matching.get(component["code"])
        if ciqual_code and self.ids_by_ciqual.get(ciqual_code):
            return self.ids_by_ciqual[ciqual_code][0], "ciqual:" + ciqual_code
        return None, "unmapped"

    def ciqual_code(self, ingredient_id, depth=0):
        """CIQUAL code or proxy code of an ingredient, or of its parents (same logic as the recipe estimator)"""
        ingredient = self.ciqual_taxonomy.get(ingredient_id)
        if ingredient is None or depth > 10:
            return None
        code = (ingredient.get("ciqual_food_code") or {}).get("en") or (ingredient.get("ciqual_proxy_food_code") or {}).get("en")
        if code:
            return code
        for parent in ingredient.get("parents", []):
            code = self.ciqual_code(parent, depth + 1)
            if code:
                return code
        return None

    def name(self, ingredient_id):
        names = (self.taxonomy.get(ingredient_id) or {}).get("name", {})
        return names.get("en") or ingredient_id.split(":", 1)[1].replace("-", " ")


def build_ingredients(recipe_key, recipes, mapper, depth=0):
    """Return (list of OFF ingredients with percents relative to this recipe, list of problems)"""
    recipe = recipes[recipe_key]
    components = resolve_components(recipe["components"])
    ingredients = []
    problems = []
    for component in components:
        ingredient_id, method = mapper.map(component)
        profile_id = None
        if source_specific_name(component) and method != "name+source":
            # specific ingredient (e.g. banana purée) unknown to the taxonomy: keep it unknown, and use the profile of the
            # generic ingredient (fruit purée) for the nutrients if the FoodEx2 component has no CIQUAL code
            profile_id, ingredient_id = ingredient_id, None
        if ingredient_id is None or ingredient_id not in mapper.taxonomy:
            # kept as an ingredient unknown to the taxonomy, as unrecognized ingredients of OFF products
            text = source_specific_name(component) or unknown_ingredient_text(component["name"])
            ingredient_id, method = "en:" + slug(text), "unknown"
        else:
            text = mapper.name(ingredient_id)
        ingredient = {"id": ingredient_id, "text": text, "percent": component["percent"],
                      "efsa_component": f"{component['code']} {component['name']}", "mapping": method}
        if profile_id in mapper.taxonomy:
            ingredient["nutrient_profile_from"] = profile_id
        sub_key = (component["code"], component["facets"])
        if sub_key not in recipes:
            sub_key = (component["code"], "")
        if depth == 0 and "(d)" in component["action"] and component["name"].lower() not in not_expanded and sub_key in recipes:
            sub_ingredients, sub_problems = build_ingredients(sub_key, recipes, mapper, depth + 1)
            if not sub_problems and len(sub_ingredients) >= 2:
                total = sum(s["percent"] for s in sub_ingredients)
                for s in sub_ingredients:
                    s["percent"] = component["percent"] * s["percent"] / total
                ingredient["ingredients"] = sorted(sub_ingredients, key=lambda s: -s["percent"])
        ingredients.append(ingredient)
    # several components mapped to the same ingredient (e.g. two cocoa powders): merge them, as on a label
    first_by_id = {}
    kept = []
    for ingredient in ingredients:
        first = first_by_id.get(ingredient["id"])
        if first is not None and not ingredient.get("ingredients") and not first.get("ingredients"):
            first["percent"] += ingredient["percent"]
            first["efsa_component"] += " + " + ingredient["efsa_component"]
            continue
        first_by_id.setdefault(ingredient["id"], ingredient)
        kept.append(ingredient)
    ingredients = kept
    ingredients.sort(key=lambda i: -i["percent"])
    return ingredients, problems


def singular(word):
    if word.endswith("ies"):
        return word[:-3] + "y"
    if re.search(r"(ches|shes|oes|sses)$", word):
        return word[:-2]
    return word[:-1] if word.endswith("s") else word


def source_specific_name(component):
    """Name of a generic component (fruit purée, dried fruit, vegetable juice concentrate...) with its single source
    commodity facet, or None"""
    sources = re.findall(r"RACSOURCE\.([^$]+)", component["facets_desc"])
    name = component["name"].lower()
    if len(sources) != 1 or not re.search(r"\b(fruits?|vegetables?)\b", name):
        return None
    source = singular(re.sub(r" and similar-$", "", sources[0].lower()).strip(" ,"))
    return re.sub(r"\b(fruits?|vegetables?)\b", source, unknown_ingredient_text(name), count=1)


def unknown_ingredient_text(name):
    """Label-like text for a FoodEx2 component name, e.g. "Juice concentrate, strawberry" -> strawberry juice concentrate"""
    base = re.sub(r" and similar-$", "", name.lower()).strip(" ,")
    parts = [p.strip() for p in base.split(",")]
    text = " ".join(reversed(parts)) if len(parts) == 2 else base
    return re.sub(r"concentrates$", "concentrate", text)


def walk_leaves(ingredients):
    for ingredient in ingredients:
        if ingredient.get("ingredients"):
            yield from walk_leaves(ingredient["ingredients"])
        else:
            yield ingredient


def nutrients_from_recipe(ingredients, mapper, ciqual):
    """Nutrients per 100 g of the recipe (no water loss), from the CIQUAL profiles of the leaf ingredients"""
    total = {n: 0.0 for n in summary_nutrients}
    for leaf in walk_leaves(ingredients):
        code = mapper.ciqual_code(leaf["id"])
        if code is None or code not in ciqual:
            # the recipe estimator does not have this profile (unknown ingredient, or no CIQUAL code in the taxonomy):
            # use the CIQUAL code of the FoodEx2 component so that the nutrients of the product stay complete
            code = mapper.agribalyse_matching.get(leaf["efsa_component"].split(" ", 1)[0])
            if code in ciqual:
                leaf["ciqual_food_code_from_foodex2"] = True
            elif leaf.get("nutrient_profile_from"):
                code = mapper.ciqual_code(leaf["nutrient_profile_from"])
        if code is None or code not in ciqual:
            # minor ingredients without a CIQUAL profile (additives, gelatin, inulin...) are counted as 0 nutrients
            if leaf["percent"] <= max_percent_without_ciqual:
                leaf["no_ciqual_profile"] = True
                continue
            return None, f"no CIQUAL profile for {leaf['id']}"
        leaf["ciqual_food_code_used"] = code
        for n in summary_nutrients:
            value = (ciqual[code]["nutrients"].get(n) or {}).get("percent_nom") or 0
            total[n] += leaf["percent"] / 100 * value
    return total, None


def nutrients_from_ciqual(code, ciqual):
    if code not in ciqual:
        return None
    return {n: (ciqual[code]["nutrients"].get(n) or {}).get("percent_nom") or 0 for n in summary_nutrients}


def label_rounding(nutrients):
    """Round as on a nutrition facts label"""
    rounded = {}
    for n, value in nutrients.items():
        if n == "energy":
            rounded[n] = round(value)
        elif n == "salt":
            rounded[n] = round(value, 2)
        else:
            rounded[n] = round(value, 1)
    return rounded


def to_nutriments(nutrients):
    nutriments = {}
    for n, value in nutrients.items():
        nutriments[n] = value
        nutriments[n + "_100g"] = value
        nutriments[n + "_unit"] = "kJ" if n == "energy" else "g"
    return nutriments


def round_percents(ingredients):
    for ingredient in ingredients:
        ingredient["percent"] = round(ingredient["percent"], 2)
        if ingredient.get("ingredients"):
            # round down sub ingredients so that their sum does not exceed the parent percent (absolute percents)
            for s in ingredient["ingredients"]:
                s["percent"] = int(s["percent"] * 100) / 100
                s.pop("ingredients", None)


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:60]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--annex-b", required=True)
    parser.add_argument("--agribalyse-matching", required=True)
    parser.add_argument("--decomposition", required=True)
    parser.add_argument("--taxonomy", default="taxonomies/ingredients.json")
    parser.add_argument("--ciqual-taxonomy", default="../recipe-estimator/recipe_estimator/assets/ingredients.json",
                        help="taxonomy used to get the CIQUAL codes of the ingredients (default: the one of the recipe estimator)")
    parser.add_argument("--ciqual", default="../recipe-estimator/recipe_estimator/assets/ciqual_ingredients.json")
    parser.add_argument("--output", required=True)
    parser.add_argument("--per-group", type=int, default=4, help="maximum number of recipes per food group")
    parser.add_argument("--min-ingredients", type=int, default=3)
    parser.add_argument("--nutrients", choices=["recipe", "composite"], default="recipe")
    parser.add_argument("--target-groups-only", action="store_true", help="only recipes of the target food groups")
    parser.add_argument("--all-sources", action="store_true", help="also use home-made recipes (default: commercial products only)")
    args = parser.parse_args()

    with open(args.taxonomy, encoding="utf-8") as f:
        taxonomy = json.load(f)
    with open(args.ciqual, encoding="utf-8") as f:
        ciqual = json.load(f)
    recipes = load_recipes(args.annex_b)
    agribalyse_matching = load_agribalyse_matching(args.agribalyse_matching)
    food_groups = load_food_groups(args.decomposition)
    with open(args.ciqual_taxonomy, encoding="utf-8") as f:
        ciqual_taxonomy = json.load(f)
    mapper = IngredientMapper(taxonomy, agribalyse_matching, ciqual_taxonomy)

    stats = collections.Counter()
    unmapped = collections.Counter()
    per_group = collections.Counter()
    selected = []

    for key in sorted(recipes):
        recipe = recipes[key]
        stats["recipes"] += 1
        if not args.all_sources and not recipe["source"].lower().startswith("commercial product"):
            continue
        stats["commercial recipes"] += 1
        groups = food_groups.get(key[0], [])
        group = next((g for g in groups if g in target_groups), None)
        if group is None and not args.target_groups_only:
            group = next((g for g in groups if g in other_groups), groups[1] if len(groups) > 1 else (groups or ["(no group)"])[0])
        if group is None:
            continue
        stats["in a food group"] += 1
        # foods with a process facet (e.g. cooked pasta, breaded cheese) are prepared from the commercial product,
        # and their recipe can include cooking water or other ingredients that are not on the label
        if "PROCESS." in recipe["facets_desc"] or "cooked" in recipe["name"].lower():
            stats["skipped: process facet (prepared food)"] += 1
            continue
        components = resolve_components(recipe["components"])
        total = sum(c["percent"] for c in components)
        if not 99.5 <= total <= 100.5 or len(components) < args.min_ingredients:
            stats["skipped: sum not 100% or too few components"] += 1
            continue
        ingredients, problems = build_ingredients(key, recipes, mapper)
        if problems:
            stats["skipped: unmapped components"] += 1
            for p in problems:
                unmapped[p] += 1
            continue
        nutrients, problem = nutrients_from_recipe(ingredients, mapper, ciqual)
        if problem:
            stats["skipped: no CIQUAL profile"] += 1
            unmapped[problem] += 1
            continue
        stats["convertible"] += 1
        if per_group[group] >= args.per_group:
            continue
        per_group[group] += 1
        selected.append((key, recipe, group, ingredients, nutrients))

    os.makedirs(args.output, exist_ok=True)
    gaps = collections.defaultdict(list)
    for key, recipe, group, ingredients, nutrients in selected:
        composite_code = agribalyse_matching.get(key[0])
        composite_nutrients = nutrients_from_ciqual(composite_code, ciqual) if composite_code else None
        if args.nutrients == "composite" and composite_nutrients is None:
            continue
        round_percents(ingredients)
        chosen = nutrients if args.nutrients == "recipe" else composite_nutrients
        # FoodEx2 code + short hash of the facets (several recipes can share a food code, name and reference)
        code = "efsa-rpc-" + key[0] + "-" + hashlib.md5(key[1].encode()).hexdigest()[:6] + "-" + slug(recipe["name"])[:40]
        product = {
            "code": code,
            "lang": "en",
            "lc": "en",
            "product_name": recipe["name"] + (" (" + recipe["facets_desc"] + ")" if recipe["facets_desc"] else ""),
            "categories_tags": target_groups.get(group) or other_groups.get(group, []),
            # no percents in the text, so that models that parse the text do not see the hidden percents
            "ingredients_text": ", ".join(
                i["text"] + (" (" + ", ".join(s["text"] for s in i["ingredients"]) + ")" if i.get("ingredients") else "")
                for i in ingredients),
            "ingredients": ingredients,
            "nutriments": to_nutriments(label_rounding(chosen)),
            "efsa_rpc": {
                "foodex2_code": key[0],
                "foodex2_facets": key[1],
                "food_group": group,
                "source": recipe["source"],
                "reference": recipe["reference"],
                "nutrients_source": "computed from the recipe with CIQUAL profiles (no water loss)" if args.nutrients == "recipe"
                else f"CIQUAL composite food {composite_code}",
                "nutrients_from_recipe": label_rounding(nutrients),
                "ciqual_composite_food_code": composite_code,
                "ciqual_composite_food_name": ciqual.get(composite_code, {}).get("alim_nom_eng") if composite_code else None,
                "nutrients_from_ciqual_composite": label_rounding(composite_nutrients) if composite_nutrients else None,
            },
        }
        if composite_nutrients:
            for n in summary_nutrients:
                gaps[n].append(abs(nutrients[n] - composite_nutrients[n]))
        with open(os.path.join(args.output, code + ".json"), "w", encoding="utf-8") as f:
            json.dump(product, f, ensure_ascii=False, indent=4)
        stats["written"] += 1

    print(json.dumps(stats, indent=2))
    print("products per group:", json.dumps(per_group, indent=2))
    print("most frequent unmapped components:")
    for problem, count in unmapped.most_common(25):
        print(f"  {count:5d} {problem}")
    if gaps:
        print("average absolute gap between nutrients computed from the recipe and the CIQUAL composite food (g or kJ per 100 g):")
        for n in summary_nutrients:
            print(f"  {n}: {sum(gaps[n]) / len(gaps[n]):.2f} ({len(gaps[n])} products)")


if __name__ == "__main__":
    main()
