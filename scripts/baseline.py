#!/usr/bin/env python3
"""Run AnTT core fixtures through antt-core under each kernel and record the verdicts.

Usage: baseline.py ANTT_DIR OUT.jsonl [--kernels new,proved,both] [-j N] [--timeout S]

Each (fixture, kernel) pair is a separate antt-core process with its own empty
ANTT_CACHE_DIR. `--kernel both` stops at the main kernel's first refusal, so the
kernels are also run one at a time; that is the comparison that matters.
Fixtures are read in place from ANTT_DIR/fixtures/{accept,reject}.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HEADER = re.compile(r"^-- expect: (accept|reject)(?: \[(\w+)\])?(?: (\S+))?")
# `axiom name : T` or `axiom name {levels} : T`
AXIOM = re.compile(r"^axiom\s+([^\s{:]+)\s*(?:\{[^}]*\}\s*)?:", re.M)
# antt-core: "FILE": ITEM: LINE:COL: KIND: message
REFUSAL = re.compile(r'^antt-core: ".*?": (\S+): \d+:\d+: (\w+):')


def parse_header(text):
    """The `-- expect:` line of a fixture, from the comment block at its top."""
    for line in text.splitlines():
        m = HEADER.match(line)
        if m:
            return {"expect": m.group(1), "kind": m.group(2), "def": m.group(3)}
        if not line.startswith("--"):
            break
    return {"expect": None, "kind": None, "def": None}


def axioms(text):
    return AXIOM.findall(text)


def parse_refusal(lines):
    """(item, kind) from the last refusal line antt-core printed, or (None, None)."""
    item = kind = None
    for line in lines:
        m = REFUSAL.match(line)
        if m:
            item, kind = m.group(1), m.group(2)
    return item, kind


def verdict(code):
    """Map antt-core's exit status (core-checker.md) to a verdict."""
    return {0: "accept", 1: "reject", 2: "usage", 3: "limit", "timeout": "timeout"}.get(
        code, f"other:{code}"
    )


def run_one(core, path, kernel, timeout):
    text = Path(path).read_text(encoding="utf-8")
    ax = axioms(text)
    cmd = [core, "--kernel", kernel]
    if ax:
        cmd += ["--allow-axioms", ",".join(ax)]
    cmd.append(str(path))
    with tempfile.TemporaryDirectory(prefix="antt-cache-") as cache:
        env = dict(os.environ, ANTT_CACHE_DIR=cache)
        t0 = time.monotonic()
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
            code, output = p.returncode, p.stdout + p.stderr
        except subprocess.TimeoutExpired:
            code, output = "timeout", ""
        secs = time.monotonic() - t0
    lines = output.strip().splitlines()
    item, kind = parse_refusal(lines)
    return {
        "kernel": kernel,
        "exit": code,
        "verdict": verdict(code),
        "got_kind": kind,
        "item": item,
        "secs": round(secs, 3),
        "last": lines[-1] if lines else "",
        "axioms": ax,
        **parse_header(text),
    }


def fixtures(antt_dir):
    root = Path(antt_dir) / "fixtures"
    return sorted((root / "accept").rglob("*.core.antt")) + sorted(
        (root / "reject").rglob("*.core.antt")
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("antt_dir")
    ap.add_argument("out")
    ap.add_argument("--kernels", default="new,proved,both")
    ap.add_argument("-j", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--limit", type=int, default=0, help="only the first N fixtures")
    a = ap.parse_args()

    core = str(Path(a.antt_dir) / "target/release/antt-core")
    files = fixtures(a.antt_dir)
    if a.limit:
        files = files[: a.limit]
    jobs = [(f, k) for f in files for k in a.kernels.split(",")]
    froot = Path(a.antt_dir) / "fixtures"

    def work(job):
        f, k = job
        r = run_one(core, f, k, a.timeout)
        rel = f.relative_to(froot)
        r["file"], r["area"] = str(rel), rel.parts[1]
        return r

    t0 = time.monotonic()
    with open(a.out, "w") as out, ThreadPoolExecutor(a.j) as ex:
        for i, r in enumerate(ex.map(work, jobs), 1):
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
            if i % 500 == 0:
                print(f"{i}/{len(jobs)} {time.monotonic() - t0:.0f}s", file=sys.stderr, flush=True)
    print(f"done: {len(jobs)} runs in {time.monotonic() - t0:.1f}s", file=sys.stderr)


if __name__ == "__main__":
    main()
