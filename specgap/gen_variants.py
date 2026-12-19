#!/usr/bin/env python3
"""Generate near-identical program pairs for the grammar probe.

Seeds are small accepted programs, one per common shape. Operators are generic, not aimed at the
known bugs: swap a literal for a literal of another kind, swap an identifier for a contextual
keyword, reorder or drop bounds, swap one function clause for another, add an attribute before an
expression or pattern. A pair is flagged when the seed is accepted, the variant is refused, and
the same operator applied to another seed is accepted.

Usage: gen_variants.py > cases.json
"""
import json
import re

SEEDS = [
    ("file", "trait_one_bound", "trait Shown: Sized {}\n"),
    ("file", "trait_two_bounds", "trait Shown: Copy + Sized {}\n"),
    ("file", "fn_ret_ty", "fn f() -> u8 { 1 }\n"),
    ("file", "fn_ret_impl", "fn f() -> impl Copy { 1 }\n"),
    ("file", "fn_ret_impl_two", "fn f() -> impl Copy + Sized { 1 }\n"),
    ("file", "fn_generic", "fn f<T: Copy>(x: T) -> T { x }\n"),
    ("file", "fn_where", "fn f<T>(x: T) -> T where T: Copy { x }\n"),
    ("body", "match_int", "{ match c { 1 => 1, _ => 0, } }"),
    ("body", "let_int", "{ let x = 1; x }"),
    ("body", "call_int", "{ f(1) }"),
    ("body", "if_int", "{ if c { 1 } else { 0 } }"),
]
LITERALS = ["'a'", '"a"', "b'a'", 'b"a"', "1.0", "true"]
KEYWORDS = ["spec", "requires", "ensures", "ghost", "decreases", "proof", "for", "where", "impl", "dyn"]
CLAUSES = ['ensures { .. }', 'requires { .. }', 'for "x86-64-v3" { .. }', 'decreases { .. }']
HINT = "#[allow(unreachable_patterns)] "


def variants(text):
    """Yield (operator, variant text)."""
    for lit in LITERALS:
        for m in re.finditer(r"(?<![\w.])1(?![\w.])", text):
            yield f"literal->{lit}", text[: m.start()] + lit + text[m.end():]
    for kw in KEYWORDS:
        for word in ("Sized", "Copy"):
            if re.search(rf"\b{word}\b", text):
                yield f"ident->{kw}", re.sub(rf"\b{word}\b", kw, text, count=1)
    m = re.search(r"(\w+) \+ (\w+)", text)
    if m:
        yield "bounds-swap", text[: m.start()] + f"{m.group(2)} + {m.group(1)}" + text[m.end():]
    if text.startswith("fn "):
        i = text.find("{", text.find(")"))
        for c in CLAUSES:
            yield f"clause:{c.split()[0]}", text[:i] + c + " " + text[i:]
    for m in re.finditer(r"(?<=\{ )(?:match c \{ )?(?=1)", text):
        yield "hint-before", text[: m.end()] + HINT + text[m.end():]
    # hint before a match arm whose pattern is then changed to each literal kind
    if "match c {" in text:
        for lit in LITERALS:
            v = text.replace("match c { 1 =>", f"match c {{ {HINT}{lit} =>")
            yield f"hint+arm-literal->{lit}", v


def main():
    cases, n = [], 0
    for kind, name, text in SEEDS:
        cases.append({"name": f"s_{name}", "kind": kind, "text": text, "seed": name, "op": "seed"})
        seen = set()
        for op, v in variants(text):
            if v in seen or v == text:
                continue
            seen.add(v)
            n += 1
            cases.append({"name": f"v{n}", "kind": kind, "text": v, "seed": name, "op": op})
    print(json.dumps(cases, indent=1))


if __name__ == "__main__":
    main()
