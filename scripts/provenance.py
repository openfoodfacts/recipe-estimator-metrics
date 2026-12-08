#!/usr/bin/python3
"""
provenance.py: versions of the test sets, and metadata of the model runs (see docs/test-set-versioning.md)

Test set manifest: test-sets/input/[test set]/test_set_manifest.conf (JSON, with the .conf extension like
test_set_config.conf, so that scripts that read all the *.json files of a test set do not take it for a product).
It has the name, version (date), content hash, number of products, source (Open Food Facts export), build command,
options, Product Opener commit used to parse the ingredients, and the history of the previous versions.

The content hash identifies the exact inputs: sha256 over the sorted list of "file name, git blob id" of the
product files (*.json) and of test_set_config.conf (which changes the metrics). Git blob ids are used so that the
hash of any past version of a test set can be computed from the git history without checking it out.
README.md and the manifest itself are not part of the hash.

Run metadata: test-sets/results/[results name]/[test set]/run.json, written by the run scripts, with the test set
version and content hash at run time, the model wrapper (path and hash), the estimator commit (local checkout, or
version returned by the API if any), the commit of this repository and the run dates.

Usage:

./scripts/provenance.py backfill [test sets]          # write manifests for existing test sets, from git history and README.md
./scripts/provenance.py refresh [test sets] --reason "re-parsed with Product Opener"   # new version if the content changed
./scripts/provenance.py check [test sets]             # compare manifests to the current content
./scripts/provenance.py show [results names] [test sets]   # provenance of runs (comma separated lists), exit code 1 if warnings

Test sets are names (in test-sets/input) or paths, all test sets if none.
Directories of the estimators (for their commit): $RECIPE_ESTIMATOR_DIR, $PRODUCT_OPENER_DIR,
by default ../recipe-estimator and ../openfoodfacts-server next to this repository.
"""

import argparse
import ast
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

MANIFEST_FILE = "test_set_manifest.conf"
RUN_METADATA_FILE = "run.json"
SCHEMA_VERSION = 1
INPUT_PATH = "test-sets/input"
RESULTS_PATH = "test-sets/results"

# Estimators whose code is in another repository, recognized by the name of the model wrapper
ESTIMATORS = {
    "recipe-estimator": {"env": "RECIPE_ESTIMATOR_DIR", "patterns": ["recipe_estimator", "cvxpy"]},
    "openfoodfacts-server": {"env": "PRODUCT_OPENER_DIR", "patterns": ["product_opener"]},
}


# Content hash

def is_hashed_file(file_name):
    return (file_name.endswith(".json") or file_name == "test_set_config.conf") and file_name != MANIFEST_FILE


def git_blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def hash_entries(entries):
    """entries: list of (file name, git blob id)"""
    digest = hashlib.sha256()
    for file_name, blob_id in sorted(entries):
        digest.update(f"{file_name}\0{blob_id}\n".encode("utf-8"))
    return "sha256:" + digest.hexdigest()


def content_hash(test_set_path):
    """Return (content hash, number of products) of the current files of a test set"""
    entries = []
    for file_name in os.listdir(test_set_path):
        if is_hashed_file(file_name):
            with open(os.path.join(test_set_path, file_name), "rb") as f:
                entries.append((file_name, git_blob_id(f.read())))
    return hash_entries(entries), sum(1 for file_name, _ in entries if file_name.endswith(".json"))


def short_hash(value):
    return (value or "").replace("sha256:", "")[:12] or "?"


# Git

def git(args, cwd="."):
    try:
        return subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError, NotADirectoryError):
        return None


def git_info(path="."):
    """Commit of a git checkout, and whether it has uncommitted changes"""
    if not os.path.isdir(path):
        return None
    commit = git(["rev-parse", "HEAD"], cwd=path)
    if not commit:
        return None
    status = git(["status", "--porcelain", "--untracked-files=no"], cwd=path)
    info = {"commit": commit, "dirty": bool(status)}
    describe = git(["describe", "--tags", "--always"], cwd=path)
    if describe and describe != commit[:len(describe)]:
        info["describe"] = describe
    return info


def sibling_checkout(name):
    """Directory of a repository checked out next to this one (next to the main checkout when in a git worktree)"""
    common_dir = git(["rev-parse", "--path-format=absolute", "--git-common-dir"])
    root = os.path.dirname(common_dir) if common_dir else os.getcwd()
    return os.path.join(os.path.dirname(root), name)


def estimator_dir(name):
    return os.environ.get(ESTIMATORS[name]["env"]) or sibling_checkout(name)


