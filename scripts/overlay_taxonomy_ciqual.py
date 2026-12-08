#!/usr/bin/env python3
"""Copy the ciqual_* properties of an OFF ingredients.txt onto a built ingredients.json.

Used to build an estimator taxonomy asset for an unmerged openfoodfacts-server
PR without running the Perl taxonomy build: every entry of the .txt replaces
all the ciqual_* properties of the matching JSON entry.
"""
import argparse, collections, json, re, sys

def parse_entries(path):
    block = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                if block:
                    yield block
                block = []
            elif not line.startswith("#"):
                block.append(line)
    if block:
        yield block

def main():
    p = argparse.ArgumentParser()
    p.add_argument("txt")
    p.add_argument("json_in")
    p.add_argument("json_out")
    a = p.parse_args()
    data = json.load(open(a.json_in, encoding="utf-8"))
    by_name = {}
    for tid, e in data.items():
        lc = tid.split(":", 1)[0]
        name = (e.get("name") or {}).get(lc)
        if name:
            by_name[(lc, name.strip().lower())] = tid
    stats = collections.Counter()
    for block in parse_entries(a.txt):
        names = [l for l in block if re.match(r"^[a-z]{2}(_[a-z]{2})?:[^:]", l) and not l.startswith("<")]
        if not names or block[0].split(":")[0] in ("stopwords", "synonyms"):
            continue
        lc, rest = names[0].split(":", 1)
        first = rest.split(",")[0].strip().lower()
        tid = by_name.get((lc, first))
        if tid is None:
            stats["unmatched"] += 1
            continue
        props = {}
        for l in block:
            m = re.match(r"^(ciqual_[a-z_]+):([a-z]{2}):(.*)$", l)
            if m:
                props.setdefault(m.group(1), {})[m.group(2)] = m.group(3).strip()
        entry = data[tid]
        old = {k: v for k, v in entry.items() if k.startswith("ciqual_")}
        if old != props:
            stats["changed"] += 1
        for k in old:
            del entry[k]
        entry.update(props)
        stats["matched"] += 1
    with open(a.json_out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True, indent=2)
    print(dict(stats), file=sys.stderr)

if __name__ == "__main__":
    main()
