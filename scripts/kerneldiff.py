#!/usr/bin/env python3
"""KernelDiff: mutate AnTT core fixtures and compare antt-core's kernels on each mutant.

Usage:
  kerneldiff.py ANTT_DIR OUTDIR [--minutes M] [--seed S] [-j N] [--plain PATH_TO_PLAIN_ANTT_CORE]

Every mutant runs under `--kernel new` (main kernel), `--kernel proved`, and, if --plain is given,
`--kernel new` of a build made with tools/cfg/plain-way.toml (the main kernel with its
optimisations off). Each run is its own process with an empty ANTT_CACHE_DIR.

Writes OUTDIR/runs.jsonl (one line per mutant) and OUTDIR/splits/ (the text of every mutant
on which the verdicts differ, or on which a kernel exits with a status other than 0, 1, 2 or 3).
"""
import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import baseline  # noqa: E402

DIGIT = re.compile(r"(?<![\w.])([01])(?![\w.])")
TYPE_LEVEL = re.compile(r"\bType (\d+)\b")
FACE = re.compile(r"(= ?)([01])(?![\w.])")
CONN = re.compile(r"[∧∨]")
KAN = re.compile(r"\b(coe|hcom|com) (\S+) (\S+)")
LAMBDA = re.compile(r"λ (\w+) (\w+)\.")
DEF_NAME = re.compile(r"^(?:sealed )?([^\s:{]+)\s*(?:\{[^}]*\}\s*)?:", re.M)
BOUNDARY_LEVELS = [0, 1, 2, 2**24 - 1, 2**24, 2**31 - 1, 2**31, 2**32 - 1, 2**32, 2**63 - 1, 2**63, 2**64 - 1, 2**64]


def split_header(text):
    """(header comment block, body). Mutations touch the body only."""
    lines = text.splitlines(keepends=True)
    i = 0
    while i < len(lines) and lines[i].startswith("--"):
        i += 1
    return "".join(lines[:i]), "".join(lines[i:])


def code_spans(body):
    """Character ranges of non-comment text, so mutations skip `--` comments."""
    spans, pos = [], 0
    for line in body.splitlines(keepends=True):
        cut = line.find("--")
        end = len(line) if cut < 0 else cut
        spans.append((pos, pos + end))
        pos += len(line)
    return spans


def matches(regex, body):
    spans = code_spans(body)
    return [m for m in regex.finditer(body) if any(a <= m.start() and m.end() <= b for a, b in spans)]


def replace_at(body, m, group, new):
    s, e = m.span(group)
    return body[:s] + new + body[e:]


# Each operator returns a new body or None if it doesn't apply.

def op_dim_flip(body, rng):
    ms = matches(DIGIT, body)
    if not ms:
        return None
    m = rng.choice(ms)
    return replace_at(body, m, 1, "1" if m.group(1) == "0" else "0")


def op_face_flip(body, rng):
    ms = matches(FACE, body)
    if not ms:
        return None
    m = rng.choice(ms)
    return replace_at(body, m, 2, "1" if m.group(2) == "0" else "0")


def op_level(body, rng):
    ms = matches(TYPE_LEVEL, body)
    if not ms:
        return None
    m = rng.choice(ms)
    n = int(m.group(1))
    new = rng.choice([n + 1, max(n - 1, 0), rng.choice(BOUNDARY_LEVELS)])
    return replace_at(body, m, 1, str(new)) if new != n else None


def op_connective(body, rng):
    ms = matches(CONN, body)
    if not ms:
        return None
    m = rng.choice(ms)
    return body[: m.start()] + ("∨" if m.group(0) == "∧" else "∧") + body[m.end():]


def op_kan_swap(body, rng):
    ms = [m for m in matches(KAN, body) if m.group(2) != m.group(3)]
    if not ms:
        return None
    m = rng.choice(ms)
    s, e = m.span(2)[0], m.span(3)[1]
    return body[:s] + f"{m.group(3)} {m.group(2)}" + body[e:]


def op_lambda_swap(body, rng):
    ms = [m for m in matches(LAMBDA, body) if m.group(1) != m.group(2)]
    if not ms:
        return None
    m = rng.choice(ms)
    return body[: m.start()] + f"λ {m.group(2)} {m.group(1)}." + body[m.end():]


def op_unseal(body, rng):
    ms = [m for m in re.finditer(r"^sealed ", body, re.M)]
    if not ms:
        return None
    m = rng.choice(ms)
    return body[: m.start()] + body[m.end():]


def op_seal(body, rng):
    ms = [m for m in DEF_NAME.finditer(body) if not body[m.start():].startswith(("sealed", "axiom", "data", "record", "symbol"))]
    if not ms:
        return None
    m = rng.choice(ms)
    return body[: m.start()] + "sealed " + body[m.start():]


