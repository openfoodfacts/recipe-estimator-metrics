# Versioning of test sets and results

Every published result should be traceable to an exact version of the test set and an exact version of the estimator,
so that results stay comparable across estimator versions (a request from a FOODTURE reviewer).

This document covers:

1. results stay out of git: summaries and the commands to reproduce them are published instead
2. how test sets are versioned: a manifest in each test set, with a content hash
3. how runs record what they ran on: a `run.json` in each results directory
4. how summaries show it, and warn when compared runs used different versions of a test set

## 1. Results are not committed

`test-sets/results/` is in `.gitignore`. A full set of runs is about 15 GB locally: too big for git, and not needed to check a published result.
What we publish for each result:

- the summary tables (markdown, in `docs/`), with their provenance section (see 4)
- the command lines that produced them
- the test set versions (manifests, committed with the test sets) and the estimator versions (in the provenance section)

Raw results that need to be shared can be published as compressed archives attached to a GitHub release (see below).

### Results already tracked in git

`.gitignore` does not untrack files that are already in the index. `main` still tracks 105,577 files of results from 10 results directories plus 2 CSV files,
all committed between 2024 and May 2026:

| Results directory | Files | Size on disk | Size as .tar.zst (zstd -12) | Test sets | Last commit |
|---|---|---|---|---|---|
| cvxpy | 16,618 | 1.6 GB | 34 MB | 130 (fr-1000, fr-62, fr-les-mousquetaires, known-percent-*) | 2026-05-06 |
| cvxpy_known | 16,618 | 1.6 GB | 34 MB | 130 | 2026-05-26 |
| glop | 16,409 | 1.6 GB | 34 MB | 130 | 2026-04-24 |
| simple | 16,618 | 1.6 GB | 34 MB | 130 | 2026-04-24 |
| differential_evolution | 9,197 | 763 MB | 18 MB | 11 (fr-1000, world-1000, known-percent-france/united-kingdom, small sets) | 2026-04-24 |
| simple_po | 9,197 | 772 MB | 18 MB | 11 | 2026-04-24 |
| nnls | 8,808 | 757 MB | 18 MB | 11 | 2026-04-24 |
| product_opener | 10,052 | 105 MB | 6 MB | 11 | 2026-04-24 |
| pefap | 1,516 | 76 MB | 5 MB | 9 | 2026-04-24 |
| unconstrained_nnls | 544 | 58 MB | 1.4 MB | 1 (known-percent-united-kingdom) | 2026-04-24 |
| products_stats.csv, model_stats.csv | 2 | 3.7 MB | | | 2026-05-26 |
| **total** | **105,579** | **8.9 GB** | **~200 MB** | | |

The git pack of the repository is 1.09 GB, most of it these results.

What reads the tracked results:

- no CI (there is no `.github` directory), no test, and no document links to a result file
- `README.md` says that "the test-sets/results directory contains the results of some models and some test sets" (updated)
- `compute_metrics_for_model_on_test_sets.py` and `compute_product_metrics_for_all_models.py` go through all the directories of `test-sets/results`: they work the same on local untracked results
- `models/pefap_estimator_localhost.py` writes a debug file in `test-sets/results/pefap_estimator/`: still works, the file is ignored
- the recipe-estimator repository reads `../recipe-estimator-metrics/test-sets/input` (product.py), not the results
- the EFSA document of PR #32 already says its results are not in `test-sets/results/`

So ignoring or untracking the results breaks nothing.

The tracked results are not good references for new results: they have no `run.json`, the estimator versions that produced them are not recorded,
and the test set versions they used can only be guessed from commit dates. The current reference results are the 2026 test sets
(fr-2026-specified, en-2026-specified, water-loss-*, with-cheese), which have no tracked results.

Options:

| Option | Pros | Cons |
|---|---|---|
| Keep them tracked | nothing to do | every clone downloads 1 GB; new runs in the same directories show as modified files (`.gitignore` does not apply to tracked files), so they can be committed by mistake |
| Remove them from the index (`git rm -r --cached test-sets/results`) | clean status, nothing big committed again | still in the history (clones stay 1 GB unless the history is rewritten); **pulling the commit deletes the files from the working trees of other checkouts** (untracked newer results are kept) |
| Keep a few reference runs | small examples of result files | they are not reference results (unknown versions, old test sets), and the directories stay half tracked |
| Publish compressed archives as release assets | the old results stay downloadable (~200 MB in total, one archive per directory), with a stable URL | one-off manual step |
| Rewrite the history (git filter-repo) | small clones | changes every commit id, breaks forks and open PRs: not worth it |

**Recommendation:** publish the 10 directories as `.tar.zst` assets of a GitHub release (e.g. `results-2026-05`), with a note that they predate run metadata,
then remove `test-sets/results/` from the index in a separate PR, with a warning in the PR description to back up local results before pulling.
Do not rewrite the history. The results are removed from the index in a separate PR (`claude/untrack-results`).