def estimator_info(name):
    """Commit of the local checkout of an estimator (it may differ from the code of the running service)"""
    path = estimator_dir(name)
    info = git_info(path)
    if not info:
        return {"name": name, "commit": None, "note": f"no git checkout in {path} (set ${ESTIMATORS[name]['env']})"}
    info = {"name": name, **info, "checkout": path}
    release_manifest = os.path.join(path, ".release-please-manifest.json")
    if os.path.exists(release_manifest):
        with open(release_manifest) as f:
            info["release"] = json.load(f).get(".")
    return info


# Test set manifests

def test_set_path_and_name(test_set):
    test_set = test_set.rstrip("/")
    if "/" in test_set:
        return test_set, os.path.basename(test_set)
    return os.path.join(INPUT_PATH, test_set), test_set


def list_test_sets(test_sets):
    if test_sets:
        return test_sets
    return sorted(name for name in os.listdir(INPUT_PATH) if os.path.isdir(os.path.join(INPUT_PATH, name)))


def read_manifest(test_set_path):
    path = os.path.join(test_set_path, MANIFEST_FILE)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def write_manifest(test_set_path, manifest):
    with open(os.path.join(test_set_path, MANIFEST_FILE), "w") as f:
        json.dump(manifest, f, indent=4, ensure_ascii=False)
        f.write("\n")


def new_version(date, history):
    """Version = date of the version, with a suffix if there is already a version on the same date"""
    used = {entry.get("version") for entry in history}
    version, n = date, 2
    while version in used:
        version, n = f"{date}.{n}", n + 1
    return version


def export_date(candidates_path):
    """Date of the Open Food Facts export, from the name of the candidates file (e.g. candidates-20261005.jsonl.gz)"""
    match = re.search(r"(20\d\d)(\d\d)(\d\d)", os.path.basename(candidates_path or ""))
    return f"{match.group(1)}-{match.group(2)}-{match.group(3)}" if match else None


def build_manifest(test_set_path, test_set_name, description="", source=None, build=None, previous=None, date=None):
    """Manifest of a test set that was just built or changed. previous: previous manifest, whose versions go to the history"""
    digest, product_count = content_hash(test_set_path)
    history = list((previous or {}).get("history") or [])
    if previous and previous.get("content_hash") and previous.get("content_hash") != digest:
        history.insert(0, {key: previous.get(key) for key in ("version", "content_hash", "product_count", "reason", "commit") if previous.get(key) is not None})
    date = date or datetime.date.today().isoformat()
    return {
        "schema_version": SCHEMA_VERSION,
        "name": test_set_name,
        "version": new_version(date, history),
        "content_hash": digest,
        "product_count": product_count,
        "description": description,
        "source": source or {},
        "build": build or {},
        "history": history,
    }


def refresh_manifest(test_set_path, reason, product_opener=None):
    """After a script changed the products of a test set: new version if the content hash changed.
    Returns the manifest (None if the test set has no manifest and nothing to write)."""
    manifest = read_manifest(test_set_path)
    digest, product_count = content_hash(test_set_path)
    if manifest and manifest.get("content_hash") == digest:
        return manifest
    test_set_name = os.path.basename(test_set_path.rstrip("/"))
    if not manifest:
        # Recover the previous versions from the git history first
        manifest = backfill_manifest(test_set_path, test_set_name)
        if manifest["content_hash"] == digest and manifest.get("commit"):
            write_manifest(test_set_path, manifest)
            return manifest
        manifest["content_hash"] = (manifest["history"] or [{}])[0].get("content_hash")
        manifest["version"] = (manifest["history"] or [{}])[0].get("version")
        manifest["product_count"] = (manifest["history"] or [{}])[0].get("product_count")
        manifest["history"] = manifest["history"][1:]
    previous = manifest
    build = dict(previous.get("build") or {})
    build["last_change"] = {"reason": reason, "command": " ".join(["./" + os.path.relpath(sys.argv[0])] + sys.argv[1:]),
                            "metrics_repo": git_info(".")}
    if product_opener:
        build["last_change"]["product_opener"] = product_opener
    new_manifest = build_manifest(test_set_path, test_set_name, previous.get("description", ""), previous.get("source"), build, previous)
    new_manifest["reason"] = reason
    write_manifest(test_set_path, new_manifest)
    print(f"{test_set_name}: new version {new_manifest['version']} ({short_hash(digest)}, {product_count} products)")
    return new_manifest


