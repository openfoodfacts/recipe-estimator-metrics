#!/usr/bin/python3
"""
impact_metric.py --models m1,m2,... --test-sets t1,t2,... [--indicator agriculture_co2|total_co2|ef_score]

Accuracy of the estimated recipes on an environmental impact scale, like the headline metric of Clark et al. (2022, PNAS):
for each product, the impact per kg is computed with the declared percents ("known impact") and with the estimated
percents ("estimated impact"), and we report the ratio estimated / known:
- mean relative difference (%), mean log2 ratio
- share of products within 10% and 25% of the known impact, and outside [2/3, 3/2] and [1/2, 2]

Impact factors, eligibility rules (complete declared recipes, >= 75% of the mass matched to a factor) and impacts:
see scripts/impact.py, shared with compute_metrics.py, which stores the same metrics in each result product
(ingredients_metrics.impact) and summary_table.py, which reports them. Indicators: see impact.INDICATORS.
Products with inconsistent specified percents are skipped, as in compute_metrics.py.
Products are compared on the same set for all models (paired).
"""

import argparse
import json
import os

import numpy as np

from impact import INDICATORS, agribalyse_version, compute_impact_metrics, load_factors
from label_basis import get_problems


def read_test_set_config(test_set):
    path = f"test-sets/input/{test_set}/test_set_config.conf"
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {}


def product_ratio(input_product, resulting_product, test_set_config, indicator):
    """Return estimated / known impact for products that are eligible for the impact ratio (see impact.py), else None"""
    if get_problems(input_product, test_set_config):
        return None
    metrics = compute_impact_metrics(input_product, resulting_product, test_set_config, indicators=[indicator]).get(indicator) or {}
    return metrics["ratio"] if metrics.get("eligible") else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", required=True)
    parser.add_argument("--labels")
    parser.add_argument("--test-sets", required=True)
    parser.add_argument("--indicator", default="agriculture_co2", choices=list(INDICATORS))
    args = parser.parse_args()
    models = args.models.split(",")
    labels = args.labels.split(",") if args.labels else models
    factors = load_factors(args.indicator)

    print(f"Indicator: {args.indicator}, AGRIBALYSE {agribalyse_version()} ({len(factors)} CIQUAL codes)\n")
    print("| Test set | Model | Products | Mean difference (%) [95% CI] | Mean log2 ratio | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |")
    print("|---|---|---|---|---|---|---|---|---|")
    rng = np.random.default_rng(42)
    for test_set in args.test_sets.split(","):
        ratios = {}
        test_set_config = read_test_set_config(test_set)
        for model in models:
            path = f"test-sets/results/{model}/{test_set}"
            ratios[model] = {}
            for file_name in os.listdir(path):
                if not file_name.endswith(".json") or file_name == "results_summary.json":
                    continue
                input_path = f"test-sets/input/{test_set}/{file_name}"
                if not os.path.exists(input_path):
                    continue
                with open(input_path) as f:
                    input_product = json.load(f)
                with open(os.path.join(path, file_name)) as f:
                    resulting_product = json.load(f)
                ratio = product_ratio(input_product, resulting_product, test_set_config, args.indicator)
                if ratio is not None:
                    ratios[model][file_name] = ratio
        codes = set.intersection(*(set(r) for r in ratios.values()))
        for model, label in zip(models, labels):
            r = np.array([ratios[model][code] for code in sorted(codes)])
            difference = (r - 1) * 100
            bootstrap = [rng.choice(difference, len(difference)).mean() for _ in range(2000)]
            print(f"| {test_set} | {label} | {len(r)} | {difference.mean():+.1f} [{np.percentile(bootstrap, 2.5):+.1f}, {np.percentile(bootstrap, 97.5):+.1f}] "
                  f"| {np.mean(np.log2(np.maximum(r, 1e-6))):+.3f} | {100 * np.mean(np.abs(r - 1) <= 0.10):.1f}% | {100 * np.mean(np.abs(r - 1) <= 0.25):.1f}% "
                  f"| {100 * np.mean((r < 2 / 3) | (r > 1.5)):.1f}% | {100 * np.mean((r < 0.5) | (r > 2)):.1f}% |")


if __name__ == "__main__":
    main()
