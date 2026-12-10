"""
automata.py
===========

Finite automata as defined in Section 3 of the paper:

    A = (Σ, Q, I, F, Δ)
        Σ  input alphabet
        Q  finite set of states
        I  initial (start) states        (a DFA has exactly one)
        F  accepting (final) states
        Δ  transitions, Δ ⊆ Q × Σ × Q    (an NFA may also use ε-moves)

This file contains:
    * DFA   - deterministic finite automaton + step-by-step simulation
    * NFA   - nondeterministic finite automaton with ε-moves + simulation
    * nfa_to_dfa      - subset construction (NFA -> DFA)
    * to_dot          - export any automaton to GraphViz DOT text
                        (the paper draws its diagrams with GraphViz)

The simulation functions return a list of text lines, like the "Monitor"
window of ComVis (Figures 5 and 6 of the paper).
"""

EPSILON = "ε"


# ---------------------------------------------------------------------------
# DFA
# ---------------------------------------------------------------------------
class DFA:
    """Deterministic finite automaton.

    transitions is a dict {(state, symbol): next_state}.
    Missing entries mean "no transition" (the string is then rejected),
    exactly like the transition table in Figure 4 of the paper, where some
    cells are empty.
    """

    def __init__(self, states, alphabet, transitions, start, accepting):
        self.states = list(states)
        self.alphabet = list(alphabet)
        self.transitions = dict(transitions)
        self.start = start
        self.accepting = set(accepting)
        self._check()

    def _check(self):
        """Make sure the 5-tuple is consistent."""
        if self.start not in self.states:
            raise ValueError(f"start state {self.start!r} is not in Q")
        for q in self.accepting:
            if q not in self.states:
                raise ValueError(f"accepting state {q!r} is not in Q")
        for (q, a), r in self.transitions.items():
            if q not in self.states or r not in self.states:
                raise ValueError(f"transition ({q}, {a}) -> {r} uses an unknown state")
            if a not in self.alphabet:
                raise ValueError(f"symbol {a!r} is not in the alphabet")

    def simulate(self, word):
        """Run the DFA on `word`.

        Returns (accepted, trace) where trace is a list of text lines that
        describe every step, similar to the ComVis Monitor.
        """
        trace = [f"Input string: {word if word else 'ε (empty string)'}"]
        state = self.start
        for i, symbol in enumerate(word):
            trace.append(f"Step {i + 1}: state {state}, reading '{symbol}'")
            if (state, symbol) not in self.transitions:
                trace.append(f"  No transition from {state} on '{symbol}'.")
                trace.append(f"The input string {word} is REJECTED.")
                return False, trace
            state = self.transitions[(state, symbol)]
            trace.append(f"  The sign '{symbol}' is accepted -> go to {state}")
        if state in self.accepting:
            trace.append(f"{state} is a final state! The input string {word} is ACCEPTED.")
            return True, trace
        trace.append(f"{state} is not a final state. The input string {word} is REJECTED.")
        return False, trace

    def accepts(self, word):
        """Short version of simulate(): only True / False."""
        return self.simulate(word)[0]

    def table(self):
        """Return the transition table as text (like Figure 4 of the paper)."""
        col = max([len(str(q)) for q in self.states] + [6]) + 4
        lines = ["state".ljust(col) + "".join(a.ljust(col) for a in self.alphabet)]
        for q in self.states:
            mark = ("->" if q == self.start else "  ") + ("*" if q in self.accepting else " ")
            row = (mark + str(q)).ljust(col)
            for a in self.alphabet:
                row += str(self.transitions.get((q, a), "-")).ljust(col)
            lines.append(row)
        lines.append("(-> start state, * accepting state, - no transition)")
        return "\n".join(lines)

    def formal_definition(self):
        """The 5-tuple written like a textbook."""
        return (f"A = (Σ={{{', '.join(self.alphabet)}}}, "
                f"Q={{{', '.join(map(str, self.states))}}}, "
                f"I={{{self.start}}}, "
                f"F={{{', '.join(map(str, sorted(self.accepting, key=str)))}}}, Δ)")


