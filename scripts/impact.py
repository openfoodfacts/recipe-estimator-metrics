#!/usr/bin/python3
"""
Environmental impact metrics of the estimated recipes, with AGRIBALYSE impact factors per kg of ingredient,
matched through the CIQUAL codes of the ingredients (ciqual_food_code, else ciqual_proxy_food_code).

Two metrics, for each indicator (see docs/summary-impact-20261208.md):

A. Impact ratio (Clark et al. 2022, PNAS): impact per kg of the estimated recipe / impact per kg of the declared recipe.
   Only for products whose declared recipe is complete (all top level percents declared, or all but one, the missing one
   being 100 - the sum of the others), and where ingredients with an impact factor make up >= 75% of the declared mass
   (water counted as matched).

B. Impact-weighted share error: sum over the declared ingredients of |estimated share - declared share| x impact factor,
   in indicator units per kg of product ("b_absolute"). Computed on the same declared percents as the share error of
   compare_label_basis() in compute_metrics.py: recipe share basis, or quantity per 100 g of finished product for the
   per_100g basis (see label_basis.py); products with an ambiguous basis are excluded; percents given to the model
   (kept_percents.py) are excluded.
   On complete recipes, "b_relative" is the same sum over the complete top level recipe divided by the declared impact.
   By the triangle inequality, it is an upper bound of |ratio - 1|.

Ingredients without a factor (additives, flavourings, water, unmatched ingredients) count as 0.
A top level ingredient without a code takes the mean factor of its sub-ingredients, weighted by their estimated
percents (so the weights depend on the model, as in scripts/impact_metric.py).
The CIQUAL codes are read from the resulting product (the estimators add codes from their own ingredient data).
The AGRIBALYSE codes are read from the agribalyse_food_code and agribalyse_proxy_food_code properties of the Open Food
Facts ingredients taxonomy (OFF_INGREDIENTS_TAXONOMY), for ingredients whose CIQUAL code has no AGRIBALYSE entry.
The first code found in AGRIBALYSE is used, in this order: agribalyse_food_code, ciqual_food_code,
agribalyse_proxy_food_code, ciqual_proxy_food_code.

Indicators are configured in INDICATORS. The default list can be changed with the IMPACT_INDICATORS environment variable
(comma separated), and the AGRIBALYSE directory with AGRIBALYSE_PATH.
"""

import csv
import functools
import os
import re
import statistics
import unicodedata

from label_basis import get_specified_values
from specified_quantities import get_ingredient_by_path

AGRIBALYSE_PATH = os.environ.get("AGRIBALYSE_PATH", "/home/stephane/openfoodfacts-server/external-data/environmental_score/agribalyse")

# Open Food Facts ingredients taxonomy, for the agribalyse_food_code and agribalyse_proxy_food_code properties
TAXONOMY_PATH = os.environ.get("OFF_INGREDIENTS_TAXONOMY", "/home/stephane/openfoodfacts-server/taxonomies/food/ingredients.txt")
AGRIBALYSE_CODE_PROPERTIES = ["agribalyse_food_code", "agribalyse_proxy_food_code"]

# file: CSV export of the AGRIBALYSE spreadsheet in Product Opener (.2: summary sheet, .3: results by life cycle stage)
# skip: number of header rows, column: column of the indicator (the CIQUAL code is in column 1)
INDICATORS = {
    "ef_score": {"file": "AGRIBALYSE_vf.csv.2", "skip": 3, "column": 12, "unit": "mPt/kg",
                 "name": "EF 3.1 single score, total (farm to consumption)"},
    "total_co2": {"file": "AGRIBALYSE_vf.csv.2", "skip": 3, "column": 13, "unit": "kg CO2 eq/kg",
                  "name": "Climate change, total (farm to consumption)"},
    "agriculture_ef_score": {"file": "AGRIBALYSE_vf.csv.3", "skip": 4, "column": 8, "unit": "mPt/kg",
                             "name": "EF 3.1 single score, agriculture stage"},
    "agriculture_co2": {"file": "AGRIBALYSE_vf.csv.3", "skip": 4, "column": 15, "unit": "kg CO2 eq/kg",
                        "name": "Climate change, agriculture stage"},
}
DEFAULT_INDICATORS = ["ef_score", "agriculture_co2"]

# Clark et al. 2022: products are kept if >= 75% of their mass is matched to an impact factor
MIN_MATCHED_SHARE = 75


def get_indicators():
    indicators = os.environ.get("IMPACT_INDICATORS")
    return indicators.split(",") if indicators else list(DEFAULT_INDICATORS)


