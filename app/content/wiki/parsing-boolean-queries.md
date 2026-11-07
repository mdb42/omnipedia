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

with AND grouped below OR, as the grammar requires. Operators are recognized only in capitals, the convention of many search systems, so that lowercase *and* and *or* are treated as ordinary words rather than operators. (In this grammar, the words of `rock and roll` would still need operators between them, as discussed under malformed queries below.)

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

This evaluator uses Python sets for clarity, and it assumes that any leaves whose words analysis would discard, such as stop words, have already been removed from the tree, for reasons explained below. A production evaluator works on sorted postings lists with the [[postings-intersection|merge algorithms]], reorders the tree's children before evaluating them, as described in [[boolean-query-optimization|optimizing Boolean queries]], and turns `x AND NOT y` into a single difference operation rather than computing a complement.

Separating parsing from evaluation, so that the parser produces a tree and the evaluator consumes it, is what makes those optimizations possible. A parser that computes sets while it parses commits to the order in which the query was written.

## Malformed queries

Users type incomplete queries. A parser should reject them with a message that explains why, rather than guess or silently return nothing. The parser above reports three common errors:

| Query | Error |
|---|---|
| `paper AND` | expected a term at position 2 |
| `(paper OR date` | expected `)` at position 4 |
| `paper date` | unexpected `date` at position 1 |

The last is a design decision rather than an error in any absolute sense. Many systems, including web search engines, treat adjacent terms as an implicit AND. Supporting that means changing the `term` rule to continue whenever the next token begins a factor, not only when it is AND.

Writing a parser also avoids a tempting shortcut. Converting a query to a Python expression and calling `eval()` appears to work, but it executes whatever the user typed as code, which is a serious security hole, and it ties the query language to Python's syntax.

## Analysis inside queries

Each query term must be analyzed exactly as document terms were: tokenized, case-folded, checked against the stop list, and stemmed (see [[text-processing-and-indexing|text processing and indexing]]). Two complications arise in Boolean queries.

**Analyze each term exactly once.** If analysis happens both when the query is tokenized and again when a term is looked up, terms are stemmed twice, and the [[porter-stemmer|Porter stemmer]] is not idempotent, so a second pass can produce a stem that is not in the index.

**Decide what a removed stop word means.** If analysis discards a query word, the tree loses a leaf, and the operator above it is left with a missing operand. Treating the missing operand as an empty set is wrong for AND, because `x AND ∅` is always empty, so `Department AND of AND Defense` would return nothing. The removed word should instead act as the identity element of its operator: the set of all documents for AND, the empty set for OR. The simplest implementation removes the leaf and its operator from the tree before evaluation, so that the query becomes `Department AND Defense`.

## Lessons from my assignment

The second assignment in the course was to answer Boolean queries over an extended version of the HW01 index, which added term frequencies and changed the preprocessing. For each query of two to four words, the program generated every combination of AND and OR between the words, evaluated each, and ordered the results by TF-IDF score. Submissions were checked against expected answers for a set of searches on a provided dataset. Precedence had not yet been covered in the course, and the expected answers assumed the operators were applied left to right. An earlier version of my parser that followed the conventional precedence did not match them. It also evaluated set expressions in a way that could have executed injected code, so I set it aside. My submitted solution, [HW02 on GitHub](https://github.com/mdb42/information-retrieval/tree/main/HW02), contains a hand-written recursive-descent parser. It handles AND, OR, NOT, and parentheses, computes NOT by subtracting from the set of all documents, never calls `eval()`, and matched the expected answers.

Testing the parser class in isolation for this article, against a small stand-in index, shows how it behaves beyond the assignment's searches. The stand-in only approximates the assignment's data and preprocessing, so these tests describe the parser, not what the graded runs returned. Three points are worth noting.

**Precedence is left to right.** AND and OR are handled in the same loop and applied in the order written, as the assignment's expected answers required, so `paper OR date AND book` is evaluated as `(paper OR date) AND book` and returns document 3 rather than 1, 2, and 3. The parser's docstring, however, still describes the conventional precedence NOT > AND > OR. Reusing the parser outside the assignment would mean either updating the documentation or adding a precedence level for AND, as in the grammar above.

**Dropped words become empty operands.** The query tokenizer drops stop words and any token that is not purely alphabetic, a filter carried over from HW01 that the HW02 index itself no longer applied. `Department AND of AND Defense` becomes `depart AND AND defens`. When the parser meets the second AND where it expects a term, it returns an empty set, and the intersection with an empty set is empty. The hyphenated *word-occurrence* fails the letters-only test and disappears in the same way, so `word-occurrence AND frequency` returns nothing, even though the index probably contains the hyphenated term. With OR elsewhere in the expression the result is not always empty, but it is still wrong: `basis AND of OR recommendations` returns every document containing *recommendations* and loses those containing only *basis*. Three of the assignment's five queries contain such a word: *basis of recommendations*, *Department of Defense*, and *word-occurrence frequency*.

**Terms are stemmed twice.** The double-stemming error described in [[building-an-indexing-pipeline|building an indexing pipeline]] carried over from HW01: the parser stems each term when tokenizing the query and again when looking it up. For the assignment's queries, *defense* becomes `defen` and *purpose* becomes `purpo`, neither of which is in the index. Those two words therefore never match any document, so in *Department of Defense* and *general purpose computer programs*, every combination that requires either word returns nothing.

The last two problems are silent. The parser runs, returns plausible results for most combinations, and gives no sign that some answers are missing. The remedies are the ones described above: one rule per precedence level, a separate analysis step applied to each leaf exactly once, and removal of stop-word leaves before evaluation. A small set of tests with hand-computed answers, like the table in the evaluation section, catches all three.

## References

- Aho, A. V., Lam, M. S., Sethi, R., and Ullman, J. D. (2006). *Compilers: Principles, Techniques, and Tools*, 2nd edition, chapter 4. Addison-Wesley.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 1.3–1.4. Cambridge University Press.
