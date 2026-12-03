#!/usr/bin/python3
"""
*.py < input JSON product > output JSON product

Wrapper around the eos-lci/lci-ingredient-amounts library
(https://gitlab.com/eos-lci/lci-ingredient-amounts) to estimate the ingredients
percent of a product by convex-optimising ingredient amounts so that the blended
nutrient profile matches the declared nutrient panel.

Environment variables:
- LCI_INGREDIENT_AMOUNTS_SRC: path to the "src" directory of a checkout of
  lci-ingredient-amounts (default: "../lci-ingredient-amounts/src" relative to
  this repository). Ignored if the package is already importable.
- CIQUAL_NUTRIENTS_JSON: path to a JSON file mapping CIQUAL food codes to
  per-100g nutrient profiles (keys: energy in kcal, fat, saturated_fat,
  carbohydrates, sucrose, protein, fibers, water, sodium_chloride in g)
  (default: "data/ciqual_nutrients.json" relative to this repository).
"""

import json
import os
import sys

try:
    from lci_ingredient_amounts import estimate_amounts, Ingredient
except ImportError:
    src = os.environ.get(
        "LCI_INGREDIENT_AMOUNTS_SRC",
        os.path.join(os.path.dirname(__file__), "..", "..", "lci-ingredient-amounts", "src"),
    )
    sys.path.insert(0, os.path.abspath(src))
    from lci_ingredient_amounts import estimate_amounts, Ingredient

CIQUAL_NUTRIENTS_JSON = os.environ.get(
    "CIQUAL_NUTRIENTS_JSON",
    os.path.join(os.path.dirname(__file__), "..", "data", "ciqual_nutrients.json"),
)

with open(CIQUAL_NUTRIENTS_JSON) as f:
    CIQUAL_NUTRIENTS = json.load(f)

# OFF nutriments field -> lci-ingredient-amounts nutrient name
NUTRIMENT_TO_NUTRIENT = {
    "fat_100g": "fat",
    "saturated-fat_100g": "saturated_fat",
    "carbohydrates_100g": "carbohydrates",
    "sugars_100g": "sucrose",
    "proteins_100g": "protein",
    "fiber_100g": "fibers",
    "alcohol_100g": "alcohol",
}


def get_declared_nutrients(nutriments):
    declared = {}
    for off_key, nutrient in NUTRIMENT_TO_NUTRIENT.items():
        value = nutriments.get(off_key)
        if value is not None and value > 0:
            declared[nutrient] = value
    energy_kcal = nutriments.get("energy-kcal_100g")
    if energy_kcal is None or energy_kcal <= 0:
        energy_kj = nutriments.get("energy-kj_100g")
        if energy_kj is not None and energy_kj > 0:
            energy_kcal = energy_kj / 4.184
    if energy_kcal is not None and energy_kcal > 0:
        declared["energy"] = energy_kcal
    salt = nutriments.get("salt_100g")
    if salt is not None and salt > 0:
        declared["sodium_chloride"] = salt
    else:
        sodium = nutriments.get("sodium_100g")
        if sodium is not None and sodium > 0:
            declared["sodium_chloride"] = sodium * 100.0 / 39.34
    return declared


def get_ingredient_nutrients(ingredient):
    code = ingredient.get("ciqual_food_code") or ingredient.get("ciqual_proxy_food_code")
    if code is not None:
        return CIQUAL_NUTRIENTS.get(str(code))
    return None


def flatten_ingredients(ingredients, level_prefix=(), flat=None, refs=None):
    if flat is None:
        flat = []
        refs = []
    for i, ingredient in enumerate(ingredients):
        level = level_prefix + (i,)
        name = ingredient.get("text") or ingredient.get("id") or str(level)
        flat.append(Ingredient(name, get_ingredient_nutrients(ingredient), level=level))
        refs.append((ingredient, level, name))
        if "ingredients" in ingredient:
            flatten_ingredients(ingredient["ingredients"], level, flat, refs)
    return flat, refs


try:
    product = json.load(sys.stdin)
except ValueError:
    print("Input product is not in JSON format", file=sys.stderr)
    sys.exit(1)

try:
    declared = get_declared_nutrients(product.get("nutriments", {}))
    model_ingredients, refs = flatten_ingredients(product.get("ingredients", []))

    result = estimate_amounts(declared, model_ingredients)

    for ingredient, level, name in refs:
        key = (level, name, False)
        if key in result.amounts_by_key:
            ingredient["percent_estimate"] = result.amounts_by_key[key]
            if len(level) == 1:
                ingredient["quantity_estimate"] = result.amounts_by_key[key]

    product["lci_ingredient_amounts"] = {"status": result.status}
    print(json.dumps(product, indent=4, ensure_ascii=False))
except Exception as e:
    print(f"Estimation failed, returning product unchanged: {e}", file=sys.stderr)
    print(json.dumps(product, indent=4, ensure_ascii=False))