def agribalyse_available(path=None):
    return os.path.exists(os.path.join(path or AGRIBALYSE_PATH, "AGRIBALYSE_vf.csv.2"))


@functools.lru_cache(maxsize=None)
def agribalyse_version(path=None):
    version_path = os.path.join(path or AGRIBALYSE_PATH, "AGRIBALYSE_version.txt")
    if os.path.exists(version_path):
        with open(version_path, encoding="utf-8") as f:
            return f.read().strip()
    return None


@functools.lru_cache(maxsize=None)
def load_factors(indicator, path=None):
    """Return {CIQUAL code: impact per kg} for the indicator (mean of the AGRIBALYSE products with the same CIQUAL code)"""
    config = INDICATORS[indicator]
    factors = {}
    with open(os.path.join(path or AGRIBALYSE_PATH, config["file"]), encoding="utf-8") as f:
        rows = list(csv.reader(f))[config["skip"]:]
    for row in rows:
        try:
            value = float(row[config["column"]])
        except (ValueError, IndexError):
            continue
        factors.setdefault(row[1].strip(), []).append(value)
    return {code: statistics.fmean(values) for code, values in factors.items()}


def taxonomy_id(lang, name):
    """Canonical id of a taxonomy entry (as Product Opener: lowercase, without accents, non-alphanumeric characters as -)"""
    name = "".join(c for c in unicodedata.normalize("NFD", name.strip().lower()) if not unicodedata.combining(c))
    return lang + ":" + re.sub(r"[\W_]+", "-", name).strip("-")


@functools.lru_cache(maxsize=None)
def load_agribalyse_codes(path=None):
    """Return {ingredient id: {property: AGRIBALYSE code}} from the agribalyse_food_code and agribalyse_proxy_food_code
    properties of the ingredients taxonomy ({} if the taxonomy is not available). Properties are not inherited."""
    path = path or TAXONOMY_PATH
    if not os.path.exists(path):
        return {}
    codes = {}
    entry_id = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                entry_id = None
                continue
            if line.startswith("#") or line.startswith("<"):
                continue
            match = re.match(r"^([a-z0-9_]+):([a-z]{2}):\s*(.*)$", line)
            if match and entry_id and match.group(1) in AGRIBALYSE_CODE_PROPERTIES and match.group(2) == "en":
                codes.setdefault(entry_id, {})[match.group(1)] = match.group(3).strip()
                continue
            match = re.match(r"^([a-z]{2,3}(?:[-_][a-z]+)?):\s*(.*)$", line)
            if match and entry_id is None and match.group(1) not in ["synonyms", "stopwords"]:
                entry_id = taxonomy_id(match.group(1), match.group(2).split(",")[0])
    return codes


def ingredient_codes(ingredient, agribalyse_codes):
    """Candidate AGRIBALYSE codes of an ingredient, in order of preference"""
    taxonomy_codes = agribalyse_codes.get(ingredient.get("id"), {})

    def code(field):
        value = ingredient.get(field)
        if isinstance(value, dict):
            value = value.get("en")
        return str(value) if value else None

    return [taxonomy_codes.get("agribalyse_food_code"), code("ciqual_food_code"),
            taxonomy_codes.get("agribalyse_proxy_food_code"), code("ciqual_proxy_food_code")]


def ingredient_factor(ingredient, factors, agribalyse_codes=None):
    """Return (impact factor per kg, matched) for an ingredient of a resulting product.
    agribalyse_codes: {ingredient id: {property: code}} from load_agribalyse_codes() (default: none)"""
    for code in ingredient_codes(ingredient, agribalyse_codes or {}):
        if code and code in factors:
            return factors[code], True
    if ingredient.get("id") == "en:water":
        return 0.0, True
    subs = ingredient.get("ingredients") or []
    if subs:
        total = sum(sub.get("percent_estimate") or 0 for sub in subs)
        if total > 0:
            value = 0.0
            matched_share = 0.0
            for sub in subs:
                factor, matched = ingredient_factor(sub, factors, agribalyse_codes)
                share = (sub.get("percent_estimate") or 0) / total
                value += share * factor
                matched_share += share if matched else 0
            return value, matched_share >= 0.5
    return 0.0, False


def complete_declared_recipe(input_product, values, basis):
    """Return the declared top level percents [percent, ...] if the declared recipe is complete, else None.
    values: specified values of the product from get_specified_values() (all of them, including percents given to the model)"""
    top = input_product.get("ingredients") or []
    declared = [None] * len(top)
    for value in values:
        if len(value["path"]) == 1 and value["value"] is not None:
            declared[value["path"][0]] = value["value"]
    missing = [i for i, percent in enumerate(declared) if percent is None]
    if len(top) < 2 or len(missing) > 1:
        return None
    if missing:
        # The missing percent can only be computed when the percents are recipe shares that sum to 100
        if basis != "recipe_share":
            return None
        declared[missing[0]] = max(0.0, 100 - sum(percent for percent in declared if percent is not None))
    return declared


