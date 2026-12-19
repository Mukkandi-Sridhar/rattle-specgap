# rattle-specgap

Auditing Anthropic's Rattle and its AnTT proof assistant: differential testing (fuzzing) of AnTT's fast kernel against its Aeneas-verified kernel, and finding gaps between what verified code's specs say and what their authors meant.

## Why

[Rattle](https://github.com/anthropics/rattle) is Anthropic's verified, Rust-like systems language, released on 17 December 2026 as a research preview. Every proof in it is checked by AnTT, and AnTT ships two kernels: a fast one that `antt check` trusts, and a slow one whose rules are proved sound in Lean via [Aeneas](https://github.com/AeneasVerif/aeneas). AnTT's own docs say the slow kernel was ported from the fast one, "so they may share a fault where its proof is silent", and that it can name a different error for the same refusal.

If the two kernels ever disagree on whether a term type-checks, one of them is wrong. That makes them a natural pair for differential testing. This repo does that, starting from a baseline on AnTT's own fixtures.

## Results so far

Rattle commit `3237c14`, all 2,293 core-text fixtures, each kernel run as its own process with an empty cache.

| | `--kernel new` (main) | `--kernel proved` | `--kernel both` |
|---|---:|---:|---:|
| fixtures run | 2,293 | 2,293 | 2,293 |
| accepted | 1,114 | 1,114 | 1,114 |
| rejected | 1,179 | 1,179 | 1,179 |
| verdict matches the fixture's `-- expect:` header | 2,291 | 2,291 | 2,291 |
| error kind matches the header (of 1,177 expected rejects) | 1,125 | 1,107 | 1,125 |
| slowest single fixture | 0.14 s | 0.44 s | 0.19 s |

- **Main vs proved kernel: 0 accept/reject disagreements.** On every rejected fixture both kernels refuse the same definition.
- 18 rejected fixtures get a different error kind from each kernel (13 in `cubical/` and `universe/`, 5 in `indexed-families/`, `hits/` and `theory/`). AnTT documents this as allowed, so it's listed, not counted as a finding. Full list in [`results/baseline-3237c14.summary.txt`](results/baseline-3237c14.summary.txt).
- The 2 header mismatches are the same for both kernels: two accept fixtures declare names under `Prim`, which `antt-core` refuses on purpose. `antt check` accepts both. Details in [`docs/trusted-base-notes.md`](docs/trusted-base-notes.md).
- 52 of the expected rejects are `Parse` errors from the core-text reader, which prints no kind in the format the runner matches. That's why the kind column is short of 1,177.
- The full run (6,879 `antt-core` processes) takes 41 to 46 s on 4 cores. I ran it three times with identical counts.

Zero disagreements here is what you'd expect: these fixtures are part of AnTT's own test gate. The baseline shows the harness works. The interesting part is mutated inputs the gate has never seen, which is next.

## Reproduce

Needs x86-64 Linux, [rustup](https://rustup.rs/), a C compiler, Python 3, about 9 GiB of RAM and 15 minutes for the build.

```sh
git clone https://github.com/Mukkandi-Sridhar/rattle-specgap && cd rattle-specgap
./scripts/build_antt.sh     # clones Rattle at 3237c14, builds antt and antt-core
./scripts/reproduce.sh      # runs every fixture under new, proved and both; writes results/
```

`RATTLE_DIR=/path/to/rattle` reuses an existing clone. `JOBS=N` sets parallelism. On an Apple Silicon Mac, use an x86-64 Linux VM or a cloud box; AnTT is only tested upstream on x86-64 Linux.

## Method

See [`docs/method.md`](docs/method.md). In short: `antt-core` reads core text with no elaborator, so each fixture goes straight to a kernel. Each kernel runs separately because `--kernel both` stops at the main kernel's first refusal and never asks the proved kernel. Axioms a fixture declares are passed with `--allow-axioms`. Exit status 0/1/3 maps to accept/reject/limit.

## Limitations

- So far this is only the stock fixtures. No mutants yet, so no new inputs have been tested.
- Agreement between the kernels doesn't mean both are right. They may share a fault, and the proved kernel's proof is unpublished and covers less than the full theory (no sealing, nothing under axioms).
- I did not run AnTT's own `cargo test` fixture gate, only `antt-core` on the fixture files.
- Upstream already checks every core fixture against an unpublished reference checker and ran about 15,000 mutants against it. Simple mutation is not new ground.
- Only tested on one machine: Ubuntu 24.04, 4-core Intel Xeon at 2.3 GHz, 15 GiB RAM.

## Related work

- Modestas Valauskas, [Three bugs in Anthropic's verified Rattle parser](https://modulovalue.com/blog/bugs-in-a-verified-parser/) (December 2026). The parser is proved to match its grammar, but the grammar rejects programs it was meant to accept. Found by hand.
- [VerifyThisBench: Joint Evaluation of Code, Specifications, and Proofs](https://arxiv.org/abs/2505.19271), Deng et al.
- [Can LLMs Reason About Program Semantics? A Comprehensive Evaluation of LLMs on Formal Specification Inference](https://arxiv.org/abs/2503.04779), Le-Cong et al.
- [LiveFMBench: Unveiling the Power and Limits of Agentic Workflows in Specification Generation](https://arxiv.org/abs/2605.01394), Xu et al.
- [Are LLM-Generated Formal Specifications Faithful to Their Requirements?](https://arxiv.org/abs/2610.32053), Wang et al.
- Alastair F. Donaldson, [From Formal Methods to Fuzzing and Back](https://arxiv.org/abs/2611.12338).
- [Aeneas](https://github.com/AeneasVerif/aeneas), used upstream to verify AnTT's slow kernel.

## Citation

See [`CITATION.cff`](CITATION.cff).

## Author

Mukkandi Sridhar, B.Tech CSE (AI & ML), RGMCET. GitHub: [@Mukkandi-Sridhar](https://github.com/Mukkandi-Sridhar).

## License

Apache-2.0, same as Rattle. Rattle and AnTT are Anthropic's; this repo only references their fixtures by path.
