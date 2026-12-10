"""
syntax_tree_dfa.py
==================

Direct conversion: regular expression -> DFA, using the syntax tree
(Section 3.4 of the paper).

Steps:
    1. Build the syntax tree and add an end marker '#':  (r)#
    2. Give every symbol leaf a position number 1, 2, 3, ...
    3. Compute nullable, firstpos and lastpos for every node.
    4. Compute followpos(i) for every position i  (the paper's algorithm).
    5. Build the DFA states with the "Dstates" algorithm from the paper:
       every DFA state is a SET of positions.
    A DFA state is accepting if it contains the position of '#'.
"""

from automata import DFA, state_name
from regex_parser import parse, build_syntax_tree, Node

END_MARKER = "#"


# ---------------------------------------------------------------------------
# steps 1-2: tree + positions
# ---------------------------------------------------------------------------
def augmented_tree(regex):
    """Syntax tree of (regex)# ."""
    tree = build_syntax_tree(parse(regex))
    return Node("cat", ".", left=tree, right=Node("symbol", END_MARKER))


def number_positions(root):
    """Number the symbol leaves from left to right.

    Returns symbol_at: {position: symbol}. ε leaves get no position.
    """
    symbol_at = {}

    def visit(node):
        if node is None:
            return
        visit(node.left)
        if node.kind == "symbol":
            node.position = len(symbol_at) + 1
            symbol_at[node.position] = node.value
        visit(node.right)

    visit(root)
    return symbol_at


# ---------------------------------------------------------------------------
# step 3: nullable, firstpos, lastpos  (computed bottom-up)
# ---------------------------------------------------------------------------
def compute_functions(node):
    """Fill in nullable / firstpos / lastpos for the whole tree."""
    if node is None:
        return
    compute_functions(node.left)
    compute_functions(node.right)

    if node.kind == "epsilon":
        node.nullable, node.firstpos, node.lastpos = True, set(), set()
    elif node.kind == "symbol":
        node.nullable = False
        node.firstpos = {node.position}
        node.lastpos = {node.position}
    elif node.kind == "or":
        c1, c2 = node.left, node.right
        node.nullable = c1.nullable or c2.nullable
        node.firstpos = c1.firstpos | c2.firstpos
        node.lastpos = c1.lastpos | c2.lastpos
    elif node.kind == "cat":
        c1, c2 = node.left, node.right
        node.nullable = c1.nullable and c2.nullable
        node.firstpos = c1.firstpos | c2.firstpos if c1.nullable else set(c1.firstpos)
        node.lastpos = c1.lastpos | c2.lastpos if c2.nullable else set(c2.lastpos)
    elif node.kind == "star":
        node.nullable = True
        node.firstpos = set(node.left.firstpos)
        node.lastpos = set(node.left.lastpos)


# ---------------------------------------------------------------------------
# step 4: followpos  (the algorithm printed in the paper)
# ---------------------------------------------------------------------------
def compute_followpos(root, positions):
    """
    for each node in the tree:
        if node is a cat-node with children c1, c2:
            for each i in lastpos(c1): followpos(i) += firstpos(c2)
        if node is a star-node:
            for each i in lastpos(node): followpos(i) += firstpos(node)
    """
    followpos = {p: set() for p in positions}

    def visit(node):
        if node is None:
            return
        if node.kind == "cat":
            for i in node.left.lastpos:
                followpos[i] |= node.right.firstpos
        elif node.kind == "star":
            for i in node.lastpos:
                followpos[i] |= node.firstpos
        visit(node.left)
        visit(node.right)

    visit(root)
    return followpos


# ---------------------------------------------------------------------------
# step 5: Dstates  (the algorithm printed in the paper)
# ---------------------------------------------------------------------------
def regex_to_dfa(regex):
    """Build a DFA directly from `regex`.

    Returns (dfa, info) where info holds everything needed to explain the
    result: the positions, followpos table and which positions each DFA
    state contains.
    """
    root = augmented_tree(regex)
    symbol_at = number_positions(root)
    compute_functions(root)
    followpos = compute_followpos(root, symbol_at)
    end_pos = max(symbol_at)                              # '#' is always last
    alphabet = sorted({s for s in symbol_at.values() if s != END_MARKER})

    # s0 := firstpos(root);  Dstates := {s0}
    s0 = frozenset(root.firstpos)
    name_of = {s0: state_name(0)}
    unmarked = [s0]
    dtran = {}
    trace = [f"s0 = firstpos(root) = {sorted(s0)} -> state A"]

    # while there is an unmarked state T in Dstates
    while unmarked:
        T = unmarked.pop(0)                               # mark T
        for a in alphabet:                                # for each input symbol a
            U = set()
            for p in T:                                   # union of followpos(p)
                if symbol_at[p] == a:                     # where symbol at p is a
                    U |= followpos[p]
            if not U:
                continue                                  # no transition on a
            U = frozenset(U)
            if U not in name_of:                          # new state found
                name_of[U] = state_name(len(name_of))
                unmarked.append(U)
                trace.append(f"new state {name_of[U]} = {sorted(U)}")
            dtran[(name_of[T], a)] = name_of[U]           # Dtran[T, a] := U
            trace.append(f"Dtran[{name_of[T]}, {a}] = {name_of[U]}")

    states = list(name_of.values())
    accepting = {name_of[S] for S in name_of if end_pos in S}
    dfa = DFA(states, alphabet, dtran, name_of[s0], accepting)

    info = {
        "root": root,
        "symbol_at": symbol_at,
        "followpos": followpos,
        "positions_of": {name_of[S]: sorted(S) for S in name_of},
        "trace": trace,
    }
    return dfa, info


def format_followpos(info):
    """Text table: position | symbol | followpos  (like slide 9)."""
    lines = ["position  symbol  followpos"]
    for p, sym in info["symbol_at"].items():
        fp = info["followpos"][p]
        fp_text = "{" + ", ".join(map(str, sorted(fp))) + "}" if fp else "-"
        lines.append(f"{str(p).ljust(10)}{sym.ljust(8)}{fp_text}")
    return "\n".join(lines)


def format_tree(node, indent=""):
    """Draw the syntax tree as indented text with firstpos / lastpos."""
    label = {"cat": "• (concat)", "or": "| (or)", "star": "* (star)"}.get(node.kind, node.value)
    if node.position:
        label += f"  [pos {node.position}]"
    extra = f"   nullable={node.nullable}  firstpos={sorted(node.firstpos)}  lastpos={sorted(node.lastpos)}"
    lines = [indent + label + extra]
    for child in (node.left, node.right):
        if child is not None:
            lines.append(format_tree(child, indent + "    "))
    return "\n".join(lines)
