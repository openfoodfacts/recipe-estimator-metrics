#!/usr/bin/python3
"""
clean_input_test_sets.py [paths of one or more input test sets]

This script will go through each product JSON file of the specified input test sets to:
- Remove the API v3 wrapping structure around the product data, if present
- Remove fields that are not relevant to the recipe calculation
- Pretty print the resulting JSON structure for easy inspection of diffs

Example:

./scripts/clean_input_test_sets.py test-sets/input/fr-les-mousquetaires-all-specified

"""

import json
import sys
import os

from provenance import refresh_manifest

# Whitelist approach to keep only fields that may be relevant to recipe calculations
# If we need to add a field later on, we can always fetch it back with its barcode
# use * as wildcard
def filter_fields(data):
    # Note: we keep the ingredients structure as-is if it exists
    # if it doesn't exit, we will also need to run analyze_ingredients_for_input_test_sets
    whitelist = [
        "code",
        "allergens",
        "product_name",
        "brands",
        "brands_tags",
        "lang",
        "ingredients",
        "ingredients_text",
        "ingredients_lc",
        "ingredients_percent_analysis",
        "ingredients_without_ciqual_codes",
        "ingredients_without_ciqual_codes_n",
        "ingredients_without_ecobalyse_ids",
        "ingredients_without_ecobalyse_ids_n",
        "lc",
        "nutriments",
        "misc_tags",
        "categories_tags",
        "labels_tags",
        "countries_tags",
        "percent_ingredients_with_ciqual_code",
        "percent_ingredients_with_ciqual_or_proxy_code",
        "schema_version",
        "specific_ingredients",
        "last_modified_t",
        "unique_scans_n",
    ]
    return {k: v for k, v in data.items() if k in whitelist}

if __name__ == "__main__":
    # Print usage
    if len(sys.argv) < 1:
        print("Usage: clean_input_test_sets.py [paths of one or more input test sets]")
        sys.exit(1)

    # Go through each input test set directory
    for test_set_name in sys.argv[1:] if len(sys.argv) > 1 else sorted(os.listdir('test-sets/input')) :
        # If we have a test set path instead of a test set name, use the last component of the path as the test set name
        if "test-sets/input/" in test_set_name:
            test_set_name = test_set_name.split("test-sets/input/")[-1]
        print(f"Cleaning: {test_set_name}")
        test_set_path = 'test-sets/input/' + test_set_name 

        # Go through each JSON file in the input test set directory
        for path in [test_set_path + "/" + f for f in os.listdir(test_set_path) if f.endswith(".json")]:

            with open(path, "r") as f:
                data = json.load(f)

            # Remove the API v3 wrapping structure around the product data, if present
            if "product" in data:
                data = data["product"]

            # Remove fields that are not relevant to the recipe calculation
            data = filter_fields(data)

            # Pretty save the resulting JSON structure over the input file for easy inspection of diffs
            with open(path, "w") as f:
                json.dump(data, f,  indent=4, ensure_ascii=False, sort_keys=True)

        # New version of the test set if the content changed (see provenance.py)
        refresh_manifest(test_set_path, "fields removed by clean_input_test_sets.py")
