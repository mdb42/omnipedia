---
title: Parsing and Evaluating Boolean Queries
summary: Turning a query string into a tree and evaluating it against an index. Operator precedence, a grammar and a tested recursive-descent parser, error handling, stop words and analysis inside queries, and lessons from my course assignment.
tags: information retrieval, Boolean retrieval, parsing, implementation
topic: boolean-retrieval
---

What does `paper OR date AND book` mean? Read with AND binding more tightly than OR, as in most programming languages and in logic, it is `paper OR (date AND book)`. Read strictly left to right, it is `(paper OR date) AND book`. With the postings `paper` → {1, 2}, `date` → {2, 3}, and `book` → {3, 4}, the first reading returns documents 1, 2, and 3, and the second returns only document 3. A Boolean search system has to choose one reading, document it, and implement it consistently. The choice belongs to the **parser**, the component that turns a query string into a structure the system can evaluate.

This article builds a small parser and evaluator for Boolean queries, discusses the decisions that arise when queries pass through text analysis, and reviews the parser I wrote for the course's second assignment.

## Precedence and grammar

The conventional precedence, from tightest to loosest, is **NOT, then AND, then OR**, with parentheses overriding it. `NOT a AND b OR c` therefore means `((NOT a) AND b) OR c`. The convention can be written as a grammar with one rule per precedence level:

```text
expr    := term ( OR term )*
term    := factor ( AND factor )*
factor  := NOT factor | "(" expr ")" | WORD
```

Each rule handles one operator and delegates tighter-binding operators to the rule below it. An `expr` is a sequence of `term`s joined by OR. A `term` is a sequence of `factor`s joined by AND. A `factor` is a negation, a parenthesized expression, or a word. Because OR appears only at the top level, AND always groups first.

## A recursive-descent parser

A grammar of this shape translates directly into a **recursive-descent parser**, with one function per rule:

```python
import re

TOKEN = re.compile(r"\s*(\(|\)|AND\b|OR\b|NOT\b|[^\s()]+)")


def tokenize(query):
    return [m.group(1) for m in TOKEN.finditer(query)]


class Parser:
    def __init__(self, tokens):
        self.tokens, self.pos = tokens, 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, expected=None):
        tok = self.peek()
        if tok is None or (expected and tok != expected):
            raise SyntaxError(f"expected {expected or 'a term'} at position {self.pos}, found {tok}")
        self.pos += 1
        return tok

    def parse(self):
        tree = self.expr()
        if self.peek() is not None:
            raise SyntaxError(f"unexpected {self.peek()} at position {self.pos}")
        return tree

    def expr(self):
        node = self.term()
        while self.peek() == "OR":
            self.take("OR")
            node = ("OR", node, self.term())
        return node

    def term(self):
        node = self.factor()
        while self.peek() == "AND":
            self.take("AND")
            node = ("AND", node, self.factor())
        return node

    def factor(self):
        if self.peek() == "NOT":
            self.take("NOT")
            return ("NOT", self.factor())
        if self.peek() == "(":
            self.take("(")
            node = self.expr()
            self.take(")")
            return node
        return ("TERM", self.take())
```

The parser produces a **query tree**. `paper OR date AND book` parses to

```text
("OR", ("TERM", "paper"), ("AND", ("TERM", "date"), ("TERM", "book")))
```

with AND grouped below OR, as the grammar requires. Operators are recognized only in capitals, the convention of many search systems, so that *and* and *or* in a query such as `rock and roll` are treated as words rather than operators.

## Evaluating the tree

Evaluation walks the tree from the leaves up. Each leaf is analyzed into an index term and replaced by its postings. Each operator combines its children with the corresponding set operation:

```python
def evaluate(node, postings, all_docs, analyze):
    op = node[0]
    if op == "TERM":
        return postings.get(analyze(node[1]), set())
    if op == "NOT":
        return all_docs - evaluate(node[1], postings, all_docs, analyze)
    left = evaluate(node[1], postings, all_docs, analyze)
    right = evaluate(node[2], postings, all_docs, analyze)
    return left & right if op == "AND" else left | right
```

On the example postings, with five documents in the collection:

| Query | Result |
|---|---|
| `paper OR date AND book` | 1, 2, 3 |
| `(paper OR date) AND book` | 3 |
| `NOT paper AND book` | 3, 4 |
| `paper AND NOT (date OR book)` | 1 |

This evaluator uses Python sets for clarity. A production evaluator works on sorted postings lists with the [[postings-intersection|merge algorithms]], reorders the tree's children before evaluating them, as described in [[boolean-query-optimization|optimizing Boolean queries]], and turns `x AND NOT y` into a single difference operation rather than computing a complement.

