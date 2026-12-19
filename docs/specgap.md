# SpecGap: where a verified spec disagrees with what its authors meant

## Probe B: differential fuzzing of Rattle's grammar spec

Rattle's parser is proved to agree with `compiler/syntax/specs/Grammar.antt`, a grammar written as
an AnTT function from source text to syntax. So a bug in the grammar is a bug the proof can't see.

### Running the grammar without the full compiler build

The full Rattle build needs about 32 GiB and 4 to 6 hours. It isn't needed here. Rattle's
reference front end (`reference/`) is a plain AnTT project that mounts the syntax specs, and
`antt check reference` passes on its own in about 8 s (385 modules, 7,289 declarations).

`specgap/grammar_probe.py` adds one small AnTT project next to it, mounting the same specs. For
each input it writes two theorems, `Grammar.file text` gives `some` ≡ `true` and ≡ `false`,
proved by `refl` with every `unfoldable` definition of the syntax specs unfolded. `antt check`
admits exactly one of the pair, which is the grammar's answer, computed by AnTT's own evaluator.
For function bodies it calls `Grammar.body (from_source text)` on the body's text, braces
included. If neither theorem is admitted the answer did not compute; that never happened.

### The three known bugs

From modulovalue's post, checked directly against the spec (`results/specgap/known-bugs-results.json`):

| case | input | grammar says |
|---|---|---|
| 1, bug | `#[allow(unreachable_patterns)]` before `'a' =>` in a match | refused |
| 1, control | the same with `1 =>` | accepted |
| 2, bug | `trait Shown: spec {}` | refused |
| 2, control | `trait Shown: spec + Sized {}` | accepted |
| 3, bug | `fn f() -> impl Copy for "x86-64-v3" { .. } { 1 }` | refused |
| 3, controls | same with `ensures { .. }`; same with `-> u8` | both accepted |

### Automatic rediscovery

`specgap/gen_variants.py` takes 11 small accepted programs (traits with bounds, functions with
plain, `impl` and generic return types, a `where` clause, and four bodies) and applies generic
operators: swap an integer literal for a literal of another kind, swap a bound name for a
contextual keyword, reorder bounds, add a function clause (`ensures`, `requires`, a target clause,
`decreases`), add an attribute before an expression or a match arm. That gives 161 variants.
`specgap/flag.py` flags a variant when its seed is accepted, the variant is refused, and the same
operator is accepted elsewhere (for literal swaps: another literal kind is accepted in the same
spot).

All 11 seeds were accepted. 16 variants were flagged (`results/specgap/grammar-v1-flags.txt`).
I went through them by hand:

| flagged inputs | verdict |
|---|---|
| hint before a `'a'`, `"a"`, `b'a'` or `b"a"` match arm (refused; `1.0`, `true`, `1` accepted) | **bug 1, rediscovered**, matches the post: string, char and byte literals |
| `trait Shown: spec {}` | **bug 2, rediscovered** |
| `trait Shown: Copy + spec {}`, `fn f() -> impl spec { 1 }`, `fn f() -> impl Copy + spec { 1 }`, `fn f<T>(x: T) -> T where T: spec { x }` | **new triggers of bug 2**: a bound named `spec` as the last bound is read as a contract in `impl` return types and `where` clauses too, not only supertraits |
| `fn f() -> impl Copy for "x86-64-v3" { .. } { 1 }`, same with `impl Copy + Sized` | **bug 3, rediscovered** |
| `fn f<T>(x: T) -> T where T: Copy for "x86-64-v3" { .. } { x }` | **new trigger of bug 3**: a target clause after a `where` clause's bounds is refused |
| 4 variants with `where` as a bound name | false positives: `where` is a Rust keyword, so refusing it is right. The accepted `trait Shown: where {}` is empty bounds followed by an empty `where` clause, which Rust allows too |

Each of the 5 new inputs was checked again from a clean cache next to a control that adds one more
bound or swaps the clause (`specgap/new_triggers.json`, `results/specgap/new-triggers-results.json`):
every new input refused, every control accepted.

So the generator finds all three known bugs with no knowledge of them beyond the program shapes
in its seeds. The 5 new inputs are new triggers of bugs 2 and 3, not new root causes. I have not
reported them anywhere.

`requires`, `ensures`, `decreases`, `ghost` and `proof` as bound names were refused everywhere, so
they were not flagged; whether Rattle means to reserve them is a question for its authors.

## Probe A: weak specs (prototype on Dafny)

Idea: for a contract, try degenerate implementations (always reject, empty result, identity,
constant, ignore an argument). If one verifies, the contract doesn't pin down the behaviour its
author wanted.

Rattle contracts need the full compiler to verify, so this is a prototype on Dafny 4.9.1 (z3
4.8.12), with four contracts I wrote, each in a weak and a strong form, and an honest
implementation as a control (`weakspec/specs.json`, `results/weakspec/dafny-results.json`):

| contract | degenerate bodies that verify against the weak form | against the strong form |
|---|---|---|
| `Pay(balance, amount)`: if ok, enough money and balance reduced | always reject | none |
| `Sort(a)`: output is sorted | empty output; constant `[0]` | none |
| `Find(a, x)`: -1 or a valid index of `x` | always -1 | none |
| `Max(a)`: result is ≥ every element | none of the three tried | none |

The honest implementation verifies against all 8 contracts. 3 of 4 weak contracts admit a
degenerate body; the probe misses the weak `Max` (it admits any upper bound, which none of my
three degenerate bodies is). These contracts are toy examples I wrote, so this shows the harness
works, not a finding about Rattle. Running it on Rattle's own contracts needs the full build.