```bash
# archives (one per results directory, from a checkout of main)
for model in cvxpy cvxpy_known differential_evolution glop nnls pefap product_opener simple simple_po unconstrained_nnls; do
    git ls-files -z test-sets/results/$model | tar --null -cf - -T - | zstd -T0 -12 > results-2026-05-$model.tar.zst
done
# then, in a separate PR
git rm -r --cached --quiet test-sets/results
```

## 2. Versions of the test sets

### Options

| Option | Records automatically | Identifies the exact inputs | Survives a rebuild or a re-parse | Readable by scripts | Notes |
|---|---|---|---|---|---|
| Manifest file per test set (version, source, build options, Product Opener commit, product count, content hash) | yes, written by the scripts that build or change test sets | yes (hash) | yes, with the history of versions | yes | chosen |
| README per test set | partly (build_test_set.py already writes one) | no | no, overwritten | no (free text) | kept for humans |
| Git tags | no, manual | yes, for the whole repository | yes | through git only | one tag for 136 test sets; useless for uncommitted test sets (e.g. foodDB, which cannot be committed); good for benchmark snapshots |
| Hash computed at run time only | yes | yes | no meaning without a registry | yes | no source, options or human readable version |
| DVC / git LFS / Zenodo | depends | yes | yes | yes | new tooling; Zenodo DOIs are worth it for the final FOODTURE deliverable |

**Decision:** a manifest per test set, plus the content hash computed again at run time and saved in the results.
The hash at run time is what makes results traceable even if a manifest is not up to date:
a run records the hash of what it actually read, and the manifest (or its history) maps that hash to a version, source and build command.
Git tags can be added for published benchmark snapshots (e.g. `benchmark-2026-12`), but are not needed.

### Manifest: `test-sets/input/<test set>/test_set_manifest.conf`

JSON. The `.conf` extension (like `test_set_config.conf`) keeps it out of the scripts that read all the `*.json` files of a test set as products.

```json
{
    "schema_version": 1,
    "name": "fr-2026-specified",
    "version": "2026-11-05",
    "content_hash": "sha256:4249ce1d70fe6dcf...",
    "product_count": 1500,
    "description": "Recent products sold in France with an ingredients list in French",
    "source": {"type": "off-jsonl-export", "candidates_file": "candidates-20261005.jsonl.gz", "export_date": "2026-10-05"},
    "build": {
        "command": "./scripts/build_test_set.py --preset fr-2026-specified --candidates candidates/candidates-20261005.jsonl.gz",
        "preset": "fr-2026-specified",
        "options": {"ingredients_lc": ["fr"], "countries": ["en:france"], "modified_after": "2025-01-01", "...": "..."},
        "product_opener": {"url": "http://world.openfoodfacts.localhost/api/v3/product_services", "commit": "...", "dirty": false},
        "metrics_repo": {"commit": "...", "dirty": false}
    },
    "history": [
        {"version": "2026-10-20", "content_hash": "sha256:...", "product_count": 1490, "reason": "...", "commit": "..."}
    ]
}
```

- **content hash**: sha256 over the sorted list of (file name, git blob id) of the product files (`*.json`) and of `test_set_config.conf`, which changes the metrics.
  `README.md` and the manifest are not included. Git blob ids are used so that the hash of any past version can be computed from the git history
  without checking it out (`git ls-tree`), which is how the history of the existing test sets was recovered.
- **version**: the date of the version (`YYYY-MM-DD`, with `.2`, `.3`... for several versions on the same day). It is for humans: the hash is the identity.
- **history**: the previous versions, most recent first, so that a result made on an older version can still be identified.
- **Product Opener commit**: from the local checkout of openfoodfacts-server (`$PRODUCT_OPENER_DIR`, by default `../openfoodfacts-server`).
  It is the commit of the checkout, which is not always the code of the running containers.

Which scripts write it:

| Script | Manifest |
|---|---|
| `build_test_set.py` | new manifest, with source, preset, options, Product Opener commit; the versions of a test set replaced with `--overwrite` go to the history |
| `parse_ingredients_for_input_test_sets.py`, `clean_input_test_sets.py`, `add_percent_estimate_to_inputs.py`, `add_products_from_search_query_to_test_set.py` | new version if the content changed (`refresh`), with the reason and command |
| `provenance.py backfill` | manifest of an existing test set, recovered from the git history and the README.md |
| `provenance.py refresh <test sets> --reason "..."` | after changing a test set by hand or with another script |
| `provenance.py check` | lists the test sets whose content does not match their manifest (exit code 1) |

### Backfill of the existing test sets

The 135 test sets with products of `main` have a backfilled manifest (`known-percent` is not a test set, it has the scripts to build the `known-percent-*` sets):

- version = date of the last commit that changed the content, `commit` = that commit; history = earlier versions in git (e.g. 8 for fr-1000-some-specified-popular)
- source, build command, preset and options from the README.md written by `build_test_set.py` (2026 test sets) or by hand (fr-1000-some-specified-popular)
- `known-percent-*`: source = query described in `test-sets/input/known-percent/README.md`
- Product Opener commit: `null`, not recorded at the time (the 2026-11-05 test sets were parsed with the local Product Opener of that day)

