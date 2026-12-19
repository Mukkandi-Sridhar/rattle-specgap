"""Unit tests for the fixture runner's parsing. No AnTT build needed."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import baseline  # noqa: E402
import summarize  # noqa: E402


class Header(unittest.TestCase):
    def test_accept(self):
        h = baseline.parse_header("-- expect: accept\n-- Copyright\n\nx : T\n")
        self.assertEqual(h, {"expect": "accept", "kind": None, "def": None})

    def test_reject_with_kind_and_def(self):
        h = baseline.parse_header("-- expect: reject [TypeMismatch] SET\n")
        self.assertEqual(h, {"expect": "reject", "kind": "TypeMismatch", "def": "SET"})

    def test_parse_reject_has_no_def(self):
        h = baseline.parse_header("-- expect: reject [Parse]\n")
        self.assertEqual(h["kind"], "Parse")
        self.assertIsNone(h["def"])

    def test_header_must_be_in_top_comment(self):
        h = baseline.parse_header("x : T\n-- expect: accept\n")
        self.assertIsNone(h["expect"])


class Axioms(unittest.TestCase):
    def test_plain_and_level_parameters(self):
        text = "axiom A : Type 0\naxiom pick {α} : (A : Type α) → A → A\naxiom g {a} : N\n"
        self.assertEqual(baseline.axioms(text), ["A", "pick", "g"])

    def test_only_at_line_start(self):
        self.assertEqual(baseline.axioms("-- an axiom x : T in a comment\n"), [])


class Refusal(unittest.TestCase):
    LINE = (
        'antt-core: "fixtures/reject/core/Russell.core.antt": SET: 17:1: TypeMismatch: '
        "in the check of `SET`: the kernel refuses this (TypeMismatch)"
    )

    def test_item_and_kind(self):
        self.assertEqual(baseline.parse_refusal(["kernel: new", self.LINE]), ("SET", "TypeMismatch"))

    def test_no_refusal(self):
        self.assertEqual(baseline.parse_refusal(["kernel: new", "passed"]), (None, None))


class Verdict(unittest.TestCase):
    def test_exit_codes(self):
        self.assertEqual(
            [baseline.verdict(c) for c in (0, 1, 2, 3, "timeout", 101)],
            ["accept", "reject", "usage", "limit", "timeout", "other:101"],
        )


class Disagreements(unittest.TestCase):
    def rows(self, proved_verdict):
        base = {"file": "accept/core/X.core.antt", "area": "core", "expect": "accept"}
        return [
            dict(base, kernel="new", verdict="accept"),
            dict(base, kernel="proved", verdict=proved_verdict),
        ]

    def test_agree(self):
        dis, _ = summarize.disagreements(self.rows("accept"))
        self.assertEqual(dis, [])

    def test_disagree(self):
        dis, _ = summarize.disagreements(self.rows("reject"))
        self.assertEqual([f for f, _, _ in dis], ["accept/core/X.core.antt"])

    def test_load_roundtrip(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            for r in self.rows("limit"):
                f.write(json.dumps(r) + "\n")
        dis, _ = summarize.disagreements(summarize.load(f.name))
        self.assertEqual(dis[0][2]["verdict"], "limit")


if __name__ == "__main__":
    unittest.main()
