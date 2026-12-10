"""
regex_parser.py
===============

Reads a regular expression and prepares it for the two conversion
algorithms of the paper.

Supported syntax (the definition in Section 3.2 of the paper):
    a, b, 0, 1, ...   a single symbol (any letter or digit)
    ε                 the empty string
    r | s             alternation (union)
    r s               concatenation (just write them next to each other)
    r *               Kleene star
    ( r )             grouping

Steps:
    1. tokenize()            split the text into symbols and operators
    2. add_concat()          insert an explicit "." where concatenation is
    3. to_postfix()          shunting-yard: infix -> postfix (reverse Polish)
    4. build_syntax_tree()   postfix -> tree of Node objects

Operator precedence (highest first):  *   then   .   then   |
"""

EPSILON = "ε"
OPERATORS = {"|", ".", "*"}
PRECEDENCE = {"|": 1, ".": 2, "*": 3}


class RegexError(ValueError):
    """Raised when the regular expression is not valid."""


# ---------------------------------------------------------------------------
# 1. tokenize
# ---------------------------------------------------------------------------
def tokenize(regex):
    """Turn the regex text into a list of tokens. Spaces are ignored."""
    tokens = []
    for ch in regex:
        if ch.isspace():
            continue
        if ch.isalnum() or ch == EPSILON or ch in "|*()":
            tokens.append(ch)
        else:
            raise RegexError(f"unsupported character {ch!r} (use letters, digits, ε, |, *, parentheses)")
    if not tokens:
        raise RegexError("the regular expression is empty")
    check_syntax(tokens)
    return tokens


def is_symbol(token):
    return token.isalnum() or token == EPSILON


def check_syntax(tokens):
    """Catch common mistakes early, with a clear message."""
    depth = 0
    prev = None
    for t in tokens:
        if t == "(":
            depth += 1
        elif t == ")":
            depth -= 1
            if depth < 0:
                raise RegexError("a ')' has no matching '('")
            if prev == "(":
                raise RegexError("empty parentheses '()'")
        if t == "*" and (prev is None or prev in "(|"):
            raise RegexError("'*' must follow a symbol or a ')'")
        if t == "|" and (prev is None or prev in "(|"):
            raise RegexError("'|' is missing its left side")
        if t == ")" and prev == "|":
            raise RegexError("'|' is missing its right side")
        prev = t
    if depth != 0:
        raise RegexError("a '(' is not closed")
    if prev == "|":
        raise RegexError("'|' is missing its right side")


# ---------------------------------------------------------------------------
# 2. explicit concatenation
# ---------------------------------------------------------------------------
def add_concat(tokens):
    """Insert '.' between two items that are written next to each other.

    Example:  a b ( a | b ) * b   ->   a . b . ( a | b ) * . b
    A '.' is needed between X and Y when X ends an item (symbol, ')' or '*')
    and Y starts an item (symbol or '(').
    """
    result = []
    for i, t in enumerate(tokens):
        result.append(t)
        if i + 1 < len(tokens):
            nxt = tokens[i + 1]
            ends_item = is_symbol(t) or t in ")*"
            starts_item = is_symbol(nxt) or nxt == "("
            if ends_item and starts_item:
                result.append(".")
    return result


# ---------------------------------------------------------------------------
# 3. infix -> postfix (shunting-yard algorithm)
# ---------------------------------------------------------------------------
def to_postfix(tokens):
    """Convert the infix token list (with '.') to postfix order.

    Example:  a . b . ( a | b ) * . b   ->   a b . a b | * . b .
    In postfix form there are no parentheses, so the next algorithms can
    simply read the tokens left to right using a stack.
    """
    output, stack = [], []
    for t in tokens:
        if is_symbol(t):
            output.append(t)
        elif t == "(":
            stack.append(t)
        elif t == ")":
            while stack[-1] != "(":
                output.append(stack.pop())
            stack.pop()                       # remove the "("
        else:                                 # an operator
            while stack and stack[-1] != "(" and PRECEDENCE[stack[-1]] >= PRECEDENCE[t]:
                output.append(stack.pop())
            stack.append(t)
    while stack:
        output.append(stack.pop())
    return output


def parse(regex):
    """Full pipeline: text -> postfix token list."""
    return to_postfix(add_concat(tokenize(regex)))


# ---------------------------------------------------------------------------
# 4. syntax tree
# ---------------------------------------------------------------------------
class Node:
    """A node of the syntax tree (Figure 11 of the paper).

    kind is one of: "symbol", "epsilon", "cat", "or", "star"
    For symbol leaves, `position` is the number given to that symbol.
    """

    def __init__(self, kind, value=None, left=None, right=None):
        self.kind = kind
        self.value = value          # the symbol for leaves, the operator otherwise
        self.left = left
        self.right = right
        self.position = None        # filled in by syntax_tree_dfa.number_positions()
        # the four functions from Section 3.4 of the paper
        self.nullable = False
        self.firstpos = set()
        self.lastpos = set()

    def text(self):
        """Rebuild a readable regular expression for this subtree."""
        if self.kind in ("symbol", "epsilon"):
            return self.value
        if self.kind == "star":
            inner = self.left.text()
            return f"({inner})*" if len(inner) > 1 else f"{inner}*"
        if self.kind == "cat":
            return wrap_or(self.left) + wrap_or(self.right)
        return f"{self.left.text()}|{self.right.text()}"


def wrap_or(node):
    """Put brackets around a union when it is part of a concatenation."""
    t = node.text()
    return f"({t})" if node.kind == "or" else t


def build_syntax_tree(postfix):
    """Build the syntax tree from the postfix token list with a stack."""
    stack = []
    for t in postfix:
        if t == EPSILON:
            stack.append(Node("epsilon", t))
        elif is_symbol(t):
            stack.append(Node("symbol", t))
        elif t == "*":
            stack.append(Node("star", t, left=stack.pop()))
        else:
            right, left = stack.pop(), stack.pop()
            stack.append(Node("cat" if t == "." else "or", t, left=left, right=right))
    if len(stack) != 1:
        raise RegexError("could not build a single expression")
    return stack[0]