def git_history(test_set_path):
    """Versions of a test set in the git history: list of {version, content_hash, product_count, commit}, most recent first"""
    log = git(["log", "--format=%H %ad", "--date=short", "--", test_set_path]) or ""
    versions = []
    for line in reversed(log.splitlines()):
        commit, date = line.split()
        tree = git(["ls-tree", "-r", commit, "--", test_set_path + "/"]) or ""
        entries = []
        for tree_line in tree.splitlines():
            meta, path = tree_line.split("\t", 1)
            file_name = os.path.basename(path)
            if os.path.dirname(path) == test_set_path.rstrip("/") and is_hashed_file(file_name):
                entries.append((file_name, meta.split()[2]))
        if not entries:
            continue
        digest = hash_entries(entries)
        if versions and versions[-1]["content_hash"] == digest:
            continue
        versions.append({"version": new_version(date, versions), "content_hash": digest,
                         "product_count": sum(1 for file_name, _ in entries if file_name.endswith(".json")), "commit": commit})
    return list(reversed(versions))


def literal(value):
    try:
        return ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return value


def readme_info(test_set_path):
    """Description, build date, candidates file and command from the README.md written by build_test_set.py, if any"""
    path = os.path.join(test_set_path, "README.md")
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        text = f.read()
    info = {}
    match = re.search(r"Generated on (\d{4}[-/]\d\d[-/]\d\d)(?: from `([^`]+)`)?", text)
    if match:
        info["date"] = match.group(1).replace("/", "-")
        info["candidates_file"] = match.group(2)
    # Command, with its continuation lines
    match = re.search(r"^(\./scripts/\S+\.py (?:.*\\\n)*.*)$", text, re.MULTILINE)
    if match:
        info["command"] = re.sub(r"\s*\\\n\s*", " ", match.group(1)).strip()
    match = re.search(r"https?://[^\s)>`]+", text)
    if match:
        info["url"] = match.group(0).rstrip(".,'\"")
    match = re.match(r"# [^\n]+\n\n([^\n#][^\n]*)\n", text)
    if match:
        info["description"] = match.group(1).strip()
    options = dict(re.findall(r"^- (\w+): (.+)$", text.split("## Selection criteria")[1].split("##")[0], re.MULTILINE)) if "## Selection criteria" in text else {}
    if options:
        info["options"] = {key: literal(value) for key, value in options.items()}
    return info


def backfill_manifest(test_set_path, test_set_name):
    """Manifest of an existing test set, recovered from the git history and the README.md"""
    digest, product_count = content_hash(test_set_path)
    history = git_history(test_set_path)
    readme = readme_info(test_set_path)
    command = readme.get("command", "")
    preset = re.search(r"--preset (\S+)", command)
    source = {}
    if readme.get("candidates_file"):
        source = {"type": "off-jsonl-export", "candidates_file": readme["candidates_file"], "export_date": export_date(readme["candidates_file"])}
    elif test_set_name.startswith("known-percent-"):
        source = {"type": "off-query", "note": "products with all top level percents, see test-sets/input/known-percent/README.md"}
    elif "add_products_from_search_query_to_test_set" in command:
        url = re.search(r"'([^']+)'", command)
        source = {"type": "off-search-query", "url": url.group(1) if url else None, "query_date": readme.get("date")}
    if not source and readme.get("url"):
        source = {"type": "see README.md", "url": readme["url"]}
    build = {"command": command or None, "preset": preset.group(1) if preset else None, "options": readme.get("options"),
             "date": readme.get("date"),
             "product_opener": {"commit": None, "note": "not recorded at build time"}}
    current = history[0] if history and history[0]["content_hash"] == digest else None
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "name": test_set_name,
        "version": current["version"] if current else new_version(datetime.date.today().isoformat(), history),
        "content_hash": digest,
        "product_count": product_count,
        "description": readme.get("description", ""),
        "source": source,
        "build": {key: value for key, value in build.items() if value is not None},
        "history": history[1:] if current else history,
        "backfilled": f"{datetime.date.today().isoformat()}: from the git history and README.md"
                      + ("" if current else "; the current content is not committed"),
    }
    if current:
        manifest["commit"] = current["commit"]
    return manifest


# Run metadata

def estimator_for_model(model):
    name = os.path.basename(model.split(";")[-1])
    for estimator, config in ESTIMATORS.items():
        if any(pattern in name for pattern in config["patterns"]):
            return estimator
    return None


def file_sha256(path):
    with open(path, "rb") as f:
        return "sha256:" + hashlib.sha256(f.read()).hexdigest()


