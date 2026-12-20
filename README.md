# rattle-specgap

**Differential testing and spec-gap audit of Anthropic's Rattle language and its AnTT proof checker.**

[![CI](https://github.com/Mukkandi-Sridhar/rattle-specgap/actions/workflows/ci.yml/badge.svg)](https://github.com/Mukkandi-Sridhar/rattle-specgap/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Rattle commit 3237c14](https://img.shields.io/badge/Rattle-3237c14-orange.svg)](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)

| 47,872 | 0 | 2,293 | 3 of 3 |
|:---:|:---:|:---:|:---:|
| mutated programs run through both AnTT kernels | disagreements between the kernels | AnTT core fixtures checked as a baseline | known Rattle grammar-spec bugs found again by the fuzzer, plus 5 new inputs |

![0 mistakes found in the code checker of Anthropic's Rattle after 47,872 attempts](docs/assets/social-preview.png)

## What this is

[Rattle](https://github.com/anthropics/rattle) is Anthropic's formally verified, Rust-like systems language, released on 17 December 2026 as a research preview. Every proof in Rattle is checked by AnTT, a proof assistant with two kernels: a fast one that `antt check` trusts, and a slow one whose rules are proved sound in Lean via [Aeneas](https://github.com/AeneasVerif/aeneas).

A Rattle proof can still be wrong in two ways: the checker that accepts it has a bug, or the spec it proves is not what the authors meant. This repo tests both:

1. **KernelDiff** runs AnTT's fast and proved kernels on the same inputs, including 47,872 mutated programs, and looks for any input where they give different verdicts. A split would mean one of them is wrong.
2. **SpecGap** fuzzes Rattle's grammar spec, the spec its parser is proved against, and looks for programs the spec refuses even though a near-identical program is accepted.

## Key findings

1. **The fast and proved kernels never disagreed.** On all 2,293 core fixtures and 47,872 mutants of them, across all 13 areas of the theory, the fast and proved kernels never disagreed on accept or reject. On 25,872 of those mutants, a third build of the fast kernel with its optimisations turned off agreed too. No crashes, timeouts or limit hits.
2. **The grammar-spec fuzzer found all three known spec bugs.** Three bugs in Rattle's grammar spec were [found by hand](https://modulovalue.com/blog/bugs-in-a-verified-parser/) in December 2026. A differential fuzzer over the spec flagged all three, plus five more inputs that hit the same root causes.
3. **The grammar spec can be tested without the full compiler build.** Rattle's compiler build needs 32 GiB of RAM. The grammar spec can be evaluated with AnTT alone, which builds in about 15 minutes with 9 GiB.

I found no soundness bug in AnTT. Two kernels agreeing does not prove that either is correct; see [Limitations](#limitations). The numbers behind each finding are in [Evidence](#evidence).

## Example: one spec gap the fuzzer flagged

The fuzzer takes a small valid program, makes one generic edit, and compares the result with a control program that differs only slightly. Here the spec refuses a trait bound named `spec` when it comes last, but accepts the same bound when another bound follows it:

```rust
trait Shown: spec {}           // refused by the grammar spec
trait Shown: spec + Sized {}   // accepted
```

This is bug 2 from modulovalue's post. The fuzzer found it, and four more places where the same thing happens (`Copy + spec`, `impl spec`, `impl Copy + spec`, `where T: spec`). All inputs and verdicts are in [`results/specgap/`](results/specgap/).

## Evidence

Everything below was run on Rattle commit `3237c14`, on one machine (Ubuntu 24.04, 4-core Intel Xeon at 2.3 GHz, 15 GiB RAM). Each claim links to the committed result file, so you can check the numbers without building anything. The command under each one reruns it after the [Quick start](#quick-start) build.

### 1. Baseline: all core fixtures under both kernels

| | fast kernel (`new`) | proved kernel |
|---|---:|---:|
| fixtures | 2,293 | 2,293 |
| accepted / rejected | 1,114 / 1,179 | 1,114 / 1,179 |
| verdict matches the fixture header | 2,291 | 2,291 |

- Accept/reject disagreements between the kernels: **0**.
- On 18 rejected fixtures the kernels name a different error kind. AnTT's docs say the proved kernel may do this, and both still refuse the same definition.
- The 2 header mismatches are the same in both kernels: two fixtures that declare a name under `Prim`, which `antt-core` refuses on purpose while `antt check` accepts them.
- Ran three times with the same result.

File: [`results/baseline-3237c14.summary.txt`](results/baseline-3237c14.summary.txt), per-run rows in [`results/baseline-3237c14.csv`](results/baseline-3237c14.csv).
Rerun: `./scripts/reproduce.sh`

### 2. KernelDiff: mutation campaigns

The mutator takes each core fixture and applies small token-level edits (flip a dimension or a face, change a universe level, seal or unseal, swap Kan operations or lambdas, rename), then runs every mutant through each kernel.

| campaign | mutants | kernels | all accept | all reject | splits |
|---|---:|---|---:|---:|---:|
| A, seed 1 | 31,882 | fast, proved | 2,545 | 29,337 | **0** |
| B, seed 2 | 25,872 | fast, fast with optimisations off, proved | 2,172 | 23,700 | **0** |
| both, distinct | 47,872 | | 3,515 | 44,357 | **0** |

- Mutants come from all 13 areas of the fixtures (cubical, universe, hits, sealed and others). Per-area counts are in the result files.
- On every mutant that all kernels reject, they refuse the same definition. The error kind differs on 301 mutants in A and 242 in B, which AnTT allows.
- The optimised and plain builds of the fast kernel never differ, not even in error kind.
- No crashes, timeouts or step-limit hits.

Files: [`results/kerneldiff/campaign-A-seed1.txt`](results/kerneldiff/campaign-A-seed1.txt), [`results/kerneldiff/campaign-B-seed2-plain.txt`](results/kerneldiff/campaign-B-seed2-plain.txt). Method: [`docs/kerneldiff.md`](docs/kerneldiff.md).
Quick check: `grep -H splits results/kerneldiff/*.txt`
Rerun: `python3 scripts/kerneldiff.py third_party/rattle/antt out/A --minutes 10 --seed 1` (seeded, but how many mutants fit in 10 minutes depends on the machine)

### 3. SpecGap: fuzzing Rattle's grammar spec

The generator applies four generic edits (swap literal kinds, replace a bound with a contextual keyword, add a clause, add an attribute) to 11 small valid programs. That gives 161 variants. Each one is checked against Rattle's grammar spec under AnTT. A variant is flagged when its starting program is accepted, the variant is refused, and the same edit is accepted on another program (or, for literal swaps, another literal kind is accepted). 16 were flagged.

| | result |
|---|---|
| bug 1: a hint attribute before a char literal in a match arm | flagged; string, byte and byte-string literals fail the same way |
| bug 2: a bound named `spec` in last place | flagged, plus 4 new inputs: `Copy + spec`, `impl spec`, `impl Copy + spec`, `where T: spec` |
| bug 3: a target clause after bounds | flagged, plus 1 new input: after a `where` clause |
| false positives | 4, all using `where` as a bound name, which Rust also refuses |

The 5 new inputs have the same root causes as bugs 2 and 3. They are not new bugs. Each was rechecked in a separate run. Four of them come with a control program that differs only in the reported part, and every control was accepted.

Files: [`results/specgap/grammar-v1-flags.txt`](results/specgap/grammar-v1-flags.txt) (the 16 flags), [`results/specgap/known-bugs-results.json`](results/specgap/known-bugs-results.json), [`results/specgap/new-triggers-results.json`](results/specgap/new-triggers-results.json). Method: [`docs/specgap.md`](docs/specgap.md).
Rerun: `python3 specgap/grammar_probe.py third_party/rattle specgap/known_bugs.json out/known`

### 4. Weak-spec probe (Dafny prototype)

This is a small test of the idea, not a result about Rattle. On four toy contracts I wrote, degenerate implementations (always reject, empty output, always -1) verify against 3 of the 4 weak versions and 0 of the 4 strengthened ones. Honest implementations verify against all 8. Rattle's own contracts need the full compiler build, which I have not run.

File: [`results/weakspec/dafny-results.json`](results/weakspec/dafny-results.json).
Rerun: `python3 weakspec/probe.py weakspec/specs.json out/weakspec` (needs Dafny and Z3)

## Quick start

Needs x86-64 Linux, [rustup](https://rustup.rs/), a C compiler, Python 3, about 9 GiB of RAM and 15 minutes for the build.

```sh
git clone https://github.com/Mukkandi-Sridhar/rattle-specgap && cd rattle-specgap
./scripts/build_antt.sh     # clones Rattle at 3237c14, builds antt and antt-core
./scripts/reproduce.sh      # runs every fixture under each kernel; writes results/
```

Then the other runs:

```sh
R=third_party/rattle
PLAIN=1 ./scripts/build_antt.sh   # adds the plain-way build of antt-core
python3 scripts/kerneldiff.py $R/antt out/A --minutes 10 --seed 1
python3 scripts/kerneldiff.py $R/antt out/B --minutes 10 --seed 2 --plain $R/antt/target-plain/release/antt-core
python3 specgap/grammar_probe.py $R specgap/known_bugs.json out/known
python3 specgap/gen_variants.py > out/cases.json && python3 specgap/grammar_probe.py $R out/cases.json out/v1 && python3 specgap/flag.py out/v1/results.json
python3 weakspec/probe.py weakspec/specs.json out/weakspec    # needs dafny and z3
```

Mutation runs are seeded, but which mutants fit in the time limit depends on machine speed.

## Repository layout

| path | what is in it |
|---|---|
| [`scripts/`](scripts/) | AnTT build script, fixture runner, KernelDiff mutator and campaign summaries |
| [`specgap/`](specgap/) | grammar-spec probe, variant generator, known-bug and new-trigger cases |
| [`weakspec/`](weakspec/) | weak-contract probe (Dafny prototype) |
| [`results/`](results/) | baseline, campaign and probe results, as committed |
| [`docs/`](docs/) | method, KernelDiff and SpecGap write-ups, notes on AnTT's trusted base |
| [`corpus/`](corpus/) | list of AnTT fixtures used as seeds (referenced by path, not copied) |
| [`tests/`](tests/) | unit tests run in CI |

## Limitations

- The mutator is token-level. It saturates (a third of mutants were duplicates by the end of campaign A) and most mutants are rejected early, so refusal paths get most of the testing.
- I didn't measure coverage of either kernel.
- Agreement between kernels doesn't mean both are right. The proved kernel's proof is unpublished and covers less than the full theory (no sealing, nothing under axioms).
- Upstream already checks every core fixture against an unpublished reference checker and ran about 15,000 mutants against it.
- I did not run AnTT's own `cargo test` fixture gate, only `antt-core` on the fixture files.
- The grammar probe starts from 11 hand-picked program shapes, and its flagged pairs were triaged by hand.
- Probe A has not been run on any Rattle contract.
- One machine only: Ubuntu 24.04, 4-core Intel Xeon at 2.3 GHz, 15 GiB RAM.

## FAQ

**What is Rattle?**
Rattle is Anthropic's verified, Rust-like systems programming language, released on 17 December 2026 as a research preview. Every proof in it is checked by AnTT.

**What is AnTT?**
AnTT is the proof assistant behind Rattle. It has two kernels: a fast one (`antt-judge`) that `antt check` trusts, and a slow one ported from it whose rules are proved sound in Lean via Aeneas.

**Did this find a soundness bug in AnTT?**
No. Across 2,293 fixtures and 47,872 mutants the two kernels never gave different verdicts. This does not prove AnTT is sound. The kernels may share a fault, and the mutator only makes token-level edits.

**Did it find new bugs in Rattle's parser spec?**
It found the three bugs that modulovalue reported by hand, and five more inputs that trigger the same root causes as bugs 2 and 3. It found no new root causes.

**Do I need the 32 GiB Rattle compiler build?**
No. The grammar probe runs Rattle's grammar spec with AnTT alone. Building AnTT takes about 9 GiB of RAM and 15 minutes.

**How do I cite this?**
Use the "Cite this repository" button on GitHub, which reads [`CITATION.cff`](CITATION.cff).

## Related work

- Modestas Valauskas, [Three bugs in Anthropic's verified Rattle parser](https://modulovalue.com/blog/bugs-in-a-verified-parser/) (December 2026).
- [VerifyThisBench: Joint Evaluation of Code, Specifications, and Proofs](https://arxiv.org/abs/2505.19271), Deng et al.
- [Can LLMs Reason About Program Semantics? A Comprehensive Evaluation of LLMs on Formal Specification Inference](https://arxiv.org/abs/2503.04779), Le-Cong et al.
- [LiveFMBench: Unveiling the Power and Limits of Agentic Workflows in Specification Generation](https://arxiv.org/abs/2605.01394), Xu et al.
- [Are LLM-Generated Formal Specifications Faithful to Their Requirements?](https://arxiv.org/abs/2610.32053), Wang et al.
- Alastair F. Donaldson, [From Formal Methods to Fuzzing and Back](https://arxiv.org/abs/2611.12338).
- [Aeneas](https://github.com/AeneasVerif/aeneas), used upstream to verify AnTT's slow kernel.

## Citation

GitHub's "Cite this repository" button reads [`CITATION.cff`](CITATION.cff). BibTeX:

```bibtex
@software{sridhar2026rattlespecgap,
  author  = {Sridhar, Mukkandi},
  title   = {rattle-specgap: differential testing of AnTT's kernels and fuzzing Rattle's grammar spec},
  year    = {2026},
  version = {0.2.0},
  url     = {https://github.com/Mukkandi-Sridhar/rattle-specgap},
  license = {Apache-2.0}
}
```

## Author

Mukkandi Sridhar, Applied AI Engineer

GitHub: [@Mukkandi-Sridhar](https://github.com/Mukkandi-Sridhar).

## License

Apache-2.0, same as Rattle. Rattle and AnTT are Anthropic's; this repo only references their fixtures by path.
