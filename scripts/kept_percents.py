#!/usr/bin/python3
"""
Keep some of the percents specified on the label as input of the models.

By default, all specified percents are hidden from the models, and the models are evaluated on how well they estimate them.
In production, models also get the specified percents of some ingredients, and they need to:
- keep those specified percents in their estimates
- use them to better estimate the percents of the other ingredients

With a fraction of kept percents (e.g. 0.5), for each product, a deterministic selection (that depends only on the product
code, the position of the ingredient and a seed) of the specified percents is given to the models. At least one specified
percent is always hidden, so that every product can be evaluated (products with only one specified percent give none).

The selection is stored in the results directory of the test set (run_config.json), so that compute_metrics.py:
- evaluates the estimates of the hidden percents with the usual metrics (the kept percents are not ground truth)
- reports how well the kept percents are kept by the model (kept_percents in results_summary.json)

The same selection can also be applied to the results of a run where all percents were hidden
(keep_percents_given_to_model = false), to compare the estimates of the same hidden percents with and without
the kept percents as input.

Used by:
- run_model_on_input_test_sets.py and run_model_on_input_test_sets_parallel.py (--keep-percents=FRACTION)
- compute_metrics.py
"""

import hashlib
import json
import os

from specified_quantities import walk_with_paths

RUN_CONFIG_FILE = "run_config.json"


def select_kept_paths(product, fraction, seed=0):
    """Return the set of paths of the ingredients whose specified percent is given to the model"""
    if not fraction:
        return set()
    specified_paths = [path for path, ingredient in walk_with_paths(product.get("ingredients")) if isinstance(ingredient.get("percent"), (int, float))]
    if len(specified_paths) < 2:
        return set()

    def rank(path):
        key = f"{seed}:{product.get('code')}:{'.'.join(str(i) for i in path)}"
        return hashlib.sha1(key.encode("utf-8")).hexdigest()

    kept_n = min(round(len(specified_paths) * fraction), len(specified_paths) - 1)
    return set(sorted(specified_paths, key=rank)[:kept_n])


def parse_keep_percents_argument(argv):
    """Remove the --keep-percents=FRACTION and --keep-percents-seed=SEED arguments from argv, and return (fraction, seed)"""
    fraction = 0
    seed = 0
    for argument in list(argv):
        if argument.startswith("--keep-percents="):
            fraction = float(argument.split("=", 1)[1])
            argv.remove(argument)
        elif argument.startswith("--keep-percents-seed="):
            seed = int(argument.split("=", 1)[1])
            argv.remove(argument)
    return fraction, seed


def write_run_config(results_test_set_path, fraction, seed, given_to_model=True):
    with open(os.path.join(results_test_set_path, RUN_CONFIG_FILE), "w") as f:
        json.dump({"keep_percents_fraction": fraction, "keep_percents_seed": seed, "keep_percents_given_to_model": given_to_model}, f, indent=4)


def read_run_config(results_test_set_path):
    path = os.path.join(results_test_set_path, RUN_CONFIG_FILE)
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return {}


def restore_kept_percents(input_ingredients, model_ingredients, kept_paths):
    """Give back to the model the specified percents of the kept ingredients
    (model_ingredients is the structure where percent fields have been moved to percent_hidden)"""
    model_by_path = dict(walk_with_paths(model_ingredients))
    for path, ingredient in walk_with_paths(input_ingredients):
        if path in kept_paths and path in model_by_path:
            model_by_path[path]["percent"] = ingredient["percent"]
            model_by_path[path].pop("percent_hidden", None)
