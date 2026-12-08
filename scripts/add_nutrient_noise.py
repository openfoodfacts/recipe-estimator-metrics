#!/usr/bin/env python3
"""add_nutrient_noise.py [input test set dir] [output dir] [--noise 0.1] [--seed 42]

Copy a test set, multiplying each nutrient by a uniform random factor in [1 - noise, 1 + noise]
(independently per product and nutrient), then rounding as on a label. Used to make "noisy oracle"
variants of test sets whose nutrients were computed from the recipe (e.g. efsa-rpc-commercial).
"""
import argparse, glob, json, os, random

p = argparse.ArgumentParser()
p.add_argument("input")
p.add_argument("output")
p.add_argument("--noise", type=float, default=0.1)
p.add_argument("--seed", type=int, default=42)
a = p.parse_args()
rng = random.Random(a.seed)
os.makedirs(a.output, exist_ok=True)
n = 0
for path in sorted(glob.glob(os.path.join(a.input, "*.json"))):
    with open(path, encoding="utf-8") as f:
        product = json.load(f)
    nutriments = product.get("nutriments", {})
    for key in [k for k in nutriments if k.endswith("_100g")]:
        nutrient = key[:-5]
        value = nutriments[key] * rng.uniform(1 - a.noise, 1 + a.noise)
        value = round(value) if nutrient == "energy" else round(value, 2 if nutrient == "salt" else 1)
        nutriments[key] = nutriments[nutrient] = value
    product.setdefault("efsa_rpc", {})["nutrient_noise"] = {"uniform": a.noise, "seed": a.seed}
    with open(os.path.join(a.output, os.path.basename(path)), "w", encoding="utf-8") as f:
        json.dump(product, f, ensure_ascii=False, indent=4)
    n += 1
print(n, "products written to", a.output)
