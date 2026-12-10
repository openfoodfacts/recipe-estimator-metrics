#!/usr/bin/python3
"""
specified_coverage.py [path of candidates JSONL.gz] [category distribution JSON] [output markdown]

Measures how many products declare the percent of most of their ingredients, and in which categories they are,
to see if test sets of (almost) complete recipes would be representative of all products.

For each candidate (see extract_candidates_from_jsonl.py) that passes the basic test set criteria
(complete nutrition facts, at least 2 ingredients, at most 20% unknown ingredients), we compute on the top level ingredients:
- count coverage: share of the top level ingredients that have a specified percent
- mass coverage: sum of the specified percents of the top level ingredients
- effectively complete: all top level ingredients but at most one have a specified percent
  (the remaining one is then determined by the 100% total, for products that do not lose water)

The category groups of the products with a count coverage of 90% or more are compared to the category groups
of all products with an ingredients list (category distribution JSON, from category_distribution_from_jsonl.py),
by number of products and by number of unique scans.

Example:

./scripts/specified_coverage.py candidates/candidates-20261005.jsonl.gz candidates/category-distribution-20261005.json docs/specified-coverage-20261005.md
"""

import collections
import gzip
import json
import sys

from build_test_set import has_complete_nutrition, to_number
from category_groups import category_groups, get_category_groups
from category_distribution_from_jsonl import countries_of_interest

thresholds = [0.5, 0.75, 0.9, 1.0]


def coverage(product):
    top = product.get("ingredients") or []
    specified = [ingredient for ingredient in top if isinstance(ingredient.get("percent"), (int, float))]
    return {
        "top_n": len(top),
        "top_specified_n": len(specified),
        "count_coverage": len(specified) / len(top) if top else 0,
        "mass_coverage": sum(ingredient["percent"] for ingredient in specified),
        "effectively_complete": len(top) >= 2 and len(top) - len(specified) <= 1,
    }


def scopes_of(product):
    countries = set(product.get("countries_tags") or [])
    return ["world"] + [scope for scope, tags in countries_of_interest.items() if countries.intersection(tags)]


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    candidates_path, distribution_path, output_path = sys.argv[1:4]
    with open(distribution_path) as f:
        reference = json.load(f)

    scopes = ["world"] + list(countries_of_interest)
    eligible = collections.Counter()
    at_threshold = {threshold: collections.Counter() for threshold in thresholds}
    mass_90 = collections.Counter()
    effectively_complete = collections.Counter()
    groups_products = {scope: collections.Counter() for scope in scopes}
    groups_scans = {scope: collections.Counter() for scope in scopes}
    top_n_distribution = collections.Counter()

    with gzip.open(candidates_path, "rt", encoding="utf-8") as f:
        for line in f:
            product = json.loads(line)
            if not has_complete_nutrition(product, False):
                continue
            ingredients_n = to_number(product.get("ingredients_n"))
            if ingredients_n < 2 or to_number(product.get("unknown_ingredients_n")) > 0.2 * ingredients_n:
                continue
            c = coverage(product)
            if c["top_n"] < 2:
                continue
            product_scopes = scopes_of(product)
            for scope in product_scopes:
                eligible[scope] += 1
                for threshold in thresholds:
                    if c["count_coverage"] >= threshold:
                        at_threshold[threshold][scope] += 1
                if c["mass_coverage"] >= 90:
                    mass_90[scope] += 1
                if c["effectively_complete"]:
                    effectively_complete[scope] += 1
            if c["count_coverage"] >= 0.9:
                top_n_distribution[min(c["top_n"], 10)] += 1
                groups = get_category_groups(product.get("categories_tags")) or ["other"]
                for scope in product_scopes:
                    groups_products[scope]["_total"] += 1
                    groups_scans[scope]["_total"] += to_number(product.get("unique_scans_n"))
                    for group in groups:
                        groups_products[scope][group] += 1
                        groups_scans[scope][group] += to_number(product.get("unique_scans_n"))

    lines = [
        "# Products with most of their ingredients specified",
        "",
        f"Source: `{candidates_path}` (products with at least one specified percent) and `{distribution_path}` (all products).",
        "",
        "Eligible products: complete nutrition facts per 100 g, at least 2 top level ingredients, at most 20% unknown ingredients.",
        "Coverage is computed on the top level ingredients (percents parsed in the export, before re-parsing and consistency checks).",
        "",
        "## Number of products",
        "",
        "| Scope | All products with ingredients | Eligible with ≥1 specified | ≥50% | ≥75% | ≥90% | 100% | All but one specified | Specified sum ≥90% |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for scope in scopes:
        lines.append(f"| {scope} | {reference['products'][scope]['_total']} | {eligible[scope]} | "
                     + " | ".join(str(at_threshold[threshold][scope]) for threshold in thresholds)
                     + f" | {effectively_complete[scope]} | {mass_90[scope]} |")
    lines += ["", "Number of top level ingredients of products with ≥90% specified (10 = 10 or more): "
              + ", ".join(f"{n}: {count}" for n, count in sorted(top_n_distribution.items())), ""]

    for scope in ["world", "europe", "france", "english_speaking"]:
        lines += [
            f"## Category groups, {scope}",
            "",
            "Share of products (and of unique scans) in each category group, for products with ≥90% of their ingredients specified, "
            "and for all products with an ingredients list. Ratio = share in ≥90% specified / share in all products "
            "(> 1: over-represented, < 1: under-represented). A product can be in several groups.",
            "",
            "| Category group | ≥90% specified: products | share | all products: share | ratio | ≥90% specified: share of scans | all products: share of scans | ratio |",
            "|---|---|---|---|---|---|---|---|",
        ]
        ref_products = reference["products"][scope]
        ref_scans = reference["unique_scans"][scope]
        rows = []
        for group in list(category_groups) + ["other"]:
            share = groups_products[scope][group] / max(groups_products[scope]["_total"], 1)
            ref_share = ref_products.get(group, 0) / max(ref_products["_total"], 1)
            scan_share = groups_scans[scope][group] / max(groups_scans[scope]["_total"], 1)
            ref_scan_share = ref_scans.get(group, 0) / max(ref_scans["_total"], 1)
            rows.append((group, groups_products[scope][group], share, ref_share, scan_share, ref_scan_share))
        for group, n, share, ref_share, scan_share, ref_scan_share in sorted(rows, key=lambda row: -row[3]):
            ratio = f"{share / ref_share:.2f}" if ref_share else "-"
            scan_ratio = f"{scan_share / ref_scan_share:.2f}" if ref_scan_share else "-"
            lines.append(f"| {group} | {n} | {share:.1%} | {ref_share:.1%} | {ratio} | {scan_share:.1%} | {ref_scan_share:.1%} | {scan_ratio} |")
        lines.append("")

    with open(output_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
