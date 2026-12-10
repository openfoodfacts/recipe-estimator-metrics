#!/usr/bin/python3
"""
category_distribution_from_jsonl.py [path to Open Food Facts JSONL dump] [output JSON]

Counts the products of an Open Food Facts JSONL export by category group (see category_groups.py),
for all products with an ingredients list of at least 2 ingredients, overall and for some countries.
Counts are also weighted by the number of unique scans, as a proxy of consumption.

The output is used as the reference distribution by specified_coverage.py, to check how representative
the products with most of their ingredients specified are.

Fields are extracted with regular expressions instead of decoding the JSON of each product,
as decoding the 4 million products of the export takes much longer.

Example:

./scripts/category_distribution_from_jsonl.py ~/recipe-estimator/ingredients_distributions/openfoodfacts-products-20261005.jsonl.gz candidates/category-distribution-20261005.json
"""

import collections
import gzip
import json
import re
import shutil
import subprocess
import sys
import time

from category_groups import get_category_groups

countries_of_interest = {
    "france": ["en:france"],
    "english_speaking": ["en:united-kingdom", "en:ireland", "en:united-states", "en:canada", "en:australia", "en:new-zealand"],
    "europe": ["en:france", "en:germany", "en:spain", "en:italy", "en:belgium", "en:netherlands", "en:switzerland", "en:austria",
               "en:poland", "en:portugal", "en:czech-republic", "en:sweden", "en:denmark", "en:finland", "en:norway",
               "en:ireland", "en:united-kingdom", "en:romania", "en:hungary", "en:greece", "en:croatia", "en:bulgaria",
               "en:slovakia", "en:slovenia", "en:luxembourg", "en:lithuania", "en:latvia", "en:estonia"],
}

list_regex = {field: re.compile(rb'"' + field.encode() + rb'":\[([^\]]*)\]') for field in ["categories_tags", "countries_tags"]}
number_regex = {field: re.compile(rb'"' + field.encode() + rb'":"?(\d+)') for field in ["ingredients_n", "unique_scans_n"]}


def get_list(line, field):
    match = list_regex[field].search(line)
    if not match:
        return []
    return [tag.decode("utf-8", "replace") for tag in re.findall(rb'"([^"]*)"', match.group(1))]


def get_number(line, field):
    match = number_regex[field].search(line)
    return int(match.group(1)) if match else 0


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    dump_path, output_path = sys.argv[1], sys.argv[2]

    if shutil.which("pigz"):
        lines = subprocess.Popen(["pigz", "-dc", dump_path], stdout=subprocess.PIPE).stdout
    else:
        lines = gzip.open(dump_path, "rb")

    scopes = ["world"] + list(countries_of_interest)
    products = {scope: collections.Counter() for scope in scopes}
    scans = {scope: collections.Counter() for scope in scopes}
    start_time = time.time()
    products_n = 0
    for line in lines:
        products_n += 1
        if products_n % 500000 == 0:
            print(f"{products_n} products read, {time.time() - start_time:.0f}s", flush=True)
        if get_number(line, "ingredients_n") < 2:
            continue
        countries = set(get_list(line, "countries_tags"))
        groups = get_category_groups(get_list(line, "categories_tags")) or ["other"]
        unique_scans = get_number(line, "unique_scans_n")
        for scope in scopes:
            if scope != "world" and not countries.intersection(countries_of_interest[scope]):
                continue
            products[scope]["_total"] += 1
            scans[scope]["_total"] += unique_scans
            for group in groups:
                products[scope][group] += 1
                scans[scope][group] += unique_scans

    with open(output_path, "w") as f:
        json.dump({"source": dump_path, "products_read": products_n, "products": products, "unique_scans": scans}, f, indent=2, sort_keys=True)
    print(f"Done: {products_n} products read, {time.time() - start_time:.0f}s, saved to {output_path}")


if __name__ == "__main__":
    main()
