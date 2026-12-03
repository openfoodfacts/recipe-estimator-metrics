#!/usr/bin/python3
"""
run_eos_golden_vectors.py [path to eos_golden.json] [path to recipe-estimator checkout]

Runs the EOS golden parity vectors (from gitlab.com/eos-lci/lci-ingredient-amounts,
tests/fixtures/eos_golden.json, CC-BY-4.0) through OFF's cvxpy recipe estimator
(openfoodfacts/recipe-estimator, recipe_estimator.recipe_estimator_cvxpy.estimate_recipe)
and computes metrics against the expected EOS amounts.

Each "optimiser_amount_vectors" entry is converted to a minimal OFF product JSON:
- declared nutrients become nutriments[<off_nutrient_id>_100g]
- ingredient profiles become ingredient nutrients in the OFF schema
  (percent_nom / percent_min / percent_max), which bypasses CIQUAL matching

Vectors with min/max percentage constraints or subdivision/drying splits are skipped:
the OFF estimator has no equivalent input for them.

Usage:
    ./scripts/run_eos_golden_vectors.py test-sets/eos-golden/eos_golden.json ../recipe-estimator

Defaults: golden file at test-sets/eos-golden/eos_golden.json, recipe-estimator at ../recipe-estimator.
Exits non-zero if any vector fails the tolerance check (default: rel 1e-2, abs 0.5 like the EOS port).
"""

import json
import os
import sys

# EOS golden nutrient keys -> OFF nutrient ids (nutrient_map.csv off_id)
EOS_TO_OFF_NUTRIENT = {"protein": "proteins"}

DEFAULT_GOLDEN = os.path.join(os.path.dirname(__file__), "..", "test-sets", "eos-golden", "eos_golden.json")
DEFAULT_ESTIMATOR = os.path.join(os.path.dirname(__file__), "..", "..", "recipe-estimator")


def off_nutrient_id(eos_key):
    return EOS_TO_OFF_NUTRIENT.get(eos_key, eos_key)


def normalise_vector(vector):
    """Return (declared_nutrients, {ingredient name: profile}, expected_amounts) for both golden schemas."""
    if "declared_nutrients" in vector:
        declared = vector["declared_nutrients"]
        profiles = {ing["name"]: ing["nutrients"] for ing in vector["ingredients"]}
    else:
        profiles = vector["profiles"]
        blend = vector["blend"]
        declared = {}
        for name, fraction in blend.items():
            for nutrient, value in profiles[name].items():
                declared[nutrient] = declared.get(nutrient, 0.0) + fraction * value
    return declared, profiles, vector["expected_amounts"]


def vector_to_product(vector):
    declared, profiles, _ = normalise_vector(vector)
    product = {
        "code": vector["id"],
        "nutriments": {off_nutrient_id(k) + "_100g": v for k, v in declared.items()},
        "ingredients": [
            {
                "id": name,
                "nutrients": {
                    off_nutrient_id(k): {"percent_nom": v, "percent_min": v, "percent_max": v}
                    for k, v in profile.items()
                },
            }
            for name, profile in profiles.items()
        ],
    }
    return product


def main():
    golden_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_GOLDEN
    estimator_path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_ESTIMATOR
    rel_tol = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-2
    abs_tol = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5

    sys.path.insert(0, os.path.abspath(estimator_path))
    from recipe_estimator.recipe_estimator_cvxpy import estimate_recipe

    with open(golden_path, "r", encoding="utf-8") as f:
        golden = json.load(f)

    vectors = golden.get("optimiser_amount_vectors", [])
    skipped = [k for k in golden if k != "_provenance" and k != "optimiser_amount_vectors"]

    print(f"EOS golden vectors: {len(vectors)} optimiser vectors from {golden_path}")
    if skipped:
        print(f"Skipped sections (not supported by the OFF estimator input): {', '.join(skipped)}")

    failures = 0
    total_abs_diff = 0.0
    total_count = 0
    for vector in vectors:
        product = vector_to_product(vector)
        estimate_recipe(product)
        expected = vector["expected_amounts"]
        estimates = {ing["id"]: ing.get("percent_estimate") for ing in product["ingredients"]}
        status = product.get("recipe_estimator", {}).get("status")
        print(f"\n{vector['id']} (status={status})")
        vector_ok = status == 0
        for name, expected_pct in expected.items():
            estimated_pct = estimates.get(name)
            if estimated_pct is None:
                print(f"  {name}: expected {expected_pct:.4f}, no percent_estimate")
                vector_ok = False
                continue
            abs_diff = abs(estimated_pct - expected_pct)
            rel_diff = abs_diff / abs(expected_pct) if expected_pct else abs_diff
            ok = abs_diff <= abs_tol + rel_tol * abs(expected_pct)
            vector_ok = vector_ok and ok
            total_abs_diff += abs_diff
            total_count += 1
            print(
                f"  {name}: expected {expected_pct:.4f}, estimated {estimated_pct:.4f}, "
                f"abs diff {abs_diff:.6f} {'OK' if ok else 'FAIL'}"
            )
        if not vector_ok:
            failures += 1

    print(f"\nSummary: {len(vectors) - failures}/{len(vectors)} vectors within tolerance "
          f"(rel={rel_tol}, abs={abs_tol})")
    if total_count:
        print(f"Mean absolute difference over all ingredients: {total_abs_diff / total_count:.6f} percentage points")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
