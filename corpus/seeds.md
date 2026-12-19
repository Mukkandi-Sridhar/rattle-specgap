# Seed corpus

The seeds are AnTT's own core-text fixtures, used in place. They are not copied into this repo.
`seeds.txt` lists them by path, relative to `antt/` in
[anthropics/rattle](https://github.com/anthropics/rattle) at commit `3237c14`.

2,293 files: 1,116 under `fixtures/accept/`, 1,177 under `fixtures/reject/`.

| area | accept | reject |
|---|---:|---:|
| axioms | 17 | 15 |
| core | 108 | 180 |
| cube | 1 | 1 |
| cubical | 280 | 313 |
| eliminators | 15 | 13 |
| evaluation | 54 | 46 |
| hits | 117 | 109 |
| indexed-families | 109 | 80 |
| kan-data | 34 | 16 |
| sealed | 35 | 57 |
| signatures | 45 | 70 |
| theory | 192 | 161 |
| universe | 109 | 116 |

Every file starts with `-- expect: accept` or `-- expect: reject [Kind] <definition>`.
398 accept files are named `…Twin` (the accepted neighbour of a reject file), and 239 reject files
name their twin on a `-- twin:` line instead, since one accept file can be the twin of several.

Not used as seeds yet: the surface-language fixtures (`fixtures/surface/`, `fixtures/native/`),
which go through the elaborator, and `fixtures/matches/` and `fixtures/calls/`, which have their
own tables.
