"""
Tests of the environmental impact metrics (scripts/impact.py).

python3 -m pytest tests
"""

import math
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from impact import compute_impact_metrics, ingredient_factor, load_agribalyse_codes  # noqa: E402

FACTORS = {"co2": {"apple": 0.30, "pear": 0.32, "beef": 30.0, "sugar": 0.5, "salt": 0.1, "flour": 0.8, "water": 0.0}}
CONFIG = {"allow_sum_over_100": False}


def products(ingredients, categories=None):
    """ingredients: [(id, code, declared percent or None, percent_estimate[, quantity_estimate][, sub ingredients])]"""
    def input_ingredient(ingredient):
        result = {"id": ingredient[0]}
        if ingredient[2] is not None:
            result["percent"] = ingredient[2]
        if len(ingredient) > 5:
            result["ingredients"] = [input_ingredient(sub) for sub in ingredient[5]]
        return result

    def resulting_ingredient(ingredient):
        result = {"id": ingredient[0], "percent_estimate": ingredient[3]}
        if ingredient[1]:
            result["ciqual_food_code"] = ingredient[1]
        if len(ingredient) > 4 and ingredient[4] is not None:
            result["quantity_estimate"] = ingredient[4]
        if len(ingredient) > 5:
            result["ingredients"] = [resulting_ingredient(sub) for sub in ingredient[5]]
        return result

    input_product = {"code": "test", "categories_tags": categories or [], "ingredients": [input_ingredient(i) for i in ingredients]}
    resulting_product = {"ingredients": [resulting_ingredient(i) for i in ingredients]}
    return input_product, resulting_product


def metrics(ingredients, categories=None, kept_paths=frozenset(), agribalyse_codes=None):
    input_product, resulting_product = products(ingredients, categories)
    return compute_impact_metrics(input_product, resulting_product, CONFIG, kept_paths, indicators=["co2"], factors_by_indicator=FACTORS,
                                  agribalyse_codes=agribalyse_codes or {})


class TestImpactMetrics(unittest.TestCase):

    def test_apple_pear_swap(self):
        # Similar factors: the impact ratio is close to 1, but B relative shows the 2 x 40 pp share error
        m = metrics([("en:apple", "apple", 70, 30), ("en:pear", "pear", 30, 70)])
        co2 = m["co2"]
        self.assertTrue(m["complete_recipe"])
        self.assertTrue(co2["eligible"])
        self.assertAlmostEqual(co2["known_impact"], 0.7 * 0.30 + 0.3 * 0.32)
        self.assertAlmostEqual(co2["ratio"], (0.3 * 0.30 + 0.7 * 0.32) / (0.7 * 0.30 + 0.3 * 0.32))
        self.assertLess(abs(co2["ratio"] - 1), 0.03)
        self.assertAlmostEqual(co2["b_absolute"], 0.4 * 0.30 + 0.4 * 0.32)
        self.assertAlmostEqual(co2["b_relative"], (0.4 * 0.30 + 0.4 * 0.32) / co2["known_impact"])
        self.assertGreater(co2["b_relative"], 0.78)

    def test_b_relative_is_an_upper_bound_of_the_ratio_error(self):
        # |sum (e_i - d_i) f_i| <= sum |e_i - d_i| f_i for factors >= 0
        rng = random.Random(1)
        codes = list(FACTORS["co2"]) + [None]
        checked = 0
        for _ in range(2000):
            n = rng.randint(2, 6)
            declared = sorted((rng.random() for _ in range(n)), reverse=True)
            declared = [round(100 * d / sum(declared), 1) for d in declared]
            estimated = [rng.random() for _ in range(n)]
            estimated = [100 * e / sum(estimated) for e in estimated]
            if rng.random() < 0.5:
                declared[rng.randrange(n)] = None  # one missing percent: 100 - sum of the others
            ingredients = [(f"en:i{i}", rng.choice(codes), declared[i], estimated[i]) for i in range(n)]
            co2 = metrics(ingredients)["co2"]
            if "ratio" not in co2:
                continue
            checked += 1
            self.assertGreaterEqual(co2["b_relative"] + 1e-9, abs(co2["ratio"] - 1))
        self.assertGreater(checked, 1000)

    def test_one_missing_percent_is_100_minus_the_others(self):
        co2 = metrics([("en:flour", "flour", 60, 50), ("en:sugar", "sugar", None, 50)])["co2"]
        self.assertAlmostEqual(co2["known_impact"], 0.6 * 0.8 + 0.4 * 0.5)
        # B absolute is only computed on the declared percent (as the share error), B relative on the complete recipe
        self.assertAlmostEqual(co2["b_absolute"], 0.1 * 0.8)
        self.assertAlmostEqual(co2["b_complete"], 0.1 * 0.8 + 0.1 * 0.5)
        self.assertEqual(co2["number_of_values"], 1)

    def test_partial_label(self):
        m = metrics([("en:flour", "flour", None, 50), ("en:sugar", "sugar", None, 40), ("en:salt", "salt", 2, 10)])
        self.assertFalse(m["complete_recipe"])
        co2 = m["co2"]
        self.assertAlmostEqual(co2["b_absolute"], 0.08 * 0.1)
        self.assertNotIn("ratio", co2)
        self.assertNotIn("b_relative", co2)
        self.assertFalse(co2["eligible"])

    def test_matched_share_rule_and_water(self):
        # Water counts as matched; ingredients without a factor count as 0
        co2 = metrics([("en:water", None, 50, 50), ("en:apple", "apple", 30, 30), ("en:e330", None, 20, 20)])["co2"]
        self.assertAlmostEqual(co2["matched_share"], 80)
        self.assertTrue(co2["eligible"])
        co2 = metrics([("en:apple", "apple", 70, 70), ("en:e330", None, 30, 30)])["co2"]
        self.assertAlmostEqual(co2["matched_share"], 70)
        self.assertFalse(co2["eligible"])
        self.assertIn("ratio", co2)

    def test_parent_without_code_takes_the_mean_of_its_sub_ingredients(self):
        compote = ("en:compote", None, 80, 80, None, [("en:apple", "apple", None, 60), ("en:pear", "pear", None, 20)])
        co2 = metrics([compote, ("en:sugar", "sugar", 20, 20)])["co2"]
        self.assertAlmostEqual(co2["known_impact"], 0.8 * (0.75 * 0.30 + 0.25 * 0.32) + 0.2 * 0.5)
        self.assertAlmostEqual(co2["ratio"], 1)

    def test_sub_ingredient_percent_is_evaluated(self):
        filling = ("en:filling", None, None, 40, None, [("en:beef", "beef", 10, 15), ("en:flour", "flour", None, 25)])
        co2 = metrics([("en:flour", "flour", None, 60), filling])["co2"]
        self.assertAlmostEqual(co2["b_absolute"], 0.05 * 30)

    def test_estimates_are_rescaled_to_100(self):
        co2 = metrics([("en:apple", "apple", 50, 100), ("en:sugar", "sugar", 50, 100)])["co2"]
        self.assertAlmostEqual(co2["ratio"], 1)
        self.assertAlmostEqual(co2["b_absolute"], 0)

    def test_kept_percents_are_not_evaluated(self):
        co2 = metrics([("en:apple", "apple", 60, 50), ("en:sugar", "sugar", 40, 50)], kept_paths={(0,)})["co2"]
        self.assertEqual(co2["number_of_values"], 1)
        self.assertAlmostEqual(co2["b_absolute"], 0.1 * 0.5)
        # The impact ratio uses all declared percents
        self.assertAlmostEqual(co2["known_impact"], 0.6 * 0.30 + 0.4 * 0.5)

    def test_per_100g_uses_quantity_estimate(self):
        # Products that lose moisture with declared percents over 100%: quantities per 100 g of finished product
        m = metrics([("en:beef", "beef", 140, 90, 150), ("en:salt", "salt", 10, 10, 8)], categories=["en:dried-meats"])
        self.assertEqual(m["basis"], "per_100g")
        co2 = m["co2"]
        self.assertAlmostEqual(co2["known_impact"], 1.4 * 30 + 0.1 * 0.1)
        self.assertAlmostEqual(co2["estimated_impact"], 1.5 * 30 + 0.08 * 0.1)
        self.assertAlmostEqual(co2["b_absolute"], 0.1 * 30 + 0.02 * 0.1)
        self.assertAlmostEqual(co2["matched_share"], 100)

    def test_ambiguous_basis_is_excluded(self):
        m = metrics([("en:beef", "beef", 90, 90), ("en:salt", "salt", 10, 10)], categories=["en:dried-meats"])
        self.assertEqual(m["basis"], "ambiguous")
        self.assertNotIn("co2", m)