def op_drop_unfolding(body, rng):
    ms = list(re.finditer(r"^unfolding[^\n]*\n", body, re.M))
    if not ms:
        return None
    m = rng.choice(ms)
    return body[: m.start()] + body[m.end():]


def op_rename(body, rng):
    """Replace one use of a defined name by another defined name from the same file."""
    names = sorted({m.group(1) for m in DEF_NAME.finditer(body) if m.group(1) not in ("data", "record", "axiom", "symbol", "sealed")})
    if len(names) < 2:
        return None
    a, b = rng.sample(names, 2)
    uses = [m for m in matches(re.compile(r"(?<![\w.])" + re.escape(a) + r"(?![\w.])"), body)
            if not re.match(r"^(?:sealed )?" + re.escape(a) + r"\s*(?:\{[^}]*\}\s*)?[:=]", body[body.rfind("\n", 0, m.start()) + 1:])]
    if not uses:
        return None
    m = rng.choice(uses)
    return body[: m.start()] + b + body[m.end():]


OPERATORS = {
    "dim_flip": op_dim_flip,
    "face_flip": op_face_flip,
    "level": op_level,
    "connective": op_connective,
    "kan_swap": op_kan_swap,
    "lambda_swap": op_lambda_swap,
    "unseal": op_unseal,
    "seal": op_seal,
    "drop_unfolding": op_drop_unfolding,
    "rename": op_rename,
}


def mutate(text, rng, max_ops=2):
    header, body = split_header(text)
    applied = []
    for _ in range(rng.randint(1, max_ops)):
        names = list(OPERATORS)
        rng.shuffle(names)
        for name in names:
            new = OPERATORS[name](body, rng)
            if new is not None and new != body:
                body = new
                applied.append(name)
                break
    return (header + body, applied) if applied else (None, [])


def run_kernels(cores, path, axioms, timeout):
    out = {}
    for label, (exe, kernel) in cores.items():
        r = baseline.run_one(exe, path, kernel, timeout)
        out[label] = {k: r[k] for k in ("exit", "verdict", "got_kind", "item", "secs", "last")}
    return out


def is_split(res):
    verdicts = {r["verdict"] for r in res.values()}
    crash = any(r["verdict"].startswith("other") for r in res.values())
    return len(verdicts) > 1 or crash


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("antt_dir")
    ap.add_argument("outdir")
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("-j", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--plain", help="antt-core built with tools/cfg/plain-way.toml")
    a = ap.parse_args()

    root = Path(a.antt_dir)
    core = str(root / "target/release/antt-core")
    cores = {"new": (core, "new"), "proved": (core, "proved")}
    if a.plain:
        cores["plain"] = (a.plain, "new")
    seeds = baseline.fixtures(root)
    texts = {p: p.read_text(encoding="utf-8") for p in seeds}
    out = Path(a.outdir)
    (out / "splits").mkdir(parents=True, exist_ok=True)
    work_dir = out / "work"
    work_dir.mkdir(exist_ok=True)
    seen = set()
    deadline = time.monotonic() + a.minutes * 60
    rng_master = random.Random(a.seed)

    def one(task_id):
        rng = random.Random(rng_master.random() + task_id)
        seed = rng.choice(seeds)
        text, ops = mutate(texts[seed], rng)
        if text is None:
            return None
        h = hashlib.sha256(text.encode()).hexdigest()[:16]
        if h in seen:
            return {"dup": True}
        seen.add(h)
        path = work_dir / f"{h}.core.antt"
        path.write_text(text, encoding="utf-8")
        res = run_kernels(cores, path, baseline.axioms(text), a.timeout)
        split = is_split(res)
        if split:
            (out / "splits" / f"{h}.core.antt").write_text(text, encoding="utf-8")
        path.unlink()
        rel = seed.relative_to(root / "fixtures")
        return {"id": h, "seed": str(rel), "area": rel.parts[1], "expect": rel.parts[0],
                "ops": ops, "split": split, "res": res}

    n = dups = splits = 0
    t0 = time.monotonic()
    with open(out / "runs.jsonl", "a", encoding="utf-8") as log, ThreadPoolExecutor(a.j) as ex:
        task = 0
        while time.monotonic() < deadline:
            batch = list(ex.map(one, range(task, task + 200)))
            task += 200
            for r in batch:
                if r is None:
                    continue
                if r.get("dup"):
                    dups += 1
                    continue
                n += 1
                splits += r["split"]
                log.write(json.dumps(r, ensure_ascii=False) + "\n")
            log.flush()
            print(f"{time.monotonic() - t0:.0f}s mutants={n} dups={dups} splits={splits}", file=sys.stderr, flush=True)
    print(f"done: {n} mutants, {dups} duplicates skipped, {splits} splits, {time.monotonic() - t0:.0f}s", file=sys.stderr)


if __name__ == "__main__":
    main()
