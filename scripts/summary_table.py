#!/usr/bin/python3
"""
summary_table.py --models [model results,...] --test-sets [test set,...] [--labels label,...] [--output file.md]

Writes markdown tables comparing models on test sets, with the units and statistics needed to report
the accuracy of the models (e.g. in the FOODTURE deliverable), computed from the metrics stored
in each result product by compute_metrics.py:

- error per product: sum over the declared percents of the product (recipe share basis, see label_basis.py)
  of |estimated recipe share - declared percent|, in percentage points (pp)
- error per declared value: the same, divided by the number of declared percents of the product

Statistics are computed on the products that have a recipe share metric for all the compared models (paired comparison):
mean with a 95% bootstrap confidence interval, median, 90th percentile, mean per declared value,
and the mean paired difference with the first model (the baseline) with its 95% bootstrap confidence interval.

A second table gives the mean error per product for each category group (see category_groups.py),
with the categories of the input products, and the mean number of declared percents per product of each group:
on partial labels, the error per product depends on it, so groups are only comparable on almost complete recipes.
A third table gives the mean error per product for each FoodEx2 L1 group of the EFSA exposure hierarchy
(see foodex2_groups.py), with a 95% bootstrap confidence interval for the last model.

The output starts with a provenance section (see provenance.py and docs/test-set-versioning.md): versions and content hashes
of the test sets, and for each run the test set version it used, the estimator version and the model wrapper,
with warnings when the compared runs used different versions of a test set.

Impact section (--sections impact), for each indicator, from the impact metrics stored by compute_metrics.py (see impact.py):
- B, impact-weighted share error: sum over the declared percents of |estimated - declared share| x impact factor,
  in indicator units per kg of product; mean [95% CI], median, P90, paired difference vs. the baseline
- on complete declared recipes with >= 75% of the mass matched to an impact factor: B relative (B / declared impact),
  and the impact ratio estimated / declared impact (A, Clark et al. 2022): mean |ln ratio|, mean signed relative difference,
  % of products within 10% and 25%, % outside [2/3, 3/2] and [1/2, 2]

Example:

./scripts/summary_table.py --models product_opener_20261207,cvxpy_pass1_20261207,glop_20261207,cvxpy_20261207 \
    --labels "Ordering only (Product Opener)","CVXPY Pass 1 only","GLOP","CVXPY" \
    --test-sets fr-2026-specified,en-2026-specified --output docs/summary-20261207.md

./scripts/summary_table.py --sections impact --models ... --test-sets ... --output docs/summary-impact-20261208.md
"""

import argparse
import json
import os
import sys

import numpy as np

from category_groups import category_groups, get_category_groups
from foodex2_groups import get_foodex2_groups
import impact
from provenance import provenance_section

BOOTSTRAP_SAMPLES = 2000
rng = np.random.default_rng(42)
# Separate generator for the impact section, so that the share tables do not depend on the sections
impact_rng = np.random.default_rng(42)


def read_product_errors(results_path):
    """Return {code: (total recipe share difference, number of values)} for the products of a result test set"""
    errors = {}
    for file_name in os.listdir(results_path):
        if not file_name.endswith(".json") or file_name == "results_summary.json":
            continue
        with open(os.path.join(results_path, file_name)) as f:
            product = json.load(f)
        recipe_share = ((product.get("ingredients_metrics") or {}).get("label_basis") or {}).get("recipe_share") or {}
        if recipe_share.get("number_of_values", 0) > 0:
            errors[file_name[:-5]] = (recipe_share["total_difference"], recipe_share["number_of_values"])
    return errors


def read_product_impacts(results_path):
    """Return {code: impact metrics} (ingredients_metrics.impact) for the products of a result test set"""
    impacts = {}
    for file_name in os.listdir(results_path):
        if not file_name.endswith(".json") or file_name == "results_summary.json":
            continue
        with open(os.path.join(results_path, file_name)) as f:
            product = json.load(f)
        product_impact = (product.get("ingredients_metrics") or {}).get("impact")
        if product_impact:
            impacts[file_name[:-5]] = product_impact
    return impacts


