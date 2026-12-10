#!/usr/bin/python3
"""
run_api_on_input_test_sets.py --port PORT [--options JSON] [--threads N] [--endpoint PATH] results_name test_set [test_set ...]

Faster equivalent of run_model_on_input_test_sets_parallel.py for the Recipe Estimator API: the same preparation of the
input products (specified percents and specified quantities hidden), but the API is called directly from a thread pool
instead of starting one wrapper process per product. The number of threads limits the number of concurrent requests
(the CPU used is limited by the number of workers of the API server).

--options is passed as the "options" field of the API request. --endpoint defaults to the cvxpy estimator.

Example (Recipe Estimator API started on port 5521):

./scripts/run_api_on_input_test_sets.py --port 5521 --threads 4 recipe_estimator_cvxpy fr-2026-specified en-2026-specified
"""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from compute_metrics import compute_metrics_for_test_set
from specified_quantities import hide_specified_quantities
from provenance import write_run_metadata


def remove_percent_fields(ingredients):
    # Same as run_model_on_input_test_sets_parallel.py
    for ingredient in ingredients:
        if "percent" in ingredient:
            ingredient["percent_hidden"] = ingredient["percent"]
        for field in ["percent", "percent_min", "percent_max", "percent_estimate"]:
            ingredient.pop(field, None)
        if "ingredients" in ingredient and isinstance(ingredient["ingredients"], list):
            remove_percent_fields(ingredient["ingredients"])
    return ingredients


def process_product(session, url, options, path, result_path):
    with open(path, "r") as f:
        input_product = json.load(f)
    if "ingredients" not in input_product:
        return "skipped"
    input_product["ingredients"] = remove_percent_fields(input_product["ingredients"])
    hide_specified_quantities(input_product)
    try:
        response = session.post(url, json={"product": input_product, "options": options}, timeout=600)
        product = response.json().get("product", {})
    except Exception as e:
        print(f"{path}: {e}", file=sys.stderr)
        return "error"
    if not product or product.get("recipe_estimator", {}).get("status", 0) != 0:
        print(f"{path}: estimation failed", file=sys.stderr)
        return "error"
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(product, f, indent=4, ensure_ascii=False, sort_keys=True)
    return "ok"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5521)
    parser.add_argument("--endpoint", default="/api/v3/estimate_recipe_cvxpy")
    parser.add_argument("--options", default="{}")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("results")
    parser.add_argument("test_sets", nargs="+")
    args = parser.parse_args()

    url = f"http://localhost:{args.port}{args.endpoint}"
    options = json.loads(args.options)
    results_path = args.results if "/" in args.results else "test-sets/results/" + args.results

    for test_set_name in args.test_sets:
        test_set_name = test_set_name.rstrip("/").split("test-sets/input/")[-1]
        start = time.time()
        test_set_path = "test-sets/input/" + test_set_name
        os.makedirs(os.path.join(results_path, test_set_name), exist_ok=True)
        paths = sorted(f for f in os.listdir(test_set_path) if f.endswith(".json"))
        session = requests.Session()
        with ThreadPoolExecutor(max_workers=args.threads) as executor:
            statuses = list(executor.map(
                lambda f: process_product(session, url, options, os.path.join(test_set_path, f), os.path.join(results_path, test_set_name, f)),
                paths,
            ))
        print(f"{results_path} {test_set_name}: {statuses.count('ok')} ok, {statuses.count('error')} errors, {time.time() - start:.0f} s", flush=True)
        compute_metrics_for_test_set(results_path, test_set_name)
        # Test set version, estimator version and dates of the run (see provenance.py).
        # The estimator commit is read from RECIPE_ESTIMATOR_DIR: check that it is the checkout served on the port.
        write_run_metadata(results_path, test_set_name, "recipe_estimator_api", start,
                           extra={"api": {"url": url, "options": options, "threads": args.threads}})


if __name__ == "__main__":
    main()