def compute_impact_metrics(input_product, resulting_product, test_set_config=None, kept_paths=frozenset(), indicators=None, path=None, factors_by_indicator=None, agribalyse_codes=None):
    """Return the impact metrics of a product: {"agribalyse_version", "basis", "complete_recipe", <indicator>: {...}}
    factors_by_indicator: optional {indicator: {CIQUAL code: factor}} instead of the AGRIBALYSE files (for tests).
    agribalyse_codes: optional {ingredient id: {property: code}} instead of the ingredients taxonomy (for tests).
    Must be called after the missing estimates of parent ingredients have been added to the resulting product
    (compare_input_product_to_resulting_product() in compute_metrics.py)."""
    indicators = indicators or get_indicators()
    if agribalyse_codes is None:
        agribalyse_codes = load_agribalyse_codes()
    values = get_specified_values(input_product, test_set_config)
    bases = set(value["basis"] for value in values) - {"unknown_relative"}
    metrics = {"agribalyse_version": agribalyse_version(path)}
    if not bases:
        metrics["basis"] = None
        return metrics
    # All specified percents of a product have the same basis, apart from unknown_relative
    basis = "ambiguous" if "ambiguous" in bases else bases.pop()
    metrics["basis"] = basis
    if basis == "ambiguous":
        # Products that lose moisture, whose percents can be recipe shares or quantities per 100 g of finished product:
        # the impact per kg cannot be computed from them, as for the share metric
        return metrics

    resulting_ingredients = resulting_product.get("ingredients") or []
    top_level_sum = sum(ingredient.get("percent_estimate", 0) for ingredient in resulting_ingredients)
    recipe_share_factor = 100 / top_level_sum if top_level_sum > 0 else 1

    def estimate(ingredient):
        # Recipe share, or quantity per 100 g of finished product for the per_100g basis (as in compare_label_basis)
        percent_estimate = ingredient.get("percent_estimate", 0)
        if basis == "per_100g":
            return ingredient.get("quantity_estimate", percent_estimate)
        return percent_estimate * recipe_share_factor

    # Declared percents evaluated by B (same as the share error)
    evaluated = []
    for value in values:
        if value["path"] in kept_paths or value["value"] is None or value["basis"] != basis:
            continue
        resulting_ingredient = get_ingredient_by_path(resulting_ingredients, value["path"])
        if resulting_ingredient is not None:
            evaluated.append((resulting_ingredient, value["value"]))

    complete = None
    if len(input_product.get("ingredients") or []) == len(resulting_ingredients):
        complete = complete_declared_recipe(input_product, values, basis)
    metrics["complete_recipe"] = complete is not None

    for indicator in indicators:
        factors = factors_by_indicator[indicator] if factors_by_indicator else load_factors(indicator, path)
        indicator_metrics = {"unit": INDICATORS.get(indicator, {}).get("unit"), "eligible": False}
        if evaluated:
            indicator_metrics["number_of_values"] = len(evaluated)
            indicator_metrics["b_absolute"] = sum(abs(estimate(ingredient) - declared) / 100 * ingredient_factor(ingredient, factors, agribalyse_codes)[0]
                                                  for ingredient, declared in evaluated)
        if complete is not None:
            known_impact = estimated_impact = b_complete = matched = 0.0
            for ingredient, declared in zip(resulting_ingredients, complete):
                factor, is_matched = ingredient_factor(ingredient, factors, agribalyse_codes)
                known_impact += declared / 100 * factor
                estimated_impact += estimate(ingredient) / 100 * factor
                b_complete += abs(estimate(ingredient) - declared) / 100 * factor
                matched += declared if is_matched else 0
            # Share of the declared mass matched to a factor (per_100g percents sum to more than 100)
            matched_share = 100 * matched / max(sum(complete), 100)
            indicator_metrics.update({
                "known_impact": known_impact,
                "estimated_impact": estimated_impact,
                "matched_share": matched_share,
                "b_complete": b_complete,
            })
            if known_impact > 0:
                indicator_metrics["ratio"] = estimated_impact / known_impact
                indicator_metrics["b_relative"] = b_complete / known_impact
                indicator_metrics["eligible"] = matched_share >= MIN_MATCHED_SHARE
        metrics[indicator] = indicator_metrics
    return metrics
