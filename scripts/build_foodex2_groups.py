#!/usr/bin/python3
"""
build_foodex2_groups.py [FoodEx2 terms JSON] [Open Food Facts categories taxonomy JSON] [output .json.gz]

Builds the data file used by foodex2_groups.py to classify products in the FoodEx2 exposure hierarchy (EFSA):

- categories: parents of every category of the Open Food Facts categories taxonomy
- foodex2_codes: the foodex2_code property of the categories that have one
- terms: for each FoodEx2 code used in the taxonomy, its name, level, and its L1 and L2 groups in the exposure hierarchy

The categories taxonomy only gives the FoodEx2 term that best fits each category, at any level of the hierarchy.
The L1 and L2 groups come from the exposure hierarchy code of the term (expoHierarchyCode, e.g. Z0001.0001.0001.0004.0009:
L1 = Z0001, L2 = Z0001.0001).

Inputs:
- FoodEx2 terms (MTX catalogue), as a JSON list of {code, name, expoHierarchyCode, level}, e.g. the fx.json file of
  openfoodfacts-server projects/foodture/foodex2_mapping/work
- categories taxonomy: https://static.openfoodfacts.org/data/taxonomies/categories.json

Example:

./scripts/build_foodex2_groups.py ~/openfoodfacts-server/projects/foodture/foodex2_mapping/work/fx.json categories.json scripts/data/foodex2_categories.json.gz
"""

import datetime
import gzip
import json
import sys


def main():
    fx_path, categories_path, output_path = sys.argv[1:4]
    with open(fx_path) as f:
        fx = json.load(f)
    with open(categories_path) as f:
        taxonomy = json.load(f)

    by_code = {term["code"]: term for term in fx}
    by_hierarchy = {term["expoHierarchyCode"]: term for term in fx if term.get("expoHierarchyCode")}

    categories = {tag: entry.get("parents", []) for tag, entry in taxonomy.items()}
    foodex2_codes = {tag: entry["foodex2_code"]["en"] for tag, entry in taxonomy.items() if "foodex2_code" in entry}

    terms = {}
    missing = []
    for code in sorted(set(foodex2_codes.values())):
        term = by_code.get(code)
        if not term or not term.get("expoHierarchyCode"):
            missing.append(code)
            continue
        segments = term["expoHierarchyCode"].split(".")
        l1 = by_hierarchy[segments[0]]
        l2 = by_hierarchy[".".join(segments[:2])] if len(segments) >= 2 else term
        terms[code] = {
            "name": term["name"],
            "level": int(term["level"]),
            "l1": l1["code"],
            "l1_name": l1["name"],
            "l2": l2["code"],
            "l2_name": l2["name"],
        }

    data = {
        "generated": datetime.date.today().isoformat(),
        "sources": {"foodex2": fx_path.split("/")[-1], "categories": categories_path.split("/")[-1]},
        "categories": categories,
        "foodex2_codes": foodex2_codes,
        "terms": terms,
    }
    with gzip.open(output_path, "wt", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True)

    print(f"{len(categories)} categories, {len(foodex2_codes)} with a FoodEx2 code, {len(terms)} FoodEx2 terms "
          f"in {len({term['l1'] for term in terms.values()})} L1 groups")
    if missing:
        print(f"FoodEx2 codes not found in the exposure hierarchy: {', '.join(missing)}", file=sys.stderr)


if __name__ == "__main__":
    main()
