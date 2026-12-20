# rattle-specgap

**Testing Anthropic's Rattle and its AnTT proof checker.** 47,872 mutated programs through AnTT's fast kernel and its proved kernel with 0 disagreements, plus a grammar-spec fuzzer that finds all three known bugs in Rattle's verified parser spec on its own.

[![CI](https://github.com/Mukkandi-Sridhar/rattle-specgap/actions/workflows/ci.yml/badge.svg)](https://github.com/Mukkandi-Sridhar/rattle-specgap/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Rattle commit 3237c14](https://img.shields.io/badge/Rattle-3237c14-orange.svg)](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)

![0 mistakes found in the code checker of Anthropic's Rattle after 47,872 attempts](docs/assets/social-preview.png)

rattle-specgap is an independent audit of [Rattle](https://github.com/anthropics/rattle), Anthropic's formally verified, Rust-like systems language, and of AnTT, the proof assistant that checks every Rattle proof. It does two things:

1. **KernelDiff:** differential testing and mutation fuzzing of AnTT's fast kernel against its slow kernel, whose rules are proved sound in Lean via Aeneas.
2. **SpecGap:** fuzzing Rattle's verified grammar spec for places where the spec refuses programs its authors meant to accept.

## At a glance

| What was tested | Result |
|---|---|
| AnTT's 2,293 core fixtures, fast kernel vs proved kernel | **0** disagreements |
| 47,872 mutants of those fixtures, through both kernels and a no-optimisations build | **0** disagreements, no crashes or timeouts |
| Fuzzing Rattle's grammar spec | all **3** known spec bugs found automatically, plus 5 new inputs with the same root causes |
| Soundness bugs found in AnTT | none |

Full numbers and limits are below. To run it yourself, see [Quick start](#quick-start).

## Why

[Rattle](https://github.com/anthropics/rattle) is Anthropic's verified, Rust-like systems language, released on 17 December 2026 as a research preview. Every proof in it is checked by AnTT, and AnTT ships two kernels: a fast one that `antt check` trusts, and a slow one whose rules are proved sound in Lean via [Aeneas](https://github.com/AeneasVerif/aeneas). AnTT's docs say the slow kernel was ported from the fast one, "so they may share a fault where its proof is silent". If the two ever disagree on whether a term type-checks, one of them is wrong.

Proofs also only cover what the spec says. Rattle's parser is proved to match its grammar spec, but [three bugs](https://modulovalue.com/blog/bugs-in-a-verified-parser/) were found where the spec itself refuses programs it was meant to accept. That was by hand. This repo tries to do it automatically.

## Results

All on Rattle commit `3237c14`, one 4-core Xeon box with 15 GiB.

### KernelDiff: fast kernel vs proved kernel

| run | inputs | kernels | splits (different verdicts) |
|---|---:|---|---:|
| stock fixtures | 2,293 | main, proved, both | **0** |
| mutation campaign A | 31,882 mutants | main, proved | **0** |
| mutation campaign B | 25,872 mutants | main, main with optimisations off, proved | **0** |

- 47,872 distinct mutants of the 2,293 core fixtures, across all 13 areas (cubical, universe, hits, sealed, ...). About 8% are accepted by every kernel, the rest rejected by every kernel.
- On every rejected input all kernels refuse the same definition. The main and proved kernels name a different error kind on 18 fixtures and on 301 and 242 mutants; AnTT documents this as allowed. The optimised and plain builds of the main kernel never differ, not even in kind.
- No limits, timeouts or crashes.
- Nothing that looks like a soundness bug.

Details: [`docs/kerneldiff.md`](docs/kerneldiff.md), baseline in [`results/baseline-3237c14.summary.txt`](results/baseline-3237c14.summary.txt).

### SpecGap probe B: fuzzing Rattle's grammar spec

Rattle's grammar spec can be evaluated with AnTT alone, through the reference front end's project, without the 32 GiB compiler build. A generator applies generic operators (swap literal kinds, swap a bound for a contextual keyword, add a clause, add an attribute) to 11 small programs, giving 161 variants, and flags inconsistent accept/refuse pairs.

| | result |
|---|---|
| modulovalue's bug 1 (hint before a char literal in a match arm) | found automatically; also string, byte and byte-string literals |
| bug 2 (a bound named `spec`) | found automatically, plus 4 new triggers: after `+`, in `impl spec` return types, `impl Copy + spec`, and `where T: spec` |
| bug 3 (target clause after bounds) | found automatically, plus 1 new trigger: after a `where` clause |
| false positives | 4, all with `where` as a bound name, which Rust also refuses |

The new triggers share root causes with bugs 2 and 3; they are not new bugs. Details: [`docs/specgap.md`](docs/specgap.md).

### SpecGap probe A: weak specs (Dafny prototype)

Degenerate implementations (always reject, empty output, always -1) verify against 3 of 4 weak contracts and against 0 of 4 strengthened ones, with honest implementations verifying against all 8. The contracts are toy examples I wrote to test the harness; Rattle's own contracts need the full build, which I haven't run.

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
No. Across 2,293 fixtures and 47,872 mutants the two kernels never gave different verdicts. That is evidence, not proof: the kernels may share a fault, and the mutator is token-level.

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

See [`CITATION.cff`](CITATION.cff).

## Author

Mukkandi Sridhar, Applied AI Engineer

GitHub: [@Mukkandi-Sridhar](https://github.com/Mukkandi-Sridhar).

## License

Apache-2.0, same as Rattle. Rattle and AnTT are Anthropic's; this repo only references their fixtures by path.
