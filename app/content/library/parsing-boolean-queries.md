---
title: Parsing and Evaluating Boolean Queries
summary: How a typed Boolean query becomes a tree and a set of documents, on the postings paper {1, 2}, date {2, 3} and book {3, 4}. Precedence and associativity as conventions (Westlaw's differs), written as a grammar with one rule per level; Dijkstra's priority stack, Pratt's binding powers and recursive descent; a parser traced call by call; evaluating the tree; rejecting or repairing malformed queries; analyzing each query word once, and a removed stop word as the identity of its operator; this site's parser and what testing it with the index changed. Worked problems: every AND/OR combination read two ways, a traced parse, and a stop word under each operator.
tags: information retrieval, Boolean retrieval, parsing, implementation
parent: boolean-retrieval
---

The usual precedence of Boolean operators, NOT over AND over OR, becomes a grammar with one rule per level and a recursive-descent parser with one function per rule. Over the postings `paper` → {1, 2}, `date` → {2, 3} and `book` → {3, 4}, `paper OR date AND book` returns documents 1, 2 and 3 by precedence but only 3 read left to right. Of the $2^{n-1}$ AND/OR combinations of $n$ distinct words, the $2^{n-1} - n$ with an OR before an AND are different Boolean functions under the two readings, though results can agree. Each query word must be analyzed once; a removed stop word must act as its operator's identity: all documents under AND, none under OR. Limits: precedence is a convention (Westlaw's differs); the postings example has five documents.

A user types `paper OR date AND book` into a Boolean search box. Take a collection of five documents in which *paper* occurs in documents 1 and 2, *date* in 2 and 3, and *book* in 3 and 4. If AND binds more tightly than OR, the query is `paper OR (date AND book)`, and it returns documents 1, 2 and 3. Read strictly from left to right, it is `(paper OR date) AND book`, and it returns document 3 alone. The words and the postings are the same, and the answers differ, so the string by itself does not say which documents the user asked for. Something in the search system has to choose one reading, and the choice is made when the query is parsed.

The **parser** is the component that turns a query string into a structure the system can evaluate. That structure is the **query tree**: each leaf is a query word, and each inner node is an operator applied to its children. The tree, not the string, is what the rest of the system works on. [[boolean-query-optimization|Optimizing Boolean Queries]] reorders it, the [[postings-intersection|merge algorithms]] evaluate its nodes, and an error in the tree passes silently to both, since every later stage computes faithfully the query it was given.

This page assumes [[boolean-model|The Boolean Retrieval Model]], the [[inverted-index|inverted index]] and [[postings-intersection|Intersecting Postings Lists]]. It is the home of operator precedence in Boolean queries, the query tree, the treatment of query words that analysis removes, and the grammar and repairs of this site's Boolean parser, whose index [[how-this-search-works|How This Search Works]] describes. It follows Manning, Raghavan and Schütze (2008, §1.3 and §1.4) for Boolean query processing, Wirth (1996, chapters 2 to 4 and §7.3) for grammars, recursive descent and error handling, and Dijkstra (1961) and Pratt (1973) for operator precedence. Every result on the example postings, and every tree of this site's parser, comes from `tools/experiments/boolean/parsing.py`.

## Precedence and associativity, written as a grammar

The conventional precedence of the Boolean operators, from tightest to loosest, is NOT, then AND, then OR, with parentheses overriding it. `NOT a AND b OR c` therefore means `((NOT a) AND b) OR c`. Python's operator table has the same order, `not x` above `and` above `or`, and says that "Operators in the same box group left to right" (Python Software Foundation, *The Python Language Reference*, §6.17). Under this convention `paper OR date AND book` is `paper OR (date AND book)`.

