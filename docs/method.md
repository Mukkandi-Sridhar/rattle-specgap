# Method

## What is being compared

AnTT ships two kernels behind the same wire format:

- `kernels/judge`, the main kernel. `antt check` trusts its verdicts. In `antt-core` it is
  `--kernel new`.
- `kernels/proved`, the slow kernel. Its rules were translated to Lean with Charon and Aeneas, and
  that translation is proved sound. The proof is not published. In `antt-core` it is the default,
  `--kernel proved`.

`antt-core` reads core text (`.core.antt`) directly, with no elaborator, so a fixture goes to a
kernel with nothing in between but the core-text reader and the wire.

## Baseline run (done)

For each of the 2,293 core fixtures (see `corpus/seeds.md`):

1. Run `antt-core --kernel new FILE`, `--kernel proved FILE` and `--kernel both FILE` as three
   separate processes, each with its own empty `ANTT_CACHE_DIR`.
2. If the file declares axioms, pass their names with `--allow-axioms`. Without this the three
   fixtures with level-parameterised axioms (`axiom pick {α} : …`) are refused for an
   unlisted axiom, which is a harness mistake, not a kernel verdict.
3. Map the exit status to a verdict: 0 accept, 1 reject, 2 usage, 3 limit (per
   `antt/docs/core-checker.md`). Parse the refused item and error kind from the refusal line.
4. Compare: each kernel against the fixture's `-- expect:` header, and `new` against `proved`.

`--kernel both` is not enough on its own: it runs the main kernel first and stops at its first
refusal, so on a reject fixture the proved kernel never runs. The separate runs are the real
comparison.

### What counts as a finding

- `new` accepts and `proved` rejects, or the other way round. Exit status 3 (a limit) on one side is
  logged apart, since the proved kernel counts steps its own way and can hit a limit where the main
  kernel passes (`antt/docs/kernel/proved.md`, "Where it differs").
- A different error kind on a file both kernels reject is **not** a finding. `proved.md` says the
  proved kernel "may name another kind for the same refusal" and that fixtures pin the main
  kernel's kinds. They are listed in the summary anyway.

## Caveats that shape any result

- The proved kernel "was ported from the main one, so they may share a fault where its proof is
  silent" (`core-checker.md`). Agreement between the two is evidence, not proof.
- The proof covers less than the full theory (`proved.md`, "What is not"): it says nothing about
  sealing or about `antt-judge`, gives no model under an axiom, and doesn't show that a refusal is
  right. A split on a `sealed/` or `axioms/` fixture is weaker evidence than one in `core/`.
- The fixtures are part of AnTT's own gate, and upstream also checks every core fixture against an
  unpublished reference checker. Zero disagreements on stock fixtures is the expected result; it
  shows the harness is wired correctly. New ground needs inputs the gate has never seen.
