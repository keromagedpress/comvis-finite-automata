# ComVis Finite Automata – Python Implementation

CS311 Introduction to Theoretical Computer Science – Individual Final Project (Phase 2)
**Student:** Kirolos

A Python implementation of the main methods of the paper below: defining and
simulating finite automata step by step, and converting regular expressions to
NFAs (Thompson's construction) and directly to DFAs (syntax tree / followpos).

---

## Paper

> N. Jovanović, D. Miljković, S. Stamenković, Z. Jovanović, and P. Chakraborty,
> **"Teaching concepts related to finite automata using ComVis,"**
> *Computer Applications in Engineering Education*, vol. 29, no. 5, pp. 994–1006, 2021.
> **DOI:** [10.1002/cae.22353](https://doi.org/10.1002/cae.22353)

The paper presents ComVis, an educational Java tool that lets students build
finite automata, simulate them step by step, and convert regular expressions to
NFAs and DFAs. This project re-implements those algorithms in Python.

---

## What is implemented

| Feature from the paper | Paper section | File / function |
|---|---|---|
| Finite automaton as a 5-tuple (Σ, Q, I, F, Δ), defined with a transition table | 3, 3.1 | `automata.py` → `DFA`, `NFA` · `main.py` → `load_automaton()` |
| Step-by-step simulation with a text log ("Monitor") | 3.1, Fig. 5–6 | `DFA.simulate()`, `NFA.simulate()` |
| Regular expression definition (∅/ε, symbol, `r\|s`, `rs`, `r*`) | 3.2 | `regex_parser.py` |
| **Thompson's construction**, regex → NFA, step by step | 3.3, Fig. 9–10 | `thompson.py` → `thompson()` |
| **Syntax tree method**, regex → DFA directly (nullable, firstpos, lastpos, followpos, Dstates) | 3.4, Fig. 11 | `syntax_tree_dfa.py` → `regex_to_dfa()` |
| Diagrams drawn with GraphViz | 3 | `automata.py` → `to_dot()` |
| *Extra:* NFA → DFA subset construction (used to double-check results) | – | `automata.py` → `nfa_to_dfa()` |

---

## Project structure

```
comvis-finite-automata/
├── automata.py          DFA and NFA classes, simulation, subset construction, DOT export
├── regex_parser.py      tokenizer, explicit concatenation, infix → postfix, syntax tree
├── thompson.py          Thompson's construction (regex → NFA), step by step
├── syntax_tree_dfa.py   followpos + Dstates algorithm (regex → DFA directly)
├── main.py              command-line demo
├── examples/            sample automata (JSON) and regular expressions
├── tests/               unit tests (unittest)
├── samples/             saved sample inputs and outputs
├── requirements.txt
└── README.md
```

---

## Requirements

- **Python 3.8 or newer**
- **No external libraries.** Only the Python standard library is used, so
  `requirements.txt` is empty (it is included because the project rules ask for it).

---

## How to run

Open a terminal in the project folder.

**1. Demo with the paper's examples**
```bash
python main.py
```
Runs the automaton from Figures 3–4 on `abbbc`, then converts the paper's
expression `ab(a|b)*b` with both algorithms and simulates some strings.

**2. Your own regular expression**
```bash
python main.py regex "ab(a|b)*b" abb abbab ab
python main.py regex "(a|b)*abb" abb ab --dot      # also saves GraphViz files in output/
```
Type `ε` (or `eps`) as a string to test the empty string.

**3. Your own automaton (transition table in JSON)**
```bash
python main.py automaton examples/figure3_dfa.json abbbc abc abca
python main.py automaton examples/ends_with_ab_nfa.json aab aba
```

**4. Interactive mode**
```bash
python main.py interactive
```

**5. Run the tests**
```bash
python -m unittest discover -s tests -v
```

**Seeing the diagrams:** open a `.dot` file from `samples/` or `output/`, copy its
text, and paste it into <https://dreampuf.github.io/GraphvizOnline>.

### Regular expression syntax

| Write | Meaning |
|---|---|
| `a`, `b`, `0`, `1` … | one symbol (any letter or digit) |
| `ε` | the empty string |
| `r\|s` | r or s (union) |
| `rs` | r followed by s (concatenation) |
| `r*` | zero or more r (Kleene star) |
| `( )` | grouping |

Precedence: `*` binds strongest, then concatenation, then `|`.

---

## Sample input and output

Input:
```bash
python main.py regex "ab(a|b)*b" abbab
```

Part of the output (full version in `samples/01_demo_paper_examples.txt`):
```
Postfix (reverse Polish):    a b . a b | * . b .

Thompson's construction, step by step (regex -> NFA)
Step 1: concatenation -> NFA for ab   (start 0, end 3)
Step 2: union -> NFA for a|b   (start 8, end 9)
Step 3: star -> NFA for (a|b)*   (start 10, end 11)
Step 4: concatenation -> NFA for ab(a|b)*   (start 0, end 11)
Step 5: concatenation -> NFA for ab(a|b)*b   (start 0, end 13)

followpos table:
position  symbol  followpos
1         a       {2}
2         b       {3, 4, 5}
3         a       {3, 4, 5}
4         b       {3, 4, 5}
5         b       {6}
6         #       -

DFA transition table:
state     a         b
-> A      B         -
   B      -         C
   C      C         D
  *D      C         D

DFA (direct method):
  Input string: abbab
  Step 1: state A, reading 'a'
    The sign 'a' is accepted -> go to B
  ...
  D is a final state! The input string abbab is ACCEPTED.
```

The five Thompson steps are the same as Figure 10 of the paper, and the
4-state DFA is the same as Figure 7.

### Saved samples (`samples/`)

| File | What it shows |
|---|---|
| `01_demo_paper_examples.txt` | `python main.py`: both examples from the paper |
| `02_regex_a_or_b_star_abb.txt` | `(a\|b)*abb` with 4 test strings |
| `03_regex_a_star_b_star.txt` | `a*b*`, including the empty string |
| `04_nfa_from_json.txt` | NFA with an ε-move loaded from JSON |
| `05_invalid_regex.txt` | error message for an invalid expression |
| `06_test_results.txt` | output of the unit tests |
| `07_paper_example_dfa.dot`, `08_paper_example_nfa.dot` | GraphViz diagrams for `ab(a\|b)*b` |

---

## Test cases

`tests/test_comvis.py` contains 13 tests:

- **Parser:** explicit concatenation, infix → postfix, and 8 invalid expressions.
- **Paper examples:** the Figure 3 automaton accepts `abbbc`; Thompson's steps
  match Figure 10; the followpos table and the 4-state DFA match Figures 7 and 11.
- **Correctness against Python's `re` module:** for 10 regular expressions, the
  Thompson NFA, the direct DFA and the subset-construction DFA are compared with
  `re.fullmatch` on **every** string up to length 4–8 (several thousand strings).
- **Special cases:** ε, `a**`, a DFA with an unknown state, and an NFA from JSON.

---

## Simplifications and differences from the paper

1. **No graphical interface.** ComVis is a Java desktop program with a drawing
   editor. This project is a command-line program: automata are defined with a
   transition table in JSON (the paper's second way of defining an automaton,
   Figure 4), and the step-by-step "Monitor" is printed as text.
2. **Diagrams.** ComVis draws diagrams with GraphViz inside the program. Here,
   `to_dot()` writes GraphViz DOT text, which can be drawn with any GraphViz viewer.
3. **Concatenation in Thompson's construction.** The end of the first fragment
   is joined to the start of the second with an **ε-move**, instead of merging the
   two states. The language is exactly the same; the NFA just has a few more states.
4. **Regular expression syntax.** Only the operators in the paper's formal
   definition are supported (`|`, concatenation, `*`, parentheses, `ε`). Shortcuts
   such as `+`, `?` or `[a-z]` are not included.
5. **Missing transitions.** As in the paper's transition table (Figure 4), an
   empty cell means "no transition", and the string is rejected. No dead state is added.
6. **Evaluation.** The paper evaluates ComVis with a student survey and a grade
   comparison. That part is an education study and cannot be reproduced in code.
   Instead, the implementation is checked with automated tests against Python's `re`.
7. **Extra feature.** NFA → DFA subset construction was added to cross-check the
   two conversion methods (the paper lists conversions between automata types as future work).

---

## References

- N. Jovanović et al., "Teaching concepts related to finite automata using ComVis,"
  *Comput. Appl. Eng. Educ.*, 29(5), 994–1006, 2021. https://doi.org/10.1002/cae.22353
- K. Thompson, "Regular expression search algorithm," *Commun. ACM*, 11(6), 419–422, 1968
  (the original Thompson's construction, cited by the paper).
- A. V. Aho, M. S. Lam, R. Sethi, J. D. Ullman, *Compilers: Principles, Techniques, and Tools*,
  2nd ed. (the followpos / direct DFA method described in Section 3.4 of the paper).
