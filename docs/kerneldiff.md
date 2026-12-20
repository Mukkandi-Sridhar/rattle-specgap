# KernelDiff: mutation campaigns

`scripts/kerneldiff.py` mutates AnTT's core fixtures and runs each mutant through `antt-core`
under several kernels, each in its own process with an empty `ANTT_CACHE_DIR`:

- `new`: the main kernel (`kernels/judge`), what `antt check` trusts.
- `proved`: the slow kernel, verified via Aeneas.
- `plain` (campaign B): the main kernel built with `tools/cfg/plain-way.toml`, which switches off
  every optimisation that `antt/docs/kernel/judge.md` lists with a "plain way". Upstream says no
  verdict may change between the two builds.

A **split** is any mutant on which the kernels give different verdicts (accept, reject, limit,
timeout), or on which any kernel exits with a status other than 0, 1, 2 or 3.

## Operators

Applied to the body of a fixture, never to its header or comments; one or two per mutant.

| operator | what it does |
|---|---|
| `dim_flip` | a standalone `0` ↔ `1` (dimension endpoints, numerals) |
| `face_flip` | `= 0` ↔ `= 1` in a face |
| `level` | `Type n` to n+1, n-1, or a boundary value (2²⁴, 2³¹, 2³², 2⁶³, 2⁶⁴ and their neighbours) |
| `connective` | `∧` ↔ `∨` |
| `kan_swap` | swap the two endpoints after `coe`, `hcom` or `com` |
| `lambda_swap` | `λ x y.` → `λ y x.` |
| `seal` / `unseal` | add or remove `sealed` on a definition |
| `drop_unfolding` | remove an `unfolding` line (never applied: the core fixtures write unfolding differently) |
| `rename` | replace one use of a defined name with another defined name from the file |

## Results

Rattle commit `3237c14`, 4-core Xeon, 15 GiB, `-j 4`.

| | campaign A | campaign B |
|---|---:|---:|
| kernels | new, proved | new, plain, proved |
| seed | 1 | 2 |
| wall time | 503 s | 601 s |
| distinct mutants run | 31,882 | 25,872 |
| rejected by every kernel | 29,337 | 23,700 |
| accepted by every kernel | 2,545 | 2,172 |
| limits or timeouts | 0 | 0 |
| **splits** | **0** | **0** |
| same verdict, different error kind (new vs proved) | 301 | 242 |
| same verdict, different error kind (new vs plain) | n/a | 0 |
| same verdict, different refused item | 0 | 0 |

47,872 distinct mutants across both campaigns. Every one of the 13 areas got mutants; per-area and
per-operator counts are in `results/kerneldiff/`.

155 mutants of reject fixtures were accepted by both kernels in campaign A. That is expected: the
mutation changes the statement, and both kernels agree on the new one.

## What this does and doesn't show

- No disagreement between the main and proved kernels, or between the optimised and plain main
  kernel, on ~48k inputs the fixture gate has never seen.
- The mutator saturates: in campaign A a third of generated mutants were duplicates by the end.
  Token-level operators don't reach deep. Most mutants are rejected early; only about 7% are
  accepted by every kernel, so most of the run tests the refusal paths.
- No coverage was measured, so I can't say how much of either kernel these mutants reached.
- Agreement doesn't mean both are right: the proved kernel was ported from the main one and may
  share a fault where its proof is silent.

## Next steps that would make this stronger

- A typed mutator over `antt-text`'s syntax tree, so more mutants stay well-typed.
- Coverage-guided selection with an instrumented build of `kernels/judge`.
- Operators aimed at specific devices in `judge.md` (sharing, remembered calls, attempts given up).