class TestAgribalyseCodes(unittest.TestCase):

    def test_taxonomy_codes_order(self):
        factors = FACTORS["co2"]
        cream = {"id": "en:cream", "ciqual_food_code": "unknown"}
        # CIQUAL code without AGRIBALYSE entry: proxy from the taxonomy
        self.assertEqual(ingredient_factor(cream, factors, {"en:cream": {"agribalyse_proxy_food_code": "sugar"}}), (0.5, True))
        self.assertEqual(ingredient_factor(cream, factors, {}), (0.0, False))
        # agribalyse_food_code first, then ciqual_food_code, then the proxies
        apple = {"id": "en:apple", "ciqual_food_code": "apple", "ciqual_proxy_food_code": "salt"}
        self.assertEqual(ingredient_factor(apple, factors, {"en:apple": {"agribalyse_food_code": "pear"}})[0], 0.32)
        self.assertEqual(ingredient_factor(apple, factors, {"en:apple": {"agribalyse_proxy_food_code": "pear"}})[0], 0.30)

    def test_taxonomy_proxy_in_metrics(self):
        co2 = metrics([("en:cream", "unknown", 60, 50), ("en:sugar", "sugar", 40, 50)],
                      agribalyse_codes={"en:cream": {"agribalyse_proxy_food_code": "flour"}})["co2"]
        self.assertAlmostEqual(co2["known_impact"], 0.6 * 0.8 + 0.4 * 0.5)
        self.assertAlmostEqual(co2["matched_share"], 100)

    def test_load_agribalyse_codes(self):
        taxonomy = """# comment

<en:dairy
en: Crème fraîche, fresh cream
fr: crème fraîche
# xx: commented synonym
agribalyse_proxy_food_code:en: 19410
ciqual_food_code:en: 19402

en: Rosé wine
agribalyse_food_code:en: 5216

en: water
ciqual_food_code:en: 18066
"""
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(taxonomy)
        try:
            codes = load_agribalyse_codes(f.name)
        finally:
            os.unlink(f.name)
        self.assertEqual(codes, {"en:creme-fraiche": {"agribalyse_proxy_food_code": "19410"},
                                 "en:rose-wine": {"agribalyse_food_code": "5216"}})


if __name__ == "__main__":
    unittest.main()
