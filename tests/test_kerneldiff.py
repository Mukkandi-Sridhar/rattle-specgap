"""Unit tests for KernelDiff's mutation operators. No AnTT build needed."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import kerneldiff as kd  # noqa: E402

TEXT = """-- expect: accept
-- a comment with 0 and Type 0 that must not change

data B : Type 0 where
  tt : B

row : (i : 𝕀) → Sub B [i = 0 ∧ i = 1 ↦ tt]
row = λ i j. coe 0 1 (λ _. B) tt
"""


class Operators(unittest.TestCase):
    def setUp(self):
        self.header, self.body = kd.split_header(TEXT)

    def test_header_is_kept(self):
        self.assertTrue(self.header.startswith("-- expect: accept"))
        for seed in range(50):
            text, ops = kd.mutate(TEXT, random.Random(seed))
            if text:
                self.assertTrue(text.startswith(self.header))

    def test_comments_are_not_mutated(self):
        body = "x : Type 0 -- Type 7 here\n"
        for seed in range(20):
            out = kd.op_level(body, random.Random(seed))
            if out:
                self.assertTrue(out.endswith("-- Type 7 here\n"))

    def test_kan_swap(self):
        out = kd.op_kan_swap(self.body, random.Random(0))
        self.assertIn("coe 1 0", out)

    def test_connective(self):
        out = kd.op_connective(self.body, random.Random(0))
        self.assertIn("∨", out)

    def test_lambda_swap(self):
        self.assertIn("λ j i.", kd.op_lambda_swap(self.body, random.Random(0)))

    def test_seal_adds_keyword_to_a_definition(self):
        out = kd.op_seal(self.body, random.Random(0))
        self.assertIn("sealed row :", out)

    def test_split_needs_a_difference(self):
        same = {"new": {"verdict": "reject"}, "proved": {"verdict": "reject"}}
        diff = {"new": {"verdict": "accept"}, "proved": {"verdict": "reject"}}
        crash = {"new": {"verdict": "other:101"}, "proved": {"verdict": "other:101"}}
        self.assertFalse(kd.is_split(same))
        self.assertTrue(kd.is_split(diff))
        self.assertTrue(kd.is_split(crash))


if __name__ == "__main__":
    unittest.main()
