"""
thompson.py
===========

Thompson's construction: regular expression -> NFA (Section 3.3 of the paper).

The algorithm reads the postfix form of the expression from left to right
and keeps a stack of NFA "fragments". Every fragment has exactly ONE start
state and ONE end state, so fragments can be joined easily (Figure 9):

    symbol a :   i --a--> f
    ε        :   i --ε--> f
    s . t    :   end(s) --ε--> start(t)
    s | t    :   i --ε--> start(s),  i --ε--> start(t),
                 end(s) --ε--> f,    end(t) --ε--> f
    s *      :   i --ε--> start(s),  i --ε--> f        (skip s)
                 end(s) --ε--> start(s)                 (repeat s)
                 end(s) --ε--> f                        (leave)

Like the "StepByStep" option of ComVis, every time an operator is applied
the new fragment is recorded, so the construction can be followed step by
step (Figure 10 of the paper).
"""

from automata import NFA, EPSILON
from regex_parser import parse, is_symbol


class Fragment:
    """A piece of NFA with one start state and one end state."""

    def __init__(self, start, end, transitions):
        self.start = start
        self.end = end
        self.transitions = transitions      # list of (from, symbol, to)


class StateCounter:
    """Gives every new state the next free number: 0, 1, 2, ..."""

    def __init__(self):
        self.next = 0

    def new(self):
        n = self.next
        self.next += 1
        return n


# ---------------------------------------------------------------------------
# the five rules of Figure 9
# ---------------------------------------------------------------------------
def basic_fragment(symbol, counter):
    """Rule for one symbol (or ε): i --symbol--> f"""
    i, f = counter.new(), counter.new()
    return Fragment(i, f, [(i, symbol, f)])


def concat_fragment(s, t):
    """Rule for s.t : join the end of s to the start of t."""
    return Fragment(s.start, t.end, s.transitions + t.transitions + [(s.end, EPSILON, t.start)])


def union_fragment(s, t, counter):
    """Rule for s|t : a new start that can go into s OR into t."""
    i, f = counter.new(), counter.new()
    new = [(i, EPSILON, s.start), (i, EPSILON, t.start), (s.end, EPSILON, f), (t.end, EPSILON, f)]
    return Fragment(i, f, s.transitions + t.transitions + new)


def star_fragment(s, counter):
    """Rule for s* : skip s, or go through s and repeat it."""
    i, f = counter.new(), counter.new()
    new = [(i, EPSILON, s.start), (i, EPSILON, f), (s.end, EPSILON, s.start), (s.end, EPSILON, f)]
    return Fragment(i, f, s.transitions + new)


# ---------------------------------------------------------------------------
# the algorithm
# ---------------------------------------------------------------------------
def thompson(regex):
    """Build the NFA for `regex`.

    Returns (nfa, steps). `steps` is a list of dictionaries, one for every
    operator applied, describing the fragment built at that moment.
    """
    postfix = parse(regex)
    counter = StateCounter()
    stack = []          # items are (fragment, text, kind)
    steps = []

    for token in postfix:
        if is_symbol(token):
            stack.append((basic_fragment(token, counter), token, "symbol"))
            continue

        if token == "*":
            s, s_text, s_kind = stack.pop()
            frag = star_fragment(s, counter)
            text = f"({s_text})*" if len(s_text) > 1 else f"{s_text}*"
            rule, kind = "star", "star"
        else:
            t, t_text, t_kind = stack.pop()
            s, s_text, s_kind = stack.pop()
            if token == ".":
                frag = concat_fragment(s, t)
                left = f"({s_text})" if s_kind == "or" else s_text
                right = f"({t_text})" if t_kind == "or" else t_text
                text, rule, kind = left + right, "concatenation", "cat"
            else:
                frag = union_fragment(s, t, counter)
                text, rule, kind = f"{s_text}|{t_text}", "union", "or"

        stack.append((frag, text, kind))
        steps.append({
            "step": len(steps) + 1,
            "rule": rule,
            "expression": text,
            "start": frag.start,
            "end": frag.end,
            "transitions": sorted(frag.transitions),
        })

    final, text, _ = stack.pop()
    nfa = fragment_to_nfa(final, postfix)
    return nfa, steps


def fragment_to_nfa(frag, postfix):
    """Turn the final fragment into an NFA object."""
    transitions = {}
    states = set()
    for q, a, r in frag.transitions:
        transitions.setdefault((q, a), set()).add(r)
        states |= {q, r}
    alphabet = sorted({t for t in postfix if is_symbol(t) and t != EPSILON})
    return NFA(sorted(states), alphabet, transitions, frag.start, {frag.end})


def format_steps(steps):
    """Readable text version of the step-by-step construction."""
    lines = []
    for st in steps:
        lines.append(f"Step {st['step']}: {st['rule']} -> NFA for {st['expression']}"
                     f"   (start {st['start']}, end {st['end']})")
        for q, a, r in st["transitions"]:
            lines.append(f"    {q} --{a}--> {r}")
    return "\n".join(lines)