Test sets of the open PRs (#32 efsa-rpc-*, #34 *-mostly-specified) have no manifest yet: run `./scripts/provenance.py backfill` after merging them
(or re-run build_test_set.py, which writes it).

## 3. Run metadata: `test-sets/results/<results name>/<test set>/run.json`

Written by `run_model_on_input_test_sets.py` and `run_model_on_input_test_sets_parallel.py` at the end of the run on each test set, before the metrics are computed
(compute_metrics.py ignores it, as there is no `run.json` input product).

```json
{
    "schema_version": 1,
    "results_name": "cvxpy_20261208",
    "test_set": {"name": "test2", "version": "2025-10-24", "content_hash": "sha256:7dc732ad...", "product_count": 1},
    "results_count": 1,
    "model": {"command": "models/recipe_estimator_localhost_cvxpy.py", "wrapper": "models/recipe_estimator_localhost_cvxpy.py", "wrapper_sha256": "sha256:..."},
    "estimator": {"name": "recipe-estimator", "commit": "dc7d14c936...", "dirty": true, "describe": "v0.4.2-7-gdc7d14c", "checkout": "/home/.../recipe-estimator", "release": "0.4.2"},
    "metrics_repo": {"commit": "89f47e980b...", "dirty": false},
    "started_at": "2026-12-08T16:10:19+01:00",
    "finished_at": "2026-12-08T16:10:22+01:00",
    "argv": ["./scripts/run_model_on_input_test_sets.py", "recipe_estimator_localhost_cvxpy", "test-sets/results/cvxpy_20261208", "test2"]
}
```

- `test_set.content_hash` is computed from the files read by the run, `version` is the manifest version if the manifest matches (else `null`, and a warning is printed)
- `estimator`: chosen from the name of the model wrapper (`recipe_estimator*`, `cvxpy` → recipe-estimator; `product_opener*` → openfoodfacts-server; `null` for models of this repository, e.g. PEFAP, whose code is identified by the wrapper hash and the metrics commit).
  The commit is the one of the local checkout (`$RECIPE_ESTIMATOR_DIR`, by default `../recipe-estimator`), with `dirty` if it has uncommitted changes:
  **the running API may not run that code** (e.g. a server started before a `git pull`). If the result products have `recipe_estimator.version`, it is recorded as `api_version`, and shown instead of the commit.
- `started_at` is the start of the command (with several test sets, the same for all), `finished_at` the end of the run on this test set
- PR #33 adds `run_config.json` in the same directory (percents given to the model with `--keep-percents`). Both could be merged later; they are kept separate here to avoid conflicts.

## 4. Provenance in the summaries

`provenance.provenance_section(test_sets, models, labels)` returns a markdown section and the list of warnings:

- a table of the test sets: current version, content hash, number of products
- a table of the runs: run date, version and hash of the test set used, estimator version, model wrapper
- warnings: runs on different versions of a test set, runs on another version than the current content, runs without `run.json`, test sets without manifest or changed since their manifest

`./scripts/provenance.py show cvxpy_20261208,glop_20261208 fr-2026-specified,en-2026-specified` prints it (exit code 1 if there are warnings).

`scripts/summary_table.py` (PR #33) adds this section at the top of its output, and prints the warnings on stderr.
As summary_table.py is not in `main` yet, that change is on a separate branch stacked on PR #33 (`claude/test-set-versioning-summary-table`, based on `impact-metrics`).

## Reproducing a published result

A published summary should come with:

1. the commit of this repository (in the provenance section) and the test set versions and hashes (`./scripts/provenance.py check` on that commit)
2. the estimator version (commit or release) to run
3. the run commands, e.g.:

```bash
./scripts/run_model_on_input_test_sets_parallel.py recipe_estimator_localhost_cvxpy cvxpy_20261208 fr-2026-specified en-2026-specified
./scripts/summary_table.py --models product_opener_20261208,cvxpy_20261208 --test-sets fr-2026-specified,en-2026-specified --output docs/summary-20261208.md
```

To check a new estimator version against a published result, re-run the baseline and the new version on the same test set versions:
the summary warns if the hashes differ.

## Open questions

- Tracked results: removed from the index in a separate PR. Publishing them as release assets is optional (they stay in the git history).
  Untracking deletes them from other checkouts on pull.
- Recipe Estimator API version: the API does not return its version. Returning `recipe_estimator.version` (release and git commit) in the response
  would record the version of the running code instead of the local checkout (change in the recipe-estimator repository; this repository already reads it).
- Product Opener version: same, for the parsing of the test sets (the commit of the local checkout is recorded).
- Candidates files and OFF exports are not versioned: the manifest records their names and export dates. A hash of the candidates file could be added (it takes about 1 s per 300 MB).
- foodDB test sets (PR #33) cannot be committed: their manifest can be shared without the products, so that results stay traceable.
