# Notes on AnTT's trusted base

Read from the files at commit `3237c14`. Paths are relative to the Rattle repo.

## Claims checked against the source

| claim | where | holds? |
|---|---|---|
| Two kernels, a fast one trusted by `antt check` and a slow one verified via Aeneas | `antt/README.md`, "Trusted base" | yes |
| `antt-core --kernel proved\|new\|both` | `antt/docs/core-checker.md`, options table | yes; `proved` is the default, `new` is the main kernel |
| The two kernels may share a fault | `core-checker.md`, "What it trusts" | yes, verbatim |
| About 2,293 core fixtures, `accept/` and `reject/` by area | `antt/fixtures/` | yes, 1,116 + 1,177; 13 areas |
| Reject fixtures have accepted twins | `antt/fixtures/README.md` | partly: 398 `…Twin` files, 239 rejects name a twin on a `-- twin:` line |
| Build with `overflow-checks = true` or wrapping arithmetic can prove `⊥` | `antt/README.md`, "Embedding" | yes; set in the workspace `[profile.release]`, and `Kernel::open` checks it for the proved kernel's four crates but not `num-bigint` (`proved.md`) |
| Build takes ~15 min and ~9 GiB | `antt/README.md` | 14 min 34 s on a 4-core Xeon, 15 GiB box |

## What the proved kernel's theorem does and doesn't say

From `antt/docs/kernel/proved.md`:

- If the translated kernel accepts a set of items with no axiom and no missing body, the set has a
  model, and no unsealed definition has an empty data type such as `⊥` as its type.
- It does not cover the rules of `theory.md` exactly (the proof's rules are looser in places:
  cumulative universes, dropped annotations, a sealed constant is its definition), sealing,
  `antt-judge`, anything under an axiom, a live session, or that a refusal is right.
- The proof is not published. The script that builds it is not published.

## Things `antt-core` refuses by design

Two accept fixtures, `accept/core/OwnConstructorNamedPrimTwin` and
`accept/core/UsersNameUnderPrimTwin`, are accepted by `antt check` but refused by `antt-core` with
"no input may declare a name under Prim". `core-checker.md` says this is on purpose: native code
answers for some `Prim` definitions, so a forged one could prove false. Both kernels refuse them the
same way, so they are not a kernel disagreement.

## Where the threat model lives

AnTT has no file named "threat model". The Rattle-level ones are `rattle/docs/THREAT_MODEL.md` and
`THREAT_MODEL_DETAILS.md`. They list AnTT's kernel, elaborator and cache as trusted, note that "no
person has read the kernel line by line", and say the AI audit of `rattle/` did not cover AnTT.
AnTT's own trusted base is in `antt/README.md`, `antt/docs/overview.md` and `core-checker.md`.

## Prior testing upstream

So that nobody mistakes simple mutation for new ground: `antt/docs/soundness-ledger.md` (about the
old kernel) and `antt/docs/kernel/judge.md` describe an unpublished reference checker run over every
core fixture and around 15,000 mutants, and a `plain-way.toml` build that switches off the main
kernel's optimisations and must not change any verdict.