{{figure: parse-trees.svg | The two readings of paper OR date AND book as trees, each node labeled with the documents it evaluates to. With AND binding tighter, AND joins date and book into {3}, and OR adds paper's {1, 2} to give {1, 2, 3}. Read left to right, OR forms {1, 2, 3} first and AND with book cuts it to {3}. Same words, same postings, different trees, different answers.}}

The convention is a choice, and a system can make a different one. In the Boolean syntax of the legal search service Westlaw, as Manning, Raghavan and Schütze (2008, §1.4, Example 1.1, p. 15) describe it, "a space between words represents disjunction (the tightest binding operator)" and `&` is AND. Written in that syntax, `paper date & book` means `(paper OR date) AND book` and returns document 3 on the example postings, the left-to-right answer reached by a different rule. Neither reading is right in itself. A system has to choose one, document it and apply it everywhere, and the user who knows the rule can always add parentheses.

Wirth (1996, §2, p. 12) makes the general point with arithmetic: $4 + 2 + 1$ is 7 under either grouping, but $(4 - 2) - 1 = 1$ while $4 - (2 - 1) = 3$, so "Every sentence must have a single structure in order to be unambiguous." A **grammar** is the standard way to give every query exactly one structure. It is a set of rules, each saying what a named part of the query may consist of. For the Boolean operators, one rule per precedence level is enough:

```text
expr    := term ( OR term )*
term    := factor ( AND factor )*
factor  := NOT factor | "(" expr ")" | WORD
```

Each rule handles one operator and leaves the tighter-binding operators to the rule below it. An `expr` is a sequence of `term`s joined by OR, a `term` is a sequence of `factor`s joined by AND, and a `factor` is a negation, a parenthesized expression or a word. Because OR appears only in the top rule, every AND is grouped inside a `term` before any OR can join two `term`s. A grammar with one rule for both operators, `expr := factor ( (AND | OR) factor )*`, would give the left-to-right reading instead, because it applies each operator as it is read.

**Precedence** decides how different operators group. **Associativity** decides how a run of the same operator groups: `a AND b AND c` could be `(a AND b) AND c` or `a AND (b AND c)`. For AND and OR the choice cannot change the answer, since intersection and union are associative, so a parser may pick either. The loops in this grammar build left-leaning trees, the grouping Python's table also gives. The same freedom lets an optimizer regroup the terms after parsing and intersect the rarest lists first, as [[boolean-query-optimization|Optimizing Boolean Queries]] describes. Subtraction has no such freedom, which is why Wirth's example needs it.

**Example (NOT binds tightest).** Under this grammar, `NOT paper OR date` and `NOT (paper OR date)` do not mean the same thing. NOT binds tightest, so the first is `(NOT paper) OR date`. In the five documents, `NOT paper` is $\{3, 4, 5\}$, and its union with the documents of `date`, $\{2, 3\}$, is 2, 3, 4 and 5. `paper OR date` is $\{1, 2, 3\}$, so `NOT (paper OR date)` returns only 4 and 5.

## Precedence made mechanical: a priority stack, binding powers and recursive descent

A precedence table states what a query means, and a parser must reach that meaning while reading the tokens once, from left to right. The difficulty is that the parser meets `paper OR date` before it learns whether an AND follows, so it cannot build the OR node when it reads OR. Three published methods solve this by holding an operator back until the parser knows whether a tighter one follows.

Dijkstra (1961, "Making a Translator for ALGOL 60", pp. 7–8) assigned priority numbers to the delimiters of ALGOL 60, among them 5 for ∨, 6 for ∧ and 7 for ¬, the same order as NOT, AND, OR. He compared translation to "shunting at a three way railroad junction". Identifiers go straight to the output. Before an incoming operator goes onto the stack, operators are moved from the top of the stack to the output "as long as their priority number is greater then or equal to the proirity number of the new operator" (his spelling). An opening bracket enters the stack with priority 0, "thus shielding all postponed operations until the corresponding closing bracket has been encountered". On `paper OR date AND book` the rule runs as follows (this page's trace of his rule). *paper* goes out. OR goes onto the empty stack. *date* goes out. AND arrives with a higher priority than the OR below it, so OR stays and AND goes on top. *book* goes out, and at the end the stack empties from the top: AND, then OR. The output, `paper date book AND OR`, applies AND to *date* and *book* before OR, which is the conventional tree. As the trace shows, the "or equal" in the rule makes a run of one operator group to the left, since a second AND sends the first one out before it is stacked.

Pratt (1973, §2.2) credits Floyd (1963) with the approach "called operator precedence": the outcome for each pair of operators is announced in advance, and Floyd suggested encoding it as a number for each operand position, numbers that Pratt notes "are sometimes called 'binding powers'". Pratt's own method (§3) keeps the numbers and drops the explicit stack. The parser is called with a binding power, reads one operand, and keeps extending it while the next operator binds more strongly than that power; the right operand of each operator is read by a recursive call. In his words, the Floyd parser was modified "to work top-down, implementing the stack by means of recursion, a technique known as recursive descent". His first example (§4), an on-line theorem prover, parses propositional formulas with ∨ reading its right operand at power 3, ∧ at power 4 and negation at power 5, again NOT, AND, OR.

**Recursive descent**, already a known technique when Pratt wrote (§3), in its grammar-driven form writes one procedure for each rule of the grammar. Wirth (1996) gives the translation: each repetition in a rule becomes a `WHILE` loop that runs as long as the next symbol can begin the repeated part (§3, p. 14), and each occurrence of a named rule becomes a call to that rule's procedure (§4.1, p. 18). Decisions are made "on the basis of the single, next input symbol only" (p. 19). The method also explains the shape of the grammar above. A rule written `expr := expr OR term | term` has two alternatives that begin with the same symbols, so one symbol of lookahead cannot choose between them, and Wirth (pp. 18–19) concludes that such "left recursion can and must be replaced by repetition"; the loops in the grammar are that replacement. (Followed literally, the left-recursive rule would also have `expr` call itself before reading any token.) In the parser built from the grammar, the call stack does the work of Dijkstra's operator stack (compare Pratt, §3, whose stack of return addresses "plays essentially the same role as the stacks described explicitly in other parsing schemes"): a `term` called to read one operand of OR keeps consuming ANDs before it returns. The dates are those of the sources cited here, not of the inventions: apart from Pratt's account of modifying Floyd's parser, the sources cited here do not say how the methods influenced one another.

## A recursive-descent parser

The grammar translates directly into a recursive-descent parser, with one method per rule:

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

The parser produces the query tree. `paper OR date AND book` parses to

```text
("OR", ("TERM", "paper"), ("AND", ("TERM", "date"), ("TERM", "book")))
```

with AND grouped below OR, as the grammar requires. Tracing the calls shows how. The tokens are `paper`, `OR`, `date`, `AND`, `book`. Each line below is a call to one of the three rule functions, indented by its depth and showing the next unread token, followed by the value it returns:

```text
expr    (next token: paper)
  term    (next token: paper)
    factor    (next token: paper)
    -> ('TERM', 'paper')
  -> ('TERM', 'paper')                      the next token is OR, so term stops
  [expr consumes OR]
  term    (next token: date)
    factor    (next token: date)
    -> ('TERM', 'date')
    [term consumes AND]
    factor    (next token: book)
    -> ('TERM', 'book')
  -> ('AND', ('TERM', 'date'), ('TERM', 'book'))
-> ('OR', ('TERM', 'paper'), ('AND', ('TERM', 'date'), ('TERM', 'book')))
```

The decisive moment in parsing `paper OR date AND book` is the second call to `term`. Called by `expr` to read one operand of OR, it keeps consuming `AND factor` pairs before returning, so `date AND book` is complete before `expr` builds the OR node. The first call to `term` returned after one factor, because the token after `paper` was OR, which `term` does not handle. Precedence is encoded in which function owns which loop, and associativity in the loops themselves: each pass wraps the tree built so far as the left child of a new node.

This parser recognizes operators only in capitals, as this site's search box does, so that a lowercase *and* or *or* is an ordinary word. In this grammar the words of `rock and roll` would still need operators between them, as the section on malformed queries below explains.

## Evaluating the query tree

A query tree becomes a set of documents by evaluation from the leaves up. Each leaf is analyzed into an index term and replaced by its postings from the [[inverted-index|inverted index]]. Each operator combines its children with the corresponding set operation: intersection for AND, union for OR, and the complement within the collection for NOT. Manning, Raghavan and Schütze (2008, §1.3, p. 12) note that for arbitrary Boolean queries a system has "to evaluate and temporarily store the answers for intermediate expressions"; in a tree, those intermediate expressions are the inner nodes.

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

On the postings `paper` → {1, 2}, `date` → {2, 3} and `book` → {3, 4}, with five documents in the collection, the evaluator returns:

| Query | Result |
|---|---|
| `paper OR date AND book` | 1, 2, 3 |
| `(paper OR date) AND book` | 3 |
| `NOT paper AND book` | 3, 4 |
| `paper AND NOT (date OR book)` | 1 |

This evaluator uses Python sets for clarity. It assumes that any leaves whose words analysis would discard, such as stop words, have already been removed from the tree, for reasons the section on analysis inside queries gives. A production evaluator differs in three ways:

- it works on sorted postings lists with the [[postings-intersection|merge algorithms]] (Manning, Raghavan and Schütze, 2008, §1.3, pp. 10–11);
- it reorders the tree's children before evaluating them, as [[boolean-query-optimization|Optimizing Boolean Queries]] describes;
- it evaluates `x AND NOT y` as one difference of two lists rather than computing the complement of `y` over the whole collection, whose cost grows with the collection; Manning, Raghavan and Schütze (2008, Exercise 1.11, p. 14) ask why the naive evaluation "is normally very expensive", and [[postings-intersection|Intersecting Postings Lists]] gives the merge.

Separating parsing from evaluation, so that the parser produces a tree and the evaluator consumes it, is what makes those changes possible. A parser that computes sets while it parses commits to the order in which the query was written, and leaves the optimizer nothing to reorder.

## Malformed queries: reject or repair

A query that does not fit the grammar needs a decision too, because users type incomplete queries. The strict parser above rejects them with a message that says where the parse failed, rather than guess or silently return nothing. It reports three common errors:

| Query | Error |
|---|---|
| `paper AND` | expected a term at position 2 |
| `(paper OR date` | expected `)` at position 4 |
| `paper date` | unexpected `date` at position 1 |

The last is a design decision rather than an error in any absolute sense. A system may read adjacent words as an implicit AND, as this site's parser does inside a Boolean query. Supporting that means changing the `term` rule to continue whenever the next token can begin a factor, not only when it is AND.

The alternative to rejecting is repairing. Wirth (1996, §7.3, pp. 34–35) observes that a parser can continue after an error only under a hypothesis about what the error was: "a part of the subsequent text must be skipped, or certain symbols must be inserted". His example meets a missing closing parenthesis by reporting it, with `Mark(" ) missing")`, and parsing on as if it were there. A repair is a guess about the user's meaning, so a parser that repairs should say what it assumed; this site's parser, described below, does both.

Writing a parser also avoids a tempting shortcut. Converting the query to a Python expression and calling `eval()` appears to work, but Python's documentation warns that the function "executes arbitrary code. Calling it with untrusted user-supplied input will lead to security vulnerabilities" (Python Software Foundation, *The Python Standard Library*, "Built-in Functions"). It also ties the query language to Python's syntax and precedence.

## Analysis inside queries

A leaf of the query tree holds the word the user typed, but the index holds terms. Each query word must therefore be analyzed exactly as the documents' words were: tokenized, case-folded, checked against the [[stop-words|stop list]] and stemmed, the steps [[text-processing-and-indexing|Text Processing and Indexing]] covers. Two complications arise in Boolean queries.

**Analyze each word exactly once.** Suppose the query is analyzed when it is tokenized and again when each term is looked up. Every query word is then stemmed twice. The [[porter-stemmer|Porter stemmer]] is not idempotent: in this site's implementation it turns *defense* into `defens` and `defens` into `defen`, and *purpose* into `purpos` and then `purpo`. The index, built with one pass, holds `defens`, so a query word stemmed twice looks up `defen` and finds nothing. No error is raised. [[building-an-indexing-pipeline|Building an Indexing Pipeline]] measures how often this happens across a news collection when an indexer's query parser repeats the analysis in its own code. The tree gives the remedy a natural place: the parser leaves words unanalyzed, and the evaluator analyzes each leaf once, with the analyzer that built the index.

**Decide what a removed word means.** If analysis discards a query word, the tree loses a leaf, and the operator above it is left with a missing operand. Treating the missing operand as an empty set fails for AND, because the intersection of any set with the empty set is empty: `Department AND of AND Defense` would return nothing. Treating it as the set of all documents fails for OR, where it returns the whole collection. The removed word should act as the **identity element** of its operator, the set that leaves the other operand unchanged: all documents for AND, the empty set for OR. The simplest implementation removes the leaf and its operator from the tree before evaluation, so that the query becomes `Department AND Defense`.

The same rule covers any filter that drops a query word, not only a stop list. A filter that keeps only tokens made entirely of letters, such as Python's `isalpha()` test, drops the hyphenated *word-occurrence*, and under the empty-set treatment `word-occurrence AND frequency` returns nothing. In a query that mixes the operators, the empty-set treatment need not empty the result; it can change it and still look plausible. On the example postings, `date AND of OR book` should mean `date OR book`, documents 2, 3 and 4, but with *of* as the empty set it returns `book` alone, documents 3 and 4 (this page's arithmetic). Nothing in the answer shows that document 2 is missing. Neither this failure nor the double stem raises an error, so neither shows until a query's answer is compared with one computed by hand; a few such queries, like the rows of the evaluation table, catch both. The test has to run through the parser and the index together, since each failure lies in how one hands its result to the other.

## The parser behind this site's search

The search box on this site accepts the same kind of Boolean query, and its parser makes several of the decisions above the other way. A query that contains AND, OR or NOT in capitals, or a parenthesis that groups, is parsed as Boolean; `&&` and `||` are read as AND and OR. Any other query is free text, in which a plain word is optional and the matches are ranked, in the style of a web search engine. The Boolean grammar, in `app/query.py`, is

```text
or_expr  := and_expr ( OR and_expr )*
and_expr := not_expr ( [AND] not_expr )*
not_expr := NOT not_expr | primary
primary  := "(" or_expr ")" | atom
```

It has the same three precedence levels as the grammar above, with two changes. The brackets around AND make it optional, so adjacent terms are joined by an implicit AND, the extension described under malformed queries. And the loops collect all the operands of a run into one node, `('and', [x, y, z])`, rather than nesting binary nodes, so a flattened conjunction is produced directly.

An atom can be more than a word:

- a quoted phrase;
- a word with a field prefix such as `title:`;
- a prefix pattern such as `crawl*`;
- a word with a leading minus, which the parser reads as NOT.

Words are left unanalyzed in the tree and are stemmed when the index evaluates it, so each leaf is analyzed once. [[how-this-search-works|How This Search Works]] describes the index that analyzes and evaluates the tree. A possessive *'s* is dropped from query words, as it is from page text, so `Porter's` searches for `Porter`. Run on example queries, the parser produces these trees:

| Query | Tree |
|---|---|
| `paper OR date AND book` | `or[paper, and[date, book]]` |
| `paper OR date book` | `or[paper, and[date, book]]` |
| `NOT a AND b OR c` | `or[and[not a, b], c]` |
| `(stemming OR lemmatization) AND NOT porter` | `and[or[stemming, lemmatization], not porter]` |
| `"inverted index" -bm25 OR title:pagerank` | `or[and[phrase "inverted index", not bm25], title:pagerank]` |
| `crawl* AND NOT robots.txt` | `and[prefix crawl, not phrase "robots txt"]` |
| `(selection OR mutation)-ES` | `and[or[selection, mutation], not ES]` |

The second query gives the same tree as the first, because the implicit AND binds as tightly as the explicit one. In the fifth, the minus sign and the space both behave as their Boolean equivalents, and the field restriction travels with its word. In the sixth, `robots.txt` is one written word but two tokens, so it becomes a two-word phrase. In the last, the minus sign is written against the closing parenthesis of a group that holds an operator, so it applies to the next word: the query means `(selection OR mutation) AND NOT ES`.

The site's parser also handles malformed queries the opposite way from the strict parser. It never rejects a query. It repairs what it can, in the two ways Wirth describes (inserting a symbol or skipping one), and reports its repairs as notes shown above the results:

| Query | Parsed as | Note |
|---|---|---|
| `(paper OR date` | `or[paper, date]` | added a missing ")" |
| `a AND OR b` | `and[a, b]` | ignored OR with nothing before it |
| `paper AND` | `paper` | ignored AND with nothing after it |

A search box used by the public should return something useful for an imperfect query, and the note keeps the guess visible. Nesting is capped at 16 levels of parentheses, beyond which further opening parentheses are ignored with a note, and the search box keeps the first 200 characters of a query. No query it accepts can therefore exhaust the parser's recursion.

### What testing the parser and index together changed

When this page was first written, in November 2026, testing this site's parser and index together showed four behaviors that did not match what the queries meant. All four have since been changed.

- **A hyphen after a closing parenthesis was read as NOT.** The lexer treated every parenthesis as grouping, so it split `(1+1)-ES`, the name of an evolution strategy, into `(1+1)` and `-ES`. The second token was an atom with a leading minus. The query became `and[phrase "1 1", not ES]`, which excluded pages that mention ES, the opposite of what was meant. The lexer now splits the query at spaces first. It treats a leading `(` or trailing `)` of a chunk as grouping only if what they enclose is balanced. `(1+1)-ES` and `f(x)` are single written words, searched by their parts, while `(a OR b)` still groups, and `-(a OR b)` negates the group. An operator written against a parenthesis, as in `(a)OR(b)`, and punctuation after a closing one, as in `(a OR b), c`, are split off first. A sign written against the `)` of a group that holds an operator applies to the next word, as in the last row of the trees above.
- **A stop word became the set of all documents, under any operator.** The index evaluated a stop word as every document. That is the identity element for AND, as the section on analysis inside queries recommends. For OR the identity is the empty set, and `the OR pagerank` returned every article on the site. The evaluator now returns "no constraint" for a node that holds only stop words, and each operator decides what that means: AND and OR skip it, and NOT of it is also no constraint. `the OR pagerank` returns the same articles as `pagerank`, with a note that "the" was ignored.
- **Greek letters matched nothing.** The tokenizer kept only the letters a to z and the digits after accent folding. A query word such as μ was looked up, found no postings, and evaluated to the empty set. Greek letters are now replaced by their names on both sides. μ in a query is searched as "mu", and the index adds the names of the Greek letters used in each article's mathematics, written there as TeX commands such as `\mu`. A search for `(μ,λ)-ES` or `mu lambda` now finds the evolution-strategy articles.
- **A dangling AND was dropped without a note**, although the module's documentation said every repair is reported. The note is now added.

None of these was a parsing problem in the narrow sense. Each came from a boundary between components, where one side's decision was not the other's:

- the lexer and the atom syntax, in the first;
- the analyzer and the evaluator, in the second and third;
- the parser's documentation and its behavior, in the fourth.

The second and third changes apply this page's remedies at those boundaries: give the query and the index the same analysis, decide in the tree what a removed word means for its operator, and test the parser and index together on queries whose answers were computed by hand. The first and fourth make the lexer and the notes do what the parser's documentation says. Each change has a regression test in `tools/search/test_search.py`. The trees and repairs above come from `tools/experiments/boolean/parsing.py`, which runs the site's parser in `app/query.py` as it stands and asserts both tables, so a change to the parser that alters them makes the script fail.

## Terms used on this page

- **Associativity**: the rule for grouping a run of one operator, such as `a AND b AND c`.
- **Grammar**: a set of rules, each saying what a named part of a query may consist of.
- **Identity element**: for an operator, the operand that leaves the other unchanged; all documents for AND, the empty set for OR.
- **Implicit AND**: reading two adjacent words with no operator between them as joined by AND.
- **Parser**: the component that turns a query string into a query tree, or rejects it.
- **Precedence**: the rule for which of two different operators groups first.
- **Query tree**: a query's structure, with words at the leaves and operators at the inner nodes.
- **Recursive descent**: parsing with one procedure per grammar rule, each calling the procedures of the rules it names.
- **Token**: one piece of the query string as the parser reads it: a word, an operator or a parenthesis.

## Worked problems

Throughout, the collection has five documents and the postings are `paper` → {1, 2}, `date` → {2, 3} and `book` → {3, 4}. The script checks every result.

**Problem 1.** Join $n$ distinct words with every combination of AND and OR, and evaluate each combination with the operators applied from left to right. How many combinations are there? Carry this out for *paper*, *date*, *book*. For which combinations would the conventional precedence give a different answer?

*Solution.* A query of $n$ words has $n - 1$ gaps between words, and each gap takes AND or OR, so there are $2^{n-1}$ combinations: 2 for two words, 4 for three and 8 for four. For three words exactly one, `paper OR date AND book`, is read differently by the two rules; in general $2^{n-1} - n$ are.

*The approach.* Evaluation from left to right needs no tree. Keep one running set, start it at the postings of the first word, and for each following word replace it by its intersection or union with that word's postings. The running set is the value of everything read so far, which is exactly the left-to-right grouping $((w_1 \circ w_2) \circ w_3) \circ \dots \circ w_n$. Generating the combinations is a count from 0 to $2^{n-1} - 1$ in binary, reading each bit as AND or OR. No string is ever handed to an interpreter, so nothing a user types can run as code.

For the three words:

| Combination | Left to right | Result | Conventional precedence | Result |
|---|---|---|---|---|
| `paper AND date AND book` | ({1, 2} ∩ {2, 3}) ∩ {3, 4} = {2} ∩ {3, 4} | none | the same grouping | none |
| `paper AND date OR book` | ({1, 2} ∩ {2, 3}) ∪ {3, 4} = {2} ∪ {3, 4} | 2, 3, 4 | the same grouping | 2, 3, 4 |
| `paper OR date AND book` | ({1, 2} ∪ {2, 3}) ∩ {3, 4} = {1, 2, 3} ∩ {3, 4} | 3 | {1, 2} ∪ ({2, 3} ∩ {3, 4}) = {1, 2} ∪ {3} | 1, 2, 3 |
| `paper OR date OR book` | ({1, 2} ∪ {2, 3}) ∪ {3, 4} | 1, 2, 3, 4 | the same grouping | 1, 2, 3, 4 |

One combination of the four is read differently, the one in which an OR comes before an AND. That is the general rule. If every AND comes before every OR, the conventional reading groups the leading run of ANDs first and then applies the ORs in order, which is the left-to-right grouping. If some OR is followed later by an AND, and the words are all different, the two readings are different Boolean functions. With a repeated word they can coincide: `a OR b AND a` is `a` under both readings. To see that the readings differ for distinct words, consider a document that contains the words before the first OR and no others. Read from left to right, the running value is true at the first OR, stays true through any further ORs, turns false at the next AND, whose word is missing, and stays false to the end, since every later word is missing too. Read by precedence, the words before the first OR form a complete AND group that is true, and the query is an OR of such groups, so it is true. The readings disagree on that document.

The combinations with no OR before an AND are a run of ANDs followed by a run of ORs, and there are $n$ of them for $n$ words (the run of ANDs can have $0, 1, \dots, n - 1$ operators). So $2^{n-1} - n$ combinations are grouped differently, and for distinct words they are different functions: 0 of 2 for two words, 1 of 4 for three, and 4 of 8 for four. Whether the results also differ depends on the postings.

**Problem 2.** Parse `NOT paper AND (date OR book)` with the grammar of this page, and evaluate the tree.

*Solution.* The tree is `("AND", ("NOT", ("TERM", "paper")), ("OR", ("TERM", "date"), ("TERM", "book")))`, and it evaluates to documents 3 and 4.

The tokens are `NOT`, `paper`, `AND`, `(`, `date`, `OR`, `book`, `)`. The calls run as follows.

1. `expr` calls `term`, which calls `factor`. The next token is `NOT`, so `factor` consumes it and calls `factor` again, which reads `paper`. The outer `factor` returns `("NOT", ("TERM", "paper"))`. The NOT has taken exactly one factor, the word after it, which is why it binds tightest.
2. Back in `term`, the next token is `AND`, so `term` consumes it and calls `factor` for the right operand. The next token is `(`, so `factor` consumes it and calls `expr` for the contents.
3. That inner `expr` calls `term`, which reads `date` and returns, because the next token is `OR`, which `term` does not handle. The inner `expr` consumes `OR`, calls `term` again for `book`, and builds `("OR", ("TERM", "date"), ("TERM", "book"))`. The next token is `)`, so its loop ends.
4. `factor` consumes the `)` and returns the OR node. `term` builds the AND node from its two factors. No tokens remain, so `term` and then the outer `expr` return it.

Evaluation goes from the leaves up. `NOT paper` is the five documents less {1, 2}, which is {3, 4, 5}. `date OR book` is {2, 3} ∪ {3, 4} = {2, 3, 4}. Their intersection is {3, 4}.

The parentheses changed the tree. Without them, `NOT paper AND date OR book` parses as `((NOT paper) AND date) OR book`, which is {3} ∪ {3, 4} = {3, 4}, the same documents by coincidence of these postings. A NOT over a larger group shows a difference: `NOT (paper AND date) OR book` is the five documents less {2}, united with {3, 4}, which is 1, 3, 4 and 5.

**Problem 3.** The word *of* is on the stop list. Evaluate `date AND of AND book` and `date OR of` under three treatments of the removed word: as the empty set, as the set of all documents, and as the identity element of its operator.

*Solution.* Only the identity treatment gives the intended answer for both queries: document 3 for the first and documents 2 and 3 for the second.

| Treatment of *of* | `date AND of AND book` | `date OR of` |
|---|---|---|
| empty set | {2, 3} ∩ ∅ ∩ {3, 4} = none | {2, 3} ∪ ∅ = 2, 3 |
| all documents | {2, 3} ∩ {1, ..., 5} ∩ {3, 4} = 3 | {2, 3} ∪ {1, ..., 5} = 1, 2, 3, 4, 5 |
| identity of its operator | `date AND book` = 3 | `date` = 2, 3 |

The intended meaning of each query is the query without the uninformative word: `date AND book`, which is {2, 3} ∩ {3, 4} = {3}, and `date`, which is {2, 3}. The empty set is right under OR and wrong under AND, where it empties the result. The set of all documents is right under AND and wrong under OR, where it returns the whole collection. Each is the identity element of one operator only: $X \cap D = X$ for the whole collection $D$, and $X \cup \emptyset = X$. A treatment that is right for both must therefore look at the operator above the removed word, which is what removing the leaf and its operator from the tree does.

## A query means one tree, decided once

A Boolean query string does not carry its own meaning. Its meaning is the tree a parser builds from it, and that tree rests on choices: the precedence that makes `paper OR date AND book` return documents 1, 2 and 3 rather than 3, the identity that a removed word takes from its operator, and the guess a repairing parser makes about a broken query. Each choice is sound only if it is made once, in one place, and passed on in the tree, so that every later stage consumes it rather than making it again. Many of the failures on this page share that pattern, a decision made twice or in the wrong place, such as a query stemmed by two copies of the analysis, a stop word given one meaning by the index whatever operator stood above it, a parenthesis that the lexer took for grouping inside a written word.

[[boolean-query-optimization|Optimizing Boolean Queries]] takes the tree further: it regroups AND and OR, which associativity permits, so that the rarest postings lists are intersected first. [[postings-intersection|Intersecting Postings Lists]] gives the merges that evaluate each node on sorted lists, including AND NOT without a complement. [[boolean-search-in-practice|Boolean Search in Practice]] describes who writes Boolean queries and how Boolean search compares with ranking, and [[how-this-search-works|How This Search Works]] follows this site's query tree into the index that ranks its matches.

## References

- Dijkstra, E. W. (1961). *Algol 60 Translation: An Algol 60 Translator for the X1 and Making a Translator for Algol 60*. Report MR 34/61, Rekenafdeling, Stichting Mathematisch Centrum, Amsterdam. Scan of the typescript at ir.cwi.nl/pub/9251, which holds both papers, each paginated from 1; page numbers follow the second.
- Floyd, R. W. (1963). Syntactic analysis and operator precedence. *Journal of the ACM*, 10(3), 316–333. Cited from Pratt (1973).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §1.3 and §1.4, Exercise 1.11. Cambridge University Press. Online edition (2009); page numbers follow it.
- Pratt, V. R. (1973). Top down operator precedence. In *Proceedings of the 1st Annual ACM SIGACT-SIGPLAN Symposium on Principles of Programming Languages (POPL '73)*, pp. 41–51. Transcription at tdop.github.io; locations are its section numbers.
- Python Software Foundation. *The Python Language Reference*, §6.17, "Operator precedence"; *The Python Standard Library*, "Built-in Functions", `eval()`. Python 3.13 documentation, docs.python.org, accessed 20 December 2026.
- Wirth, N. (1996). *Compiler Construction*. Addison-Wesley. Revised edition (Zürich, May 2017), from the author's site; page numbers follow it.