def paired_rows(models, labels, values_by_model, value_format, scale=1):
    """Rows: mean [95% CI], median, P90, paired difference with the first model [95% CI]"""
    rows = []
    baseline = values_by_model[models[0]] * scale
    for model, label in zip(models, labels):
        values = values_by_model[model] * scale
        low, high = bootstrap_ci(values, impact_rng)
        if model == models[0]:
            difference = "(baseline)"
        else:
            d = values - baseline
            d_low, d_high = bootstrap_ci(d, impact_rng)
            difference = f"{d.mean():+{value_format}} [{d_low:+{value_format}}, {d_high:+{value_format}}]"
        rows.append(f"| {label} | {values.mean():{value_format}} [{low:{value_format}}, {high:{value_format}}] | {np.median(values):{value_format}} | "
                    f"{np.percentile(values, 90):{value_format}} | {difference} |")
    return rows


def impact_section(test_set, models, labels, indicators):
    impacts = {model: read_product_impacts(f"test-sets/results/{model}/{test_set}") for model in models}
    if not all(impacts.values()):
        return []
    first = next(iter(impacts[models[0]].values()))
    lines = [f"## {test_set}: environmental impact", "", f"AGRIBALYSE {first.get('agribalyse_version')}, through the CIQUAL codes of the ingredients and the AGRIBALYSE codes of the ingredients taxonomy (see scripts/impact.py).", ""]
    for indicator in indicators:
        config = impact.INDICATORS[indicator]
        unit = config["unit"]

        def get(model, code, key):
            return ((impacts[model].get(code) or {}).get(indicator) or {}).get(key)

        all_codes = set.intersection(*(set(model_impacts) for model_impacts in impacts.values()))
        b_codes = sorted(code for code in all_codes if all(get(model, code, "b_absolute") is not None for model in models))
        complete_codes = sorted(code for code in all_codes if all(get(model, code, "ratio") is not None for model in models))
        eligible_codes = [code for code in complete_codes if all(get(model, code, "eligible") for model in models)]
        if not b_codes:
            continue
        values_n = sum(get(models[0], code, "number_of_values") for code in b_codes)
        lines += [
            f"### {test_set}: {config['name']} ({unit})",
            "",
            f"**B, impact-weighted share error** ({unit}): sum over the declared percents of |estimated − declared share| × impact factor. "
            f"{len(b_codes)} products with {values_n} declared percents. Difference vs. baseline: paired (negative = better than baseline).",
            "",
            f"| Model | Mean B [95% CI] | Median | P90 | Difference vs. baseline [95% CI] |",
            "|---|---|---|---|---|",
        ]
        lines += paired_rows(models, labels, {model: np.array([get(model, code, "b_absolute") for code in b_codes]) for model in models}, ".3f")
        lines.append("")
        if not complete_codes:
            continue
        lines += [
            f"**Complete declared recipes** (all top level percents declared, or all but one): {len(complete_codes)} products; "
            f"{len(complete_codes) - len(eligible_codes)} excluded because ingredients with an impact factor make up < 75% of the declared mass "
            f"(for at least one model); **{len(eligible_codes)} eligible**.",
            "",
        ]
        if len(eligible_codes) < 2:
            continue
        ratios = {model: np.array([get(model, code, "ratio") for code in eligible_codes]) for model in models}
        lines += [
            "B relative = B on the complete top level recipe / declared impact (%), an upper bound of |estimated / declared impact − 1|.",
            "",
            "| Model | Mean B relative (%) [95% CI] | Median | P90 | Difference vs. baseline (pp) [95% CI] |",
            "|---|---|---|---|---|",
        ]
        lines += paired_rows(models, labels, {model: np.array([get(model, code, "b_relative") for code in eligible_codes]) for model in models}, ".1f", scale=100)
        lines += [
            "",
            "A, impact ratio = estimated / declared impact (Clark et al. 2022). |ln ratio| ≈ |relative difference| for small differences.",
            "",
            "| Model | Mean abs. ln ratio [95% CI] | Difference vs. baseline [95% CI] | Mean signed relative difference (%) [95% CI] | Within 10% | Within 25% | Outside [2/3, 3/2] | Outside [1/2, 2] |",
            "|---|---|---|---|---|---|---|---|",
        ]
        baseline_log = np.abs(np.log(np.maximum(ratios[models[0]], 1e-6)))
        for model, label in zip(models, labels):
            r = ratios[model]
            abs_log = np.abs(np.log(np.maximum(r, 1e-6)))
            low, high = bootstrap_ci(abs_log, impact_rng)
            if model == models[0]:
                difference = "(baseline)"
            else:
                d = abs_log - baseline_log
                d_low, d_high = bootstrap_ci(d, impact_rng)
                difference = f"{d.mean():+.3f} [{d_low:+.3f}, {d_high:+.3f}]"
            relative = (r - 1) * 100
            r_low, r_high = bootstrap_ci(relative, impact_rng)
            lines.append(f"| {label} | {abs_log.mean():.3f} [{low:.3f}, {high:.3f}] | {difference} | {relative.mean():+.1f} [{r_low:+.1f}, {r_high:+.1f}] | "
                         f"{100 * np.mean(np.abs(r - 1) <= 0.10):.1f}% | {100 * np.mean(np.abs(r - 1) <= 0.25):.1f}% | "
                         f"{100 * np.mean((r < 2 / 3) | (r > 1.5)):.1f}% | {100 * np.mean((r < 0.5) | (r > 2)):.1f}% |")
        lines.append("")
    return lines


