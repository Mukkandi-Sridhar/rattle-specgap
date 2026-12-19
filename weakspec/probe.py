#!/usr/bin/env python3
"""Weak-spec probe: does a degenerate implementation still verify against a contract?

Usage: probe.py SPECS.json OUTDIR

For each spec, writes one Dafny file per (contract strength, implementation) and runs
`dafny verify`. A degenerate body that verifies against the weak contract shows the contract is
vacuous for that behaviour; the strong contract and the honest body are controls.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path


def program(sig, clauses, body):
    return sig + "\n" + "\n".join("  " + c for c in clauses) + "\n{\n  " + body + "\n}\n"


def verify(path):
    p = subprocess.run(["dafny", "verify", "--allow-warnings", "--solver-path", shutil.which("z3") or "z3", str(path)], capture_output=True, text=True, timeout=300)
    return p.returncode == 0, (p.stdout + p.stderr).strip().splitlines()[-1:]


def main():
    specs = json.load(open(sys.argv[1]))
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for s in specs:
        impls = dict(s["degenerate"], honest=s["honest"])
        for strength, clauses in (("weak", s["weak"]), ("strong", s["weak"] + s["strong_extra"])):
            for name, body in impls.items():
                f = out / f"{s['name']}_{strength}_{name}.dfy"
                f.write_text(program(s["sig"], clauses, body))
                ok, last = verify(f)
                results.append({"spec": s["name"], "contract": strength, "impl": name, "verifies": ok, "last": last})
                print(f"{s['name']:5s} {strength:6s} {name:15s} {'VERIFIES' if ok else 'fails'}", flush=True)
    (out / "results.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