Separating parsing from evaluation, so that the parser produces a tree and the evaluator consumes it, is what makes those optimizations possible. A parser that computes sets while it parses commits to the order in which the query was written.

## Malformed queries

Users type incomplete queries. A parser should reject them with a message that explains why, rather than guess or silently return nothing. The parser above reports three common errors:

| Query | Error |
|---|---|
| `paper AND` | expected a term at position 2 |
| `(paper OR date` | expected `)` at position 4 |
| `paper date` | unexpected `date` at position 1 |

The last is a design decision rather than an error in any absolute sense. Many systems, including web search engines, treat adjacent terms as an implicit AND. Supporting that means changing the `term` rule to continue whenever the next token begins a factor, not only when it is AND.

Writing a parser also avoids a tempting shortcut. Converting a query to a Python expression and calling `eval()` appears to work, but it executes whatever the user typed as code, which is a serious security hole, and it ties the query language to Python's syntax. The course project explicitly required parsing queries without `eval()`.

## Analysis inside queries

Each query term must be analyzed exactly as document terms were: tokenized, case-folded, checked against the stop list, and stemmed (see [[text-processing-and-indexing|text processing and indexing]]). Two complications arise in Boolean queries.

**Analyze each term exactly once.** If analysis happens both when the query is tokenized and again when a term is looked up, terms are stemmed twice. The [[porter-stemmer|Porter stemmer]] is not idempotent: *defense* stems to `defens`, and `defens` stems to `defen`, which is not in the index.

**Decide what a removed stop word means.** If analysis discards a query word, the tree loses a leaf, and the operator above it is left with a missing operand. Treating the missing operand as an empty set is wrong for AND, because `x AND ∅` is always empty, so `Department AND of AND Defense` would return nothing. The removed word should instead act as the identity element of its operator: the set of all documents for AND, the empty set for OR. The simplest implementation removes the leaf and its operator from the tree before evaluation, so that the query becomes `Department AND Defense`.

## Lessons from my assignment

The second assignment in the course was to answer Boolean queries over the HW01 index. For each query of two to four words, the program generated every combination of AND and OR between the words, evaluated each, and ordered the results by TF-IDF score. My solution, [HW02 on GitHub](https://github.com/mdb42/information-retrieval/tree/main/HW02), contains a hand-written recursive-descent parser. It handles AND, OR, NOT, and parentheses, computes NOT by subtracting from the set of all documents, and never calls `eval()`. Testing its parser class against a small stand-in index, for this article, showed three problems.

**Precedence differs from the documentation.** The parser's docstring states the precedence as NOT > AND > OR, but AND and OR are handled in the same loop, so they are evaluated strictly left to right. `paper OR date AND book` is evaluated as `(paper OR date) AND book` and returns document 3 instead of 1, 2, and 3. Either reading is defensible if it is the intended one, but the code and its documentation disagree, and a user who reads the docstring will misread the results.

**Dropped words empty AND queries.** The query tokenizer drops stop words and, like the HW01 indexer, any token that is not purely alphabetic. `Department AND of AND Defense` becomes `depart AND AND defens`. When the parser meets the second AND where it expects a term, it returns an empty set, and the intersection with an empty set is empty. The same happens to `word-occurrence AND frequency`, because the hyphenated word fails the letters-only test and disappears. Three of the assignment's five queries contain such a word: *basis of recommendations*, *Department of Defense*, and *word-occurrence frequency*. In each, the combinations that join the dropped word with AND return nothing.

**Terms are stemmed twice.** The double-stemming error described in [[building-an-indexing-pipeline|building an indexing pipeline]] carried over from HW01: the parser stems each term when tokenizing the query and again when looking it up. For the assignment's queries, *defense* becomes `defen` and *purpose* becomes `purpo`, neither of which is in the index. Those two words therefore never match any document, so in *Department of Defense* and *general purpose computer programs*, every combination that requires either word returns nothing.

Each problem is silent. The program runs, returns plausible results for most combinations, and gives no sign that some answers are wrong. The remedies are the ones described above: one rule per precedence level, a separate analysis step applied to each leaf exactly once, and removal of stop-word leaves before evaluation. A small set of tests with hand-computed answers, like the table in the evaluation section, would have caught all three.

## References

- Aho, A. V., Lam, M. S., Sethi, R., and Ullman, J. D. (2006). *Compilers: Principles, Techniques, and Tools*, 2nd edition, chapter 4. Addison-Wesley.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 1.3–1.4. Cambridge University Press.
