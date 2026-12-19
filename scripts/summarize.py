#!/usr/bin/env python3
"""Summarize a baseline.py run: verdicts per kernel, agreement with fixture headers,
and every place the main kernel (`new`) and the proved kernel disagree.

Usage: summarize.py RUN.jsonl [--csv OUT.csv]
"""
import argparse
import csv
import json
from collections import Counter, defaultdict


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def disagreements(rows):
    """Files where `new` and `proved` give different accept/reject/limit verdicts."""
    by = defaultdict(dict)
    for r in rows:
        by[r["file"]][r["kernel"]] = r
    out = []
    for f, d in sorted(by.items()):
        if "new" in d and "proved" in d and d["new"]["verdict"] != d["proved"]["verdict"]:
            out.append((f, d["new"], d["proved"]))
    return out, by


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--csv")
    a = ap.parse_args()
    rows = load(a.run)
    dis, by = disagreements(rows)

    print(f"fixtures: {len(by)}  runs: {len(rows)}")
    for k in sorted({r["kernel"] for r in rows}):
        rs = [r for r in rows if r["kernel"] == k]
        v = Counter(r["verdict"] for r in rs)
        match = sum(r["verdict"] == r["expect"] for r in rs)
        rej = [r for r in rs if r["expect"] == "reject" and r["verdict"] == "reject"]
        kind_ok = sum(r["got_kind"] == r["kind"] for r in rej)
        no_kind = sum(r["got_kind"] is None for r in rej)
        secs = [r["secs"] for r in rs]
        print(
            f"[{k}] {dict(sorted(v.items()))}; verdict matches header {match}/{len(rs)}; "
            f"kind matches header {kind_ok}/{len(rej)} ({no_kind} printed no kind); "
            f"sum {sum(secs):.1f}s, max {max(secs):.2f}s"
        )
        for r in rs:
            if r["verdict"] != r["expect"]:
                print(f"    header mismatch: {r['file']}: {r['last'][:150]}")

    print(f"new vs proved verdict disagreements: {len(dis)}")
    for f, n, p in dis:
        print(f"    {f}: new={n['verdict']} proved={p['verdict']} | {p['last'][:150]}")

    pairs = [d for d in by.values() if "new" in d and "proved" in d]
    both_rej = [d for d in pairs if d["new"]["verdict"] == d["proved"]["verdict"] == "reject"]
    kind = [d for d in both_rej if d["new"]["got_kind"] != d["proved"]["got_kind"]]
    item = [d for d in both_rej if d["new"]["item"] != d["proved"]["item"]]
    print(f"both reject, different kind: {len(kind)}; different item: {len(item)}")
    for d in sorted(kind, key=lambda d: d["new"]["file"]):
        print(f"    {d['new']['file']}: new={d['new']['got_kind']} proved={d['proved']['got_kind']}")

    print("per area: fixtures / new-vs-proved disagreements")
    areas = Counter(d["new"]["area"] for d in pairs)
    for ar in sorted(areas):
        n = sum(1 for f, x, _ in dis if x["area"] == ar)
        print(f"    {ar:18s} {areas[ar]:5d} {n}")

    if a.csv:
        cols = ["file", "area", "kernel", "expect", "kind", "exit", "verdict", "got_kind", "item", "secs"]
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in sorted(rows, key=lambda r: (r["file"], r["kernel"])):
                w.writerow(r)


if __name__ == "__main__":
    main()
