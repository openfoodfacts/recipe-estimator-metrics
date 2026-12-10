#!/usr/bin/python3
"""
FoodEx2 groups (EFSA exposure hierarchy, levels L1 and L2) of products, from their Open Food Facts categories.

The data file (data/foodex2_categories.json.gz, built by build_foodex2_groups.py) has the parents of all categories
of the Open Food Facts categories taxonomy, the foodex2_code property of the categories that have one,
and the L1 and L2 groups of each of these FoodEx2 codes.

For a product:
1. all the parents of its categories are added, with the current taxonomy (the stored categories_tags can come
   from an older version of the taxonomy)
2. among these categories, the ones with a FoodEx2 code are kept, except the parents of another one: a product in a
   category without a code gets the code of its nearest parent category with one (e.g. a chocolate bar category
   without a code gets the code of en:chocolates)
3. if several remain (categories in different branches of the taxonomy, e.g. en:meals and en:potatoes-and-their-products),
   the ones with the most specific FoodEx2 term (highest level in the FoodEx2 hierarchy) are used, and the product
   is in all their groups if they have the same level

Products without any category with a FoodEx2 code are unclassified (empty list of groups).
"""

import functools
import gzip
import json
import os

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "foodex2_categories.json.gz")


@functools.lru_cache(maxsize=1)
def load_data(path=DATA_PATH):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def _ancestors(tag, categories, cache):
    """All the parents of the category, recursively"""
    if tag not in cache:
        cache[tag] = set()  # protection against cycles
        result = set()
        for parent in categories.get(tag, []):
            if parent in categories:
                result.add(parent)
                result |= _ancestors(parent, categories, cache)
        cache[tag] = result
    return cache[tag]


_ancestors_cache = {}


def get_foodex2_codes(categories_tags, data=None):
    """Return the FoodEx2 codes of the most specific categories of the product that have one"""
    cache = _ancestors_cache if data is None else {}
    data = data or load_data()
    categories = data["categories"]
    codes = data["foodex2_codes"]
    terms = data["terms"]
    closure = set()
    for tag in categories_tags or []:
        if tag in categories:
            closure.add(tag)
            closure |= _ancestors(tag, categories, cache)
    coded = [tag for tag in closure if tag in codes]
    parents = set()
    for tag in coded:
        parents |= _ancestors(tag, categories, cache)
    leaves = [tag for tag in coded if tag not in parents]
    if not leaves:
        return []
    levels = {tag: terms.get(codes[tag], {}).get("level", 0) for tag in leaves}
    highest = max(levels.values())
    return sorted({codes[tag] for tag in leaves if levels[tag] == highest})


def get_foodex2_groups(categories_tags, level="l1", data=None):
    """Return the names of the FoodEx2 groups (level "l1" or "l2") of the product, empty if unclassified"""
    data = data or load_data()
    terms = data["terms"]
    groups = []
    for code in get_foodex2_codes(categories_tags, data):
        term = terms.get(code)
        if term and term[level + "_name"] not in groups:
            groups.append(term[level + "_name"])
    return groups
