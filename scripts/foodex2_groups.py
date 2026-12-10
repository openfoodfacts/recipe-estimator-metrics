#!/usr/bin/python3
"""
FoodEx2 groups (EFSA exposure hierarchy, levels L1 and L2) of products, from their Open Food Facts categories.

The data file (data/foodex2_categories.json.gz, built by build_foodex2_groups.py) has the parents of all categories
of the Open Food Facts categories taxonomy, the foodex2_code property of the categories that have one,
and the L1 and L2 groups of each of these FoodEx2 codes.

For a product:
1. all the parents of its categories are added, with the current taxonomy (the stored categories_tags can come
   from an older version of the taxonomy)
2. among these categories, the ones with a FoodEx2 code are kept, and the most specific ones are used
   (deepest in the categories taxonomy): a product in a category without a code gets the code of its nearest
   parent category with one (e.g. a chocolate bar category without a code gets the code of en:chocolates)
3. the groups are the L1 (or L2) groups of these FoodEx2 codes. A product can be in several groups if its most
   specific categories with a code are in different branches with the same depth.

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


def _depth(tag, categories, cache):
    """Length of the longest path from the category to a root category of the taxonomy"""
    if tag in cache:
        return cache[tag]
    cache[tag] = 0  # protection against cycles
    parents = [parent for parent in categories.get(tag, []) if parent in categories]
    cache[tag] = 1 + max((_depth(parent, categories, cache) for parent in parents), default=0)
    return cache[tag]


_depth_cache = {}


def get_foodex2_codes(categories_tags, data=None):
    """Return the FoodEx2 codes of the most specific categories of the product that have one"""
    data = data or load_data()
    categories = data["categories"]
    codes = data["foodex2_codes"]
    cache = _depth_cache if data is load_data() else {}
    closure = set()
    stack = [tag for tag in (categories_tags or []) if tag in categories]
    while stack:
        tag = stack.pop()
        if tag in closure:
            continue
        closure.add(tag)
        stack.extend(parent for parent in categories.get(tag, []) if parent in categories)
    coded = [tag for tag in closure if tag in codes]
    if not coded:
        return []
    depths = {tag: _depth(tag, categories, cache) for tag in coded}
    deepest = max(depths.values())
    return sorted({codes[tag] for tag in coded if depths[tag] == deepest})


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
