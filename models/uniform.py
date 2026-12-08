#!/usr/bin/python3
"""
*.py < input JSON product > output JSON product

Baseline: equal shares for the ingredients of each level (sub-ingredients split their parent's share equally),
as the "uniform" baseline of the Eaternity benchmark.
"""

import json
import sys


def set_equal_shares(ingredients, total=100.0):
    share = total / len(ingredients) if ingredients else 0
    for ingredient in ingredients:
        ingredient["percent_estimate"] = share
        ingredient["quantity_estimate"] = share
        if ingredient.get("ingredients"):
            set_equal_shares(ingredient["ingredients"], share)


product = json.load(sys.stdin)
set_equal_shares(product.get("ingredients") or [])
print(json.dumps(product, indent=4, ensure_ascii=False))