def read_input_products(test_set):
    """Return {code: (categories, number of top level ingredients)} for the input products of a test set"""
    products = {}
    input_path = "test-sets/input/" + test_set
    for file_name in os.listdir(input_path):
        if file_name.endswith(".json"):
            with open(os.path.join(input_path, file_name)) as f:
                product = json.load(f)
            products[file_name[:-5]] = (product.get("categories_tags") or [], len(product.get("ingredients") or []))
    return products


def ingredients_bucket(top_n):
    if top_n <= 2:
        return "2"
    if top_n <= 4:
        return "3-4"
    if top_n <= 7:
        return "5-7"
    return "8 or more"


def bootstrap_ci(values, generator=None):
    values = np.asarray(values)
    if len(values) < 2:
        return (float("nan"), float("nan"))
    means = (generator or rng).choice(values, size=(BOOTSTRAP_SAMPLES, len(values)), replace=True).mean(axis=1)
    return tuple(np.percentile(means, [2.5, 97.5]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", required=True, type=lambda s: s.split(","), help="result directories in test-sets/results, the first one is the baseline")
    parser.add_argument("--labels", type=lambda s: s.split(","), help="display names of the models")
    parser.add_argument("--test-sets", required=True, type=lambda s: s.split(","))
    parser.add_argument("--min-group-products", type=int, default=10, help="minimum number of products to report a category group")
    parser.add_argument("--sections", default="share,impact", type=lambda s: s.split(","), help="sections to write: share (share error tables), impact (environmental impact tables)")
    parser.add_argument("--impact-indicators", type=lambda s: s.split(","), default=impact.get_indicators(), help=f"indicators of the impact section, among: {', '.join(impact.INDICATORS)}")
    parser.add_argument("--no-provenance", action="store_true", help="do not write the provenance section (test set versions, estimator versions, see provenance.py)")
    parser.add_argument("--output")
    args = parser.parse_args()
    labels = args.labels or args.models

    lines = []
    if not args.no_provenance:
        # Versions of the test sets and of the estimators of the runs, with warnings when runs used different test set versions
        lines, warnings = provenance_section(args.test_sets, args.models, labels)
        for warning in warnings:
            print("Warning: " + warning, file=sys.stderr)
    for test_set in args.test_sets:
        if "share" in args.sections:
            lines += share_section(test_set, args.models, labels, args.min_group_products)
        if "impact" in args.sections:
            lines += impact_section(test_set, args.models, labels, args.impact_indicators)

    output = "\n".join(lines) + "\n"
    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
    print(output)


def share_section(test_set, models, labels, min_group_products):
    lines = []
    errors = {model: read_product_errors(f"test-sets/results/{model}/{test_set}") for model in models}
    codes = sorted(set.intersection(*(set(model_errors) for model_errors in errors.values())))
    if not codes:
        return lines
    input_products = read_input_products(test_set)
    categories = {code: value[0] for code, value in input_products.items()}
    values_n = sum(errors[models[0]][code][1] for code in codes)
    baseline = np.array([errors[models[0]][code][0] for code in codes])

    lines += [
        f"## {test_set}",
        "",
        f"{len(codes)} products with {values_n} declared percents (recipe share basis), hidden from the models and compared to their estimates. "
        "Error per product = sum over the declared percents of the product of |estimated − declared| recipe share, in percentage points (pp). "
        f"95% confidence intervals from {BOOTSTRAP_SAMPLES} bootstrap samples. Difference vs. baseline: paired, on the same products (negative = better than baseline).",
        "",
        "| Model | Mean error per product (pp) [95% CI] | Median (pp) | P90 (pp) | Mean error per declared percent (pp) | Difference vs. baseline (pp) [95% CI] |",
        "|---|---|---|---|---|---|",
    ]
    model_values = {}
    for model, label in zip(models, labels):
        values = np.array([errors[model][code][0] for code in codes])
        model_values[model] = values
        low, high = bootstrap_ci(values)
        per_value = values.sum() / values_n
        if model == models[0]:
            difference = "(baseline)"
        else:
            d = values - baseline
            d_low, d_high = bootstrap_ci(d)
            difference = f"{d.mean():+.1f} [{d_low:+.1f}, {d_high:+.1f}]"
        lines.append(f"| {label} | {values.mean():.1f} [{low:.1f}, {high:.1f}] | {np.median(values):.1f} | "
                     f"{np.percentile(values, 90):.1f} | {per_value:.1f} | {difference} |")

    # Number of declared percents of each product: on partial labels, the error per product is a sum over the declared percents,
    # so it depends on how many percents are declared, and the errors of groups with different numbers of declared percents cannot be compared
    declared = np.array([errors[models[0]][code][1] for code in codes])
    comparability_note = ("The error per product is a sum over the declared percents of the product: groups with different numbers of declared percents per product "
                          "cannot be compared with each other on partial labels (on almost complete recipes, it covers the whole recipe).")
    lines += [
        "",
        f"### {test_set}: mean error per product (pp) by category group",
        "",
        f"Category groups with at least {min_group_products} products. A product can be in several groups. "
        "Products that lose moisture (biscuits, breads, crisps, dried products...) are mostly not on the recipe share basis and are reported with the specified quantities metrics. " + comparability_note,
        "",
        "| Category group | Products | Declared percents per product | " + " | ".join(labels) + " |",
        "|---|---|---|" + "---|" * len(labels),
    ]
    group_rows = []
    for group in list(category_groups) + ["other"]:
        indexes = [i for i, code in enumerate(codes) if group in (get_category_groups(categories.get(code)) or ["other"])]
        if len(indexes) < min_group_products:
            continue
        means = [model_values[model][indexes].mean() for model in models]
        group_rows.append((group, len(indexes), declared[indexes].mean(), means))
    for group, n, group_declared, means in sorted(group_rows, key=lambda row: -row[1]):
        best = min(round(mean, 1) for mean in means)
        cells = [(f"**{mean:.1f}**" if round(mean, 1) == best else f"{mean:.1f}") for mean in means]
        lines.append(f"| {group} | {n} | {group_declared:.1f} | " + " | ".join(cells) + " |")
    all_means = [model_values[model].mean() for model in models]
    lines.append(f"| all products | {len(codes)} | {declared.mean():.1f} | " + " | ".join(f"{mean:.1f}" for mean in all_means) + " |")

    # FoodEx2 L1 groups (EFSA exposure hierarchy), from the FoodEx2 codes of the categories taxonomy (see foodex2_groups.py)
    foodex2 = {code: get_foodex2_groups(categories.get(code)) for code in codes}
    last = models[-1]
    lines += [
        "",
        f"### {test_set}: mean error per product (pp) by FoodEx2 L1 group",
        "",
        "FoodEx2 L1 groups of the exposure hierarchy (EFSA), from the most specific categories of the product that have a FoodEx2 code "
        "in the Open Food Facts categories taxonomy (see foodex2_groups.py). Unweighted means. "
        f"Groups with fewer than {min_group_products} products are merged in \"smaller groups\". "
        f"A product can be in several groups. The 95% CI is given for {labels[-1]}. " + comparability_note,
        "",
        "| FoodEx2 L1 group | Products | Declared percents per product | " + " | ".join(labels) + f" | {labels[-1]} 95% CI |",
        "|---|---|---|" + "---|" * (len(labels) + 1),
    ]
    group_indexes = {}
    for i, code in enumerate(codes):
        for group in foodex2[code] or ["unclassified (no FoodEx2 code in the categories of the product)"]:
            group_indexes.setdefault(group, []).append(i)
    small = sorted({i for group, indexes in group_indexes.items() if len(indexes) < min_group_products and not group.startswith("unclassified") for i in indexes})
    rows = [(group, indexes) for group, indexes in group_indexes.items() if len(indexes) >= min_group_products and not group.startswith("unclassified")]
    rows.sort(key=lambda row: -len(row[1]))
    if small:
        small_groups = sorted(group for group, indexes in group_indexes.items() if len(indexes) < min_group_products and not group.startswith("unclassified"))
        rows.append((f"smaller groups ({'; '.join(small_groups)})", small))
    rows += [(group, indexes) for group, indexes in group_indexes.items() if group.startswith("unclassified")]
    for group, indexes in rows:
        means = [model_values[model][indexes].mean() for model in models]
        best = min(round(mean, 1) for mean in means)
        cells = [(f"**{mean:.1f}**" if round(mean, 1) == best else f"{mean:.1f}") for mean in means]
        low, high = bootstrap_ci(model_values[last][indexes])
        lines.append(f"| {group} | {len(indexes)} | {declared[indexes].mean():.1f} | " + " | ".join(cells) + f" | [{low:.1f}, {high:.1f}] |")
    lines.append(f"| all products | {len(codes)} | {declared.mean():.1f} | " + " | ".join(f"{mean:.1f}" for mean in all_means) + " | |")

    lines += [
        "",
        f"### {test_set}: mean error per product (pp) by number of top level ingredients",
        "",
        "| Top level ingredients | Products | Mean declared percents per product | " + " | ".join(labels) + " |",
        "|---|---|---|" + "---|" * len(labels),
    ]
    for bucket in ["2", "3-4", "5-7", "8 or more"]:
        indexes = [i for i, code in enumerate(codes) if ingredients_bucket(input_products.get(code, ([], 0))[1]) == bucket]
        if not indexes:
            continue
        declared = np.mean([errors[models[0]][codes[i]][1] for i in indexes])
        means = [model_values[model][indexes].mean() for model in models]
        best = min(round(mean, 1) for mean in means)
        cells = [(f"**{mean:.1f}**" if round(mean, 1) == best else f"{mean:.1f}") for mean in means]
        lines.append(f"| {bucket} | {len(indexes)} | {declared:.1f} | " + " | ".join(cells) + " |")
    lines.append("")
    return lines


if __name__ == "__main__":
    main()
