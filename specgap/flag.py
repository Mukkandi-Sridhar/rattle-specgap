#!/usr/bin/env python3
"""Flag inconsistent pairs in a grammar_probe results.json made from gen_variants cases.

A variant is flagged when its seed is accepted, it is refused, and either the same operator on
another seed is accepted, or, for literal swaps, a sibling (same seed, another literal kind) is. Prints the flags grouped by operator.
"""
import json
import sys
from collections import defaultdict

rs = json.load(open(sys.argv[1]))
seed_ok = {r["seed"]: r["accepted"] for r in rs if r["op"] == "seed"}
by_op = defaultdict(list)
for r in rs:
    if r["op"] != "seed":
        by_op[r["op"]].append(r)
print("seeds:", seed_ok)
print("did not compute:", sum(r["accepted"] == "did-not-compute" for r in rs))
family = defaultdict(list)
for r in rs:
    if r["op"] != "seed":
        family[(r["seed"], r["op"].split("->")[0])].append(r)
flags = []
for op, vs in sorted(by_op.items()):
    ok_somewhere = any(v["accepted"] is True and seed_ok.get(v["seed"]) for v in vs)
    for v in vs:
        fam = op.split("->")[0]
        sibling_ok = fam.endswith("literal") and any(s["accepted"] is True for s in family[(v["seed"], fam)])
        if seed_ok.get(v["seed"]) is True and v["accepted"] is False and (ok_somewhere or sibling_ok):
            flags.append(v)
print(f"variants: {sum(len(v) for v in by_op.values())}, flagged: {len(flags)}")
for v in flags:
    print(f"  [{v['op']}] seed={v['seed']}: {v['text']!r}")
