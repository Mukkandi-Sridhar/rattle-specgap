#!/usr/bin/env python3
"""Ask Rattle's grammar spec (compiler/syntax/specs/Grammar.antt) whether it accepts programs.

Usage: grammar_probe.py RATTLE_DIR CASES.json OUTDIR

CASES.json is a list of {"name", "kind": "file"|"body", "text"}. For each case this writes two
AnTT theorems, `Grammar.file text` (or `Grammar.body (from_source text)`) is some ≡ true, and
≡ false, both proved by refl, into a small AnTT project that mounts the spec the way Rattle's
reference front end does. `antt check` admits exactly one of the pair when the grammar computes
an answer; if it admits neither, the answer did not compute.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = {
    "name": "SpecGapProbe",
    "mounts": {
        "Rattle.syntax.specs": "../syntax",
        "Rattle.base.specs": "../base",
        "Rattle.limits.specs": "../limits",
        "Rattle.core.specs": "../core",
        "Rattle.std_lemmas.specs": "../std_lemmas",
        "Rattle.syntax.types": "../syntax_types",
        "RattleGenerated": "../generated",
        "RattleLemmas": "../lemmas",
        "RattleLanguage": "../../../logic/semantics/language",
        "native": "../../../antt/lib/native",
        "std": "../../../antt/lib",
    },
    "native-extensions": ["nat", "char", "string"],
}

HEAD = """from Rattle.syntax.specs.Grammar use file, body
from Rattle.syntax.specs.Input use from_source
from Prim.Native.Nat use ℕ
from std.Bool use Bool, true, false
from std.List use List, [], ◌∷◌
from std.Option use Option, none, some
from std.Path use refl, ◌≡◌

ok : {A : Type 0} → Option A → Bool
ok none = false
ok (some _) = true

"""


def bytes_term(text):
    return " ∷ ".join(str(b) for b in text.encode("utf-8")) + " ∷ []"


def unfoldable_names(rattle):
    """Every definition marked `unfoldable` in the syntax specs, fully qualified."""
    specs = rattle / "reference/mounts/syntax/src"
    names = []
    for f in sorted(specs.rglob("*.antt")):
        mod = ".".join(f.relative_to(specs).with_suffix("").parts)
        for m in re.finditer(r"^unfoldable (?:pub )?([a-z_][A-Za-z0-9_]*) :", f.read_text(), re.M):
            names.append(f"Rattle.syntax.specs.{mod}.{m.group(1)}")
    return names


def module(cases, unfold):
    out = [HEAD]
    for c in cases:
        n = c["name"]
        arg = f"({bytes_term(c['text'])})"
        call = f"file {arg}" if c["kind"] == "file" else f"body (from_source {arg})"
        for want in ("true", "false"):
            out.append(f"{n}_{want} : ok ({call}) ≡ {want}\nunfolding ok {unfold}\n{n}_{want} = refl\n")
    return "\n".join(out)


def main():
    rattle, cases_path, outdir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    cases = json.loads(cases_path.read_text())
    proj = rattle / "reference/mounts/specgap_probe"
    (proj / "src").mkdir(parents=True, exist_ok=True)
    (proj / "antt-project.json").write_text(json.dumps(PROJECT, indent=2))
    (proj / "src/Lib.antt").write_text("pub mod Cases\n")
    (proj / "src/Cases.antt").write_text(module(cases, " ".join(unfoldable_names(rattle))), encoding="utf-8")
    antt = rattle / "antt/target/release/antt"
    if not antt.exists():
        antt = rattle.parent / "antt/target/release/antt"
    with tempfile.TemporaryDirectory() as cache:
        p = subprocess.run([str(antt), "check", str(proj)], capture_output=True, text=True,
                           env={"ANTT_CACHE_DIR": cache, "PATH": "/usr/bin:/bin"})
    log = p.stdout + p.stderr
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "antt-check.log").write_text(log)
    results = []
    for c in cases:
        refused = {w for w in ("true", "false") if re.search(rf"\b{c['name']}_{w}\b", log)}
        admitted = {"true", "false"} - refused
        answer = admitted.pop() if len(admitted) == 1 else "did-not-compute"
        results.append({**c, "accepted": {"true": True, "false": False}.get(answer, answer)})
    (outdir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    for r in results:
        print(f"{str(r['accepted']):16s} {r['name']}")
    print(f"antt check exit {p.returncode}")


if __name__ == "__main__":
    main()