# ---------------------------------------------------------------------------
# NFA
# ---------------------------------------------------------------------------
class NFA:
    """Nondeterministic finite automaton with ε-moves.

    transitions is a dict {(state, symbol): set_of_next_states}.
    The symbol EPSILON ("ε") means "move without reading input".
    As in the paper: Δ: Q × Σ → P(Q).
    """

    def __init__(self, states, alphabet, transitions, start, accepting):
        self.states = list(states)
        self.alphabet = [a for a in alphabet if a != EPSILON]
        self.transitions = {k: set(v) for k, v in transitions.items()}
        self.start = start
        self.accepting = set(accepting)

    def epsilon_closure(self, states):
        """All states reachable from `states` using only ε-moves."""
        closure = set(states)
        stack = list(states)
        while stack:
            q = stack.pop()
            for r in self.transitions.get((q, EPSILON), set()):
                if r not in closure:
                    closure.add(r)
                    stack.append(r)
        return closure

    def move(self, states, symbol):
        """States reachable from `states` by reading exactly one `symbol`."""
        result = set()
        for q in states:
            result |= self.transitions.get((q, symbol), set())
        return result

    def simulate(self, word):
        """Run the NFA on `word` by following ALL possible paths at once.

        The set of current states is tracked step by step. The string is
        accepted if, at the end, at least one current state is accepting.
        """
        trace = [f"Input string: {word if word else 'ε (empty string)'}"]
        current = self.epsilon_closure({self.start})
        trace.append(f"Start: ε-closure({{{self.start}}}) = {fmt(current)}")
        for i, symbol in enumerate(word):
            nxt = self.epsilon_closure(self.move(current, symbol))
            trace.append(f"Step {i + 1}: read '{symbol}': {fmt(current)} -> {fmt(nxt)}")
            current = nxt
            if not current:
                trace.append("  No possible states left.")
                break
        if current & self.accepting:
            trace.append(f"Final states reached: {fmt(current & self.accepting)}. ACCEPTED.")
            return True, trace
        trace.append("No final state reached. REJECTED.")
        return False, trace

    def accepts(self, word):
        return self.simulate(word)[0]

    def table(self):
        """Transition table as text. Each cell is a set of states."""
        symbols = self.alphabet + [EPSILON]
        col = 12
        lines = ["state".ljust(col) + "".join(a.ljust(col) for a in symbols)]
        for q in self.states:
            mark = ("->" if q == self.start else "  ") + ("*" if q in self.accepting else " ")
            row = (mark + str(q)).ljust(col)
            for a in symbols:
                targets = self.transitions.get((q, a), set())
                row += (fmt(targets) if targets else "-").ljust(col)
            lines.append(row)
        lines.append("(-> start state, * accepting state, - no transition)")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# NFA -> DFA (subset construction)
# ---------------------------------------------------------------------------
def nfa_to_dfa(nfa):
    """Convert an NFA (with ε-moves) to an equivalent DFA.

    Each DFA state is a set of NFA states. New DFA states are named
    A, B, C, ... in the order they are discovered.
    Returns (dfa, names) where names maps each DFA state to its NFA set.
    """
    start_set = frozenset(nfa.epsilon_closure({nfa.start}))
    name_of = {start_set: state_name(0)}
    queue = [start_set]
    transitions = {}
    while queue:
        current = queue.pop(0)
        for a in nfa.alphabet:
            target = frozenset(nfa.epsilon_closure(nfa.move(current, a)))
            if not target:
                continue                      # no transition (dead state left out)
            if target not in name_of:
                name_of[target] = state_name(len(name_of))
                queue.append(target)
            transitions[(name_of[current], a)] = name_of[target]
    states = list(name_of.values())
    accepting = {name_of[s] for s in name_of if s & nfa.accepting}
    dfa = DFA(states, nfa.alphabet, transitions, name_of[start_set], accepting)
    names = {v: set(k) for k, v in name_of.items()}
    return dfa, names


# ---------------------------------------------------------------------------
# GraphViz export (the paper uses GraphViz to draw automata)
# ---------------------------------------------------------------------------
def to_dot(automaton, title="automaton"):
    """Return the automaton as GraphViz DOT text.

    Paste the text into https://dreampuf.github.io/GraphvizOnline
    (or run `dot -Tpng file.dot -o file.png`) to see the diagram.
    """
    lines = [f'digraph "{title}" {{', "  rankdir=LR;", '  node [shape=circle];', '  __start [shape=point];']
    for q in automaton.states:
        shape = "doublecircle" if q in automaton.accepting else "circle"
        lines.append(f'  "{q}" [shape={shape}];')
    lines.append(f'  __start -> "{automaton.start}";')
    # group parallel edges so the picture stays clean
    edges = {}
    if isinstance(automaton, DFA):
        for (q, a), r in automaton.transitions.items():
            edges.setdefault((q, r), []).append(a)
    else:
        for (q, a), targets in automaton.transitions.items():
            for r in targets:
                edges.setdefault((q, r), []).append(a)
    for (q, r), labels in edges.items():
        lines.append(f'  "{q}" -> "{r}" [label="{",".join(sorted(labels))}"];')
    lines.append("}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def state_name(i):
    """0 -> A, 1 -> B, ..., 25 -> Z, 26 -> A1, ..."""
    letter = chr(ord("A") + i % 26)
    return letter if i < 26 else f"{letter}{i // 26}"


def fmt(states):
    """Format a set of states as {1, 2, 3} in a stable order."""
    return "{" + ", ".join(str(s) for s in sorted(states, key=lambda x: (len(str(x)), str(x)))) + "}"
