import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

from foodex2_groups import get_foodex2_codes, get_foodex2_groups

# Small taxonomy: en:snacks > en:sweet-snacks > en:chocolates > en:dark-chocolates > en:dark-chocolate-bars
# and en:spreads > en:sweet-spreads > en:chocolate-spreads (chocolate spreads are also chocolates)
DATA = {
    "categories": {
        "en:snacks": [],
        "en:sweet-snacks": ["en:snacks"],
        "en:chocolates": ["en:sweet-snacks"],
        "en:dark-chocolates": ["en:chocolates"],
        "en:dark-chocolate-bars": ["en:dark-chocolates"],
        "en:spreads": [],
        "en:sweet-spreads": ["en:spreads"],
        "en:chocolate-spreads": ["en:sweet-spreads", "en:chocolates"],
        "en:yogurts": [],
        "en:spicy-sauces": ["en:spreads"],
    },
    "foodex2_codes": {"en:chocolates": "A0EQD", "en:dark-chocolates": "A034G", "en:sweet-spreads": "A0BXX", "en:spicy-sauces": "A0SPS"},
    "terms": {
        "A0EQD": {"name": "Chocolate and similar", "level": 3, "l1": "Z0011", "l1_name": "Sugar and confectionery", "l2": "Z0011.0002", "l2_name": "Confectionery including chocolate"},
        "A034G": {"name": "Dark chocolate", "level": 5, "l1": "Z0011", "l1_name": "Sugar and confectionery", "l2": "Z0011.0002", "l2_name": "Confectionery including chocolate"},
        "A0SPS": {"name": "Spicy sauces", "level": 5, "l1": "Z0020", "l1_name": "Seasoning, sauces and condiments", "l2": "Z0020.0002", "l2_name": "Sauces"},
        "A0BXX": {"name": "Sweet spreads", "level": 2, "l1": "Z0020", "l1_name": "Seasoning, sauces and condiments", "l2": "Z0020.0003", "l2_name": "Spreads"},
    },
}


def test_most_specific_category_with_a_code():
    assert get_foodex2_codes(["en:dark-chocolates", "en:chocolates"], DATA) == ["A034G"]


def test_code_inherited_from_nearest_parent():
    # en:dark-chocolate-bars has no code: the code of en:dark-chocolates is used, parents are added with the taxonomy
    assert get_foodex2_codes(["en:dark-chocolate-bars"], DATA) == ["A034G"]
    assert get_foodex2_groups(["en:dark-chocolate-bars"], "l1", DATA) == ["Sugar and confectionery"]


def test_several_branches_most_specific_foodex2_term():
    # en:chocolate-spreads is in en:chocolates (FoodEx2 level 3) and en:sweet-spreads (level 2): the level 3 term is used
    assert get_foodex2_codes(["en:chocolate-spreads"], DATA) == ["A0EQD"]


def test_several_branches_same_level():
    # en:dark-chocolates (level 5) and en:spicy-sauces (level 5): the product is in both groups
    assert get_foodex2_groups(["en:dark-chocolates", "en:spicy-sauces"], "l1", DATA) == ["Sugar and confectionery", "Seasoning, sauces and condiments"]


def test_unclassified():
    assert get_foodex2_groups(["en:yogurts", "en:unknown-category"], "l1", DATA) == []
    assert get_foodex2_groups([], "l1", DATA) == []


def test_real_data():
    assert get_foodex2_groups(["en:yogurts"]) == ["Milk and dairy products"]
    assert get_foodex2_groups(["en:apple-cakes"], "l2") == ["Fine bakery wares"]
