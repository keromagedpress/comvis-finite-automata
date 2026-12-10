"""
Test cases for the ComVis Finite Automata implementation.

Run from the project folder with:
    python -m unittest discover -s tests -v

The most important tests (TestAgainstPythonRe) check every algorithm
against Python's own `re` module on ALL strings up to a certain length,
so we know the automata accept exactly the right language.
"""

import itertools
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from automata import DFA, nfa_to_dfa                       # noqa: E402
from regex_parser import RegexError, add_concat, tokenize, to_postfix   # noqa: E402
from thompson import thompson                               # noqa: E402
from syntax_tree_dfa import regex_to_dfa                    # noqa: E402
from main import load_automaton                             # noqa: E402

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")


def all_strings(alphabet, max_len):
    """Every string over `alphabet` with length 0 .. max_len."""
    for n in range(max_len + 1):
        for chars in itertools.product(alphabet, repeat=n):
            yield "".join(chars)


class TestParser(unittest.TestCase):
    def test_explicit_concatenation(self):
        self.assertEqual(" ".join(add_concat(tokenize("ab(a|b)*b"))),
                         "a . b . ( a | b ) * . b")

    def test_postfix(self):
        self.assertEqual("".join(to_postfix(add_concat(tokenize("ab(a|b)*b")))),
                         "ab.ab|*.b.")

    def test_invalid_expressions(self):
        for bad in ["", "(ab", "ab)", "*a", "a||b", "a|", "()", "a+b"]:
            with self.assertRaises(RegexError, msg=bad):
                tokenize(bad)


class TestPaperExamples(unittest.TestCase):
    """The examples shown in the paper's figures."""

    def test_figure3_automaton(self):
        dfa = load_automaton(os.path.join(EXAMPLES, "figure3_dfa.json"))
        self.assertTrue(dfa.accepts("abbbc"))          # Figure 5
        self.assertTrue(dfa.accepts("abc"))
        self.assertFalse(dfa.accepts("ab"))            # does not end in Q4
        self.assertFalse(dfa.accepts("abca"))          # no transition from Q4

    def test_thompson_steps_match_figure10(self):
        _, steps = thompson("ab(a|b)*b")
        self.assertEqual([s["expression"] for s in steps],
                         ["ab", "a|b", "(a|b)*", "ab(a|b)*", "ab(a|b)*b"])
        self.assertEqual([s["rule"] for s in steps],
                         ["concatenation", "union", "star", "concatenation", "concatenation"])

    def test_followpos_table(self):
        _, info = regex_to_dfa("ab(a|b)*b")
        self.assertEqual(info["symbol_at"], {1: "a", 2: "b", 3: "a", 4: "b", 5: "b", 6: "#"})
        self.assertEqual(info["followpos"],
                         {1: {2}, 2: {3, 4, 5}, 3: {3, 4, 5}, 4: {3, 4, 5}, 5: {6}, 6: set()})

    def test_direct_dfa_matches_figure7(self):
        dfa, info = regex_to_dfa("ab(a|b)*b")
        self.assertEqual(len(dfa.states), 4)
        self.assertEqual(dfa.transitions, {
            ("A", "a"): "B", ("B", "b"): "C",
            ("C", "a"): "C", ("C", "b"): "D",
            ("D", "a"): "C", ("D", "b"): "D",
        })
        self.assertEqual(dfa.accepting, {"D"})
        self.assertEqual(info["positions_of"]["D"], [3, 4, 5, 6])


class TestAgainstPythonRe(unittest.TestCase):
    """Compare every algorithm with Python's re.fullmatch."""

    CASES = [
        ("ab(a|b)*b", "ab", 7),
        ("(a|b)*abb", "ab", 7),
        ("a*b*", "ab", 6),
        ("(ab|ba)*", "ab", 8),
        ("(0|1)*1", "01", 7),
        ("a(b|c)*d", "abcd", 5),
        ("((a|b)(a|b))*", "ab", 7),
        ("(a*)*", "ab", 5),
        ("(a*|b)*", "ab", 6),
        ("abc", "abc", 4),
    ]

    def test_all_algorithms(self):
        for regex, alphabet, max_len in self.CASES:
            nfa, _ = thompson(regex)
            direct_dfa, _ = regex_to_dfa(regex)
            subset_dfa, _ = nfa_to_dfa(nfa)
            for w in all_strings(alphabet, max_len):
                expected = re.fullmatch(regex, w) is not None
                with self.subTest(regex=regex, word=w):
                    self.assertEqual(nfa.accepts(w), expected)
                    self.assertEqual(direct_dfa.accepts(w), expected)
                    self.assertEqual(subset_dfa.accepts(w), expected)

    def test_double_star(self):
        # a** is valid in our syntax (Python's re does not allow it); it means a*
        dfa, _ = regex_to_dfa("a**")
        nfa, _ = thompson("a**")
        for w in all_strings("ab", 5):
            expected = set(w) <= {"a"}
            self.assertEqual(dfa.accepts(w), expected)
            self.assertEqual(nfa.accepts(w), expected)

    def test_epsilon(self):
        dfa, _ = regex_to_dfa("aε|b")
        nfa, _ = thompson("aε|b")
        for w, expected in [("a", True), ("b", True), ("", False), ("ab", False)]:
            self.assertEqual(dfa.accepts(w), expected)
            self.assertEqual(nfa.accepts(w), expected)


class TestSimulationTrace(unittest.TestCase):
    def test_trace_mentions_every_step(self):
        dfa, _ = regex_to_dfa("ab(a|b)*b")
        accepted, trace = dfa.simulate("abb")
        self.assertTrue(accepted)
        self.assertEqual(sum(1 for line in trace if line.startswith("Step")), 3)
        self.assertIn("ACCEPTED", trace[-1])

    def test_dfa_rejects_unknown_state(self):
        with self.assertRaises(ValueError):
            DFA(["q0"], ["a"], {("q0", "a"): "q9"}, "q0", ["q0"])

    def test_nfa_from_json(self):
        nfa = load_automaton(os.path.join(EXAMPLES, "ends_with_ab_nfa.json"))
        self.assertTrue(nfa.accepts("aab"))
        self.assertTrue(nfa.accepts("bab"))
        self.assertFalse(nfa.accepts("aba"))


if __name__ == "__main__":
    unittest.main()
