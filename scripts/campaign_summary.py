#!/usr/bin/env python3
"""Summarize kerneldiff.py runs: mutants, verdict pairs, splits, coverage by area and operator.

Usage: campaign_summary.py RUNS.jsonl [RUNS.jsonl ...]
"""
import json
import sys
from collections import Counter

rows = [json.loads(line) for p in sys.argv[1:] for line in open(p, encoding="utf-8")]
kernels = sorted({k for r in rows for k in r["res"]})
print(f"mutants: {len(rows)}  kernels: {', '.join(kernels)}")
print("verdict tuples (" + ", ".join(kernels) + "):")
for t, n in Counter(tuple(r["res"][k]["verdict"] for k in kernels) for r in rows).most_common():
    print(f"    {t}: {n}")
splits = [r for r in rows if r["split"]]
print(f"splits: {len(splits)}")
for r in splits:
    print(f"    {r['id']} seed={r['seed']} ops={r['ops']} " + " ".join(f"{k}={r['res'][k]['verdict']}" for k in kernels))
both_rej = [r for r in rows if all(r["res"][k]["verdict"] == "reject" for k in kernels)]
kind = sum(len({r["res"][k]["got_kind"] for k in kernels}) > 1 for r in both_rej)
item = sum(len({r["res"][k]["item"] for k in kernels}) > 1 for r in both_rej)
print(f"all reject: {len(both_rej)}; of those, different kind: {kind}, different item: {item}")
print("by area: mutants / all accept / splits")
for a, n in sorted(Counter(r["area"] for r in rows).items()):
    acc = sum(1 for r in rows if r["area"] == a and all(r["res"][k]["verdict"] == "accept" for k in kernels))
    print(f"    {a:18s} {n:7d} {acc:6d} {sum(1 for r in splits if r['area'] == a)}")
print("by operator (counted once per mutant it took part in): mutants / all accept")
ops = Counter(o for r in rows for o in set(r["ops"]))
for o, n in ops.most_common():
    acc = sum(1 for r in rows if o in r["ops"] and all(r["res"][k]["verdict"] == "accept" for k in kernels))
    print(f"    {o:16s} {n:7d} {acc:6d}")
secs = {k: sum(r["res"][k]["secs"] for r in rows) for k in kernels}
print("kernel seconds summed: " + ", ".join(f"{k} {v:.0f}s" for k, v in secs.items()))