def api_version(result_set_path):
    """Version returned by the estimator in the resulting products (recipe_estimator.version), if any"""
    for file_name in sorted(os.listdir(result_set_path)):
        if file_name.endswith(".json") and file_name not in (RUN_METADATA_FILE, "results_summary.json"):
            try:
                with open(os.path.join(result_set_path, file_name)) as f:
                    product = json.load(f)
            except (OSError, ValueError):
                continue
            version = (product.get("recipe_estimator") or {}).get("version")
            if version:
                return version
            return None
    return None


def write_run_metadata(results_path, test_set_name, model, started_at=None, extra=None):
    """Write run.json in the results directory of a test set, after a model run"""
    test_set_path = os.path.join(INPUT_PATH, test_set_name)
    result_set_path = os.path.join(results_path, test_set_name)
    digest, product_count = content_hash(test_set_path)
    manifest = read_manifest(test_set_path) or {}
    if manifest and manifest.get("content_hash") != digest:
        print(f"Warning: {test_set_name} changed since its manifest was written, run ./scripts/provenance.py refresh {test_set_name}", file=sys.stderr)
    model_info = {"command": model}
    wrapper = model.split(";")[-1]
    if os.path.exists(wrapper):
        model_info.update({"wrapper": wrapper, "wrapper_sha256": file_sha256(wrapper)})
    elif os.path.exists(f"scripts/models/{model}.py"):
        # Model module called directly by run_model_on_input_test_sets.py (e.g. cvxpy)
        model_info.update({"module": f"scripts/models/{model}.py", "module_sha256": file_sha256(f"scripts/models/{model}.py")})
    estimator = estimator_for_model(model)
    metadata = {
        "schema_version": SCHEMA_VERSION,
        "results_name": os.path.basename(os.path.normpath(results_path)),
        "test_set": {
            "name": test_set_name,
            "version": manifest.get("version") if manifest.get("content_hash") == digest else None,
            "content_hash": digest,
            "product_count": product_count,
        },
        "results_count": sum(1 for f in os.listdir(result_set_path) if f.endswith(".json") and f not in (RUN_METADATA_FILE, "results_summary.json")),
        "model": model_info,
        "estimator": estimator_info(estimator) if estimator else None,
        "metrics_repo": git_info("."),
        "started_at": datetime.datetime.fromtimestamp(started_at).astimezone().isoformat(timespec="seconds") if started_at else None,
        "finished_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "argv": sys.argv,
    }
    version = api_version(result_set_path)
    if version and metadata["estimator"]:
        metadata["estimator"]["api_version"] = version
    metadata.update(extra or {})
    with open(os.path.join(result_set_path, RUN_METADATA_FILE), "w") as f:
        json.dump(metadata, f, indent=4, ensure_ascii=False)
        f.write("\n")
    return metadata


def read_run_metadata(result_set_path):
    path = os.path.join(result_set_path, RUN_METADATA_FILE)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


# Provenance tables for the summaries

def estimator_label(metadata):
    estimator = (metadata or {}).get("estimator")
    if not estimator:
        return "-"
    if estimator.get("api_version"):
        return f"{estimator['name']} {estimator['api_version']}"
    if not estimator.get("commit"):
        return f"{estimator['name']} (unknown)"
    label = f"{estimator['name']} {estimator['commit'][:10]}"
    if estimator.get("release"):
        label += f" (release {estimator['release']})"
    if estimator.get("dirty"):
        label += " + uncommitted changes"
    return label


