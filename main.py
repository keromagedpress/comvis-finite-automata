"""
main.py
=======

Command-line demo of the ComVis Finite Automata features, implemented in
Python for the CS311 project.

Usage:
    python main.py                          run the paper's examples (demo)
    python main.py regex "ab(a|b)*b" abb ab regex -> NFA + DFA, then test strings
    python main.py regex "ab(a|b)*b" abb --dot   also save GraphViz .dot files
    python main.py automaton examples/figure3_dfa.json abbbc
                                            load a DFA/NFA from JSON and run it
    python main.py interactive              type expressions and strings yourself
"""

import json
import os
import sys

from automata import DFA, NFA, nfa_to_dfa, to_dot
from regex_parser import RegexError, add_concat, tokenize, to_postfix
from thompson import thompson, format_steps
from syntax_tree_dfa import regex_to_dfa, format_followpos, format_tree

LINE = "=" * 70


def clean_word(w):
    """Let the user type ε (or 'eps') for the empty string."""
    return "" if w in ("ε", "eps") else w


def header(title):
    print(f"\n{LINE}\n{title}\n{LINE}")


# ---------------------------------------------------------------------------
# Feature 1: define an automaton and simulate it (Section 3.1 of the paper)
# ---------------------------------------------------------------------------
def load_automaton(path):
    """Read a DFA or NFA from a JSON file (the 'transition table' form).

    JSON format:
    {
      "type": "DFA" or "NFA",
      "states": ["Q1", "Q2"],
      "alphabet": ["a", "b"],
      "start": "Q1",
      "accepting": ["Q2"],
      "transitions": [["Q1", "a", "Q2"], ...]     (use "ε" for ε-moves in an NFA)
    }
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if data["type"].upper() == "DFA":
        table = {}
        for q, a, r in data["transitions"]:
            if (q, a) in table:
                raise ValueError(f"a DFA cannot have two transitions from {q} on {a}")
            table[(q, a)] = r
        return DFA(data["states"], data["alphabet"], table, data["start"], data["accepting"])
    table = {}
    for q, a, r in data["transitions"]:
        table.setdefault((q, a), set()).add(r)
    return NFA(data["states"], data["alphabet"], table, data["start"], data["accepting"])


def run_automaton(path, words):
    automaton = load_automaton(path)
    kind = "DFA" if isinstance(automaton, DFA) else "NFA"
    header(f"{kind} loaded from {os.path.relpath(path)}")
    print(automaton.table())
    for w in map(clean_word, words):
        print()
        print("\n".join(automaton.simulate(w)[1]))


# ---------------------------------------------------------------------------
# Features 2-4: regular expression -> NFA / DFA (Sections 3.2 - 3.4)
# ---------------------------------------------------------------------------
def run_regex(regex, words, save_dot=False):
    header(f"Regular expression: {regex}")
    tokens = add_concat(tokenize(regex))
    print("With explicit concatenation:", " ".join(tokens))
    print("Postfix (reverse Polish):   ", " ".join(to_postfix(tokens)))

    # --- Thompson's construction (step by step) ---
    nfa, steps = thompson(regex)
    header("Thompson's construction, step by step (regex -> NFA)")
    print(format_steps(steps))
    print("\nFinal NFA transition table:")
    print(nfa.table())

    # --- syntax tree method (regex -> DFA directly) ---
    dfa, info = regex_to_dfa(regex)
    header("Syntax tree of (regex)#  with nullable / firstpos / lastpos")
    print(format_tree(info["root"]))
    print("\nfollowpos table:")
    print(format_followpos(info))
    print("\nDstates algorithm:")
    for t in info["trace"]:
        print("  " + t)
    print("\nDFA states = sets of positions:")
    for name, positions in info["positions_of"].items():
        mark = "  (accepting, contains #)" if name in dfa.accepting else ""
        print(f"  {name} = {positions}{mark}")
    print("\nDFA transition table:")
    print(dfa.table())

    # --- extra check: NFA -> DFA with the subset construction ---
    subset_dfa, _ = nfa_to_dfa(nfa)
    print(f"\n(Check: the subset construction on the Thompson NFA gives a DFA with "
          f"{len(subset_dfa.states)} states; the direct method gives {len(dfa.states)}.)")

    # --- simulations ---
    for w in map(clean_word, words):
        header(f"Simulation of '{w or 'ε'}'")
        ok_dfa, trace_dfa = dfa.simulate(w)
        ok_nfa, trace_nfa = nfa.simulate(w)
        print("DFA (direct method):")
        print("\n".join("  " + t for t in trace_dfa))
        print("NFA (Thompson):")
        print("\n".join("  " + t for t in trace_nfa))
        print(f"Both agree: {'YES' if ok_dfa == ok_nfa else 'NO'}")

    if save_dot:
        os.makedirs("output", exist_ok=True)
        safe = "".join(c if c.isalnum() else "_" for c in regex)
        for name, auto in (("nfa", nfa), ("dfa", dfa)):
            path = os.path.join("output", f"{safe}_{name}.dot")
            with open(path, "w", encoding="utf-8") as f:
                f.write(to_dot(auto, f"{name.upper()} for {regex}"))
            print(f"Saved {path}")


# ---------------------------------------------------------------------------
# demo and interactive mode
# ---------------------------------------------------------------------------
def demo():
    """Run the two examples used in the paper."""
    print("ComVis Finite Automata - Python implementation (CS311 project)")
    here = os.path.dirname(os.path.abspath(__file__))
    run_automaton(os.path.join(here, "examples", "figure3_dfa.json"), ["abbbc", "abc", "abca"])
    run_regex("ab(a|b)*b", ["abb", "abbab", "ab", "ba"])


def interactive():
    print("Interactive mode. Press Enter on an empty line to quit.")
    print("Allowed: letters, digits, ε, |, *, ( )")
    while True:
        regex = input("\nRegular expression: ").strip()
        if not regex:
            break
        words = input("Strings to test (separated by spaces): ").split()
        try:
            run_regex(regex, words)
        except RegexError as e:
            print(f"Invalid regular expression: {e}")


def main(argv):
    if len(argv) == 0:
        demo()
    elif argv[0] == "regex" and len(argv) >= 2:
        save_dot = "--dot" in argv
        words = [w for w in argv[2:] if w != "--dot"]
        run_regex(argv[1], words, save_dot)
    elif argv[0] == "automaton" and len(argv) >= 2:
        run_automaton(argv[1], argv[2:])
    elif argv[0] == "interactive":
        interactive()
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    # make sure symbols like ε print correctly on Windows terminals
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main(sys.argv[1:]))
    except RegexError as e:
        print(f"Invalid regular expression: {e}")
        sys.exit(1)