def provenance_section(test_sets, models, labels=None, results_path=RESULTS_PATH):
    """Markdown lines with the versions of the test sets and the metadata of the runs, and the list of warnings
    (runs on different versions of a test set, or on another version than the current one, runs without metadata)"""
    labels = labels or models
    metrics_repo = git_info(".") or {}
    lines = [
        "## Provenance",
        "",
        f"Generated on {datetime.date.today().isoformat()} with recipe-estimator-metrics {(metrics_repo.get('commit') or '?')[:10]}"
        + (" + uncommitted changes" if metrics_repo.get("dirty") else "") + ". See docs/test-set-versioning.md.",
        "",
        "| Test set | Version | Content hash | Products |",
        "|---|---|---|---|",
    ]
    warnings = []
    current = {}
    for test_set in test_sets:
        test_set_path, test_set_name = test_set_path_and_name(test_set)
        manifest = read_manifest(test_set_path) or {}
        digest, product_count = content_hash(test_set_path)
        current[test_set_name] = digest
        version = manifest.get("version") if manifest.get("content_hash") == digest else None
        if not manifest:
            warnings.append(f"{test_set_name}: no {MANIFEST_FILE}")
        elif version is None:
            warnings.append(f"{test_set_name}: the content changed since the manifest version {manifest.get('version')}")
        lines.append(f"| {test_set_name} | {version or 'unversioned'} | {short_hash(digest)} | {product_count} |")
    lines += [
        "",
        "| Model | Test set | Results | Run date | Test set version (hash) | Estimator | Model wrapper |",
        "|---|---|---|---|---|---|---|",
    ]
    for test_set in test_sets:
        test_set_name = test_set_path_and_name(test_set)[1]
        used_hashes = {}
        for model, label in zip(models, labels):
            metadata = read_run_metadata(os.path.join(results_path, model, test_set_name))
            if not metadata:
                warnings.append(f"{label} on {test_set_name}: no {RUN_METADATA_FILE}, unknown test set version")
                lines.append(f"| {label} | {test_set_name} | {model} | ? | ? | ? | ? |")
                continue
            used = metadata.get("test_set") or {}
            used_hashes.setdefault(used.get("content_hash"), []).append(label)
            if used.get("content_hash") != current[test_set_name]:
                warnings.append(f"{label} on {test_set_name}: run on test set {used.get('version') or 'unversioned'} ({short_hash(used.get('content_hash'))}), "
                                f"not on the current content ({short_hash(current[test_set_name])})")
            wrapper = metadata.get("model") or {}
            lines.append(f"| {label} | {test_set_name} | {model} | {(metadata.get('finished_at') or '?')[:10]} | "
                         f"{used.get('version') or 'unversioned'} ({short_hash(used.get('content_hash'))}) | {estimator_label(metadata)} | "
                         f"{wrapper.get('wrapper') or wrapper.get('module') or wrapper.get('command', '?')} |")
        if len(used_hashes) > 1:
            groups = "; ".join(f"{short_hash(digest)}: {', '.join(names)}" for digest, names in used_hashes.items())
            warnings.append(f"{test_set_name}: the compared runs used different versions of the test set ({groups})")
    if warnings:
        lines += ["", "**Warnings:**", ""] + [f"- {warning}" for warning in warnings]
    lines.append("")
    return lines, warnings


# Command line

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)
    backfill = subparsers.add_parser("backfill", help="write manifests for existing test sets, from the git history and README.md")
    backfill.add_argument("test_sets", nargs="*")
    backfill.add_argument("--overwrite", action="store_true", help="replace existing manifests")
    refresh = subparsers.add_parser("refresh", help="new version of the manifests of test sets whose content changed")
    refresh.add_argument("test_sets", nargs="*")
    refresh.add_argument("--reason", required=True)
    check = subparsers.add_parser("check", help="compare the manifests to the current content of the test sets")
    check.add_argument("test_sets", nargs="*")
    show = subparsers.add_parser("show", help="print the provenance of the runs of results directories on test sets")
    show.add_argument("models", help="comma separated results names in test-sets/results")
    show.add_argument("test_sets", help="comma separated test sets")
    args = parser.parse_args()

    if args.command == "show":
        lines, warnings = provenance_section(args.test_sets.split(","), args.models.split(","))
        print("\n".join(lines))
        sys.exit(1 if warnings else 0)

    status = 0
    for test_set in list_test_sets(args.test_sets):
        test_set_path, test_set_name = test_set_path_and_name(test_set)
        if args.command == "backfill":
            if read_manifest(test_set_path) and not args.overwrite:
                print(f"{test_set_name}: manifest exists, skipped")
                continue
            manifest = backfill_manifest(test_set_path, test_set_name)
            if not manifest["product_count"]:
                print(f"{test_set_name}: no products, skipped")
                continue
            write_manifest(test_set_path, manifest)
            print(f"{test_set_name}: version {manifest['version']} ({short_hash(manifest['content_hash'])}, {manifest['product_count']} products, "
                  f"{len(manifest['history'])} previous versions)")
        elif args.command == "refresh":
            refresh_manifest(test_set_path, args.reason)
        elif args.command == "check":
            manifest = read_manifest(test_set_path)
            digest, product_count = content_hash(test_set_path)
            if not manifest and not product_count:
                print(f"{test_set_name}: no products, skipped")
            elif not manifest:
                print(f"{test_set_name}: no manifest")
                status = 1
            elif manifest.get("content_hash") != digest:
                print(f"{test_set_name}: changed since version {manifest.get('version')} "
                      f"({short_hash(manifest.get('content_hash'))} -> {short_hash(digest)}, {product_count} products)")
                status = 1
            else:
                print(f"{test_set_name}: version {manifest.get('version')} ok ({short_hash(digest)}, {product_count} products)")
    sys.exit(status)


if __name__ == "__main__":
    main()
