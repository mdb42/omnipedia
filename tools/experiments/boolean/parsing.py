"""Traces for the parsing-boolean-queries article.

1. The article's recursive-descent parser, instrumented to print each rule call and the
   token it sees, for `paper OR date AND book`.
2. The site's own query parser (app/query.py) on example queries.

app/query.py and app/porter.py are loaded directly from their files (neither imports the
rest of the site), so any Python 3 runs this without Flask:
    python tools/experiments/boolean/parsing.py
"""
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def load_app_module(name):
    """app/<name>.py as a module, without importing the app package (which builds the site)."""
    spec = importlib.util.spec_from_file_location(f'app_{name}', ROOT / 'app' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

TOKEN = re.compile(r"\s*(\(|\)|AND\b|OR\b|NOT\b|[^\s()]+)")


def tokenize(query):
    return [m.group(1) for m in TOKEN.finditer(query)]


class TracingParser:
    """The article's parser, with a call log."""

    def __init__(self, tokens):
        self.tokens, self.pos, self.depth, self.log = tokens, 0, 0, []

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, expected=None):
        tok = self.peek()
        if tok is None or (expected and tok != expected):
            raise SyntaxError(f"expected {expected or 'a term'} at position {self.pos}, found {tok}")
        self.pos += 1
        return tok

    def enter(self, rule):
        self.log.append(('  ' * self.depth) + f'{rule}  (next token: {self.peek()})')
        self.depth += 1

    def leave(self, node):
        self.depth -= 1
        self.log.append(('  ' * self.depth) + f'-> {node}')
        return node

    def expr(self):
        self.enter('expr')
        node = self.term()
        while self.peek() == "OR":
            self.take("OR")
            node = ("OR", node, self.term())
        return self.leave(node)

    def term(self):
        self.enter('term')
        node = self.factor()
        while self.peek() == "AND":
            self.take("AND")
            node = ("AND", node, self.factor())
        return self.leave(node)

    def factor(self):
        self.enter('factor')
        if self.peek() == "NOT":
            self.take("NOT")
            return self.leave(("NOT", self.factor()))
        if self.peek() == "(":
            self.take("(")
            node = self.expr()
            self.take(")")
            return self.leave(node)
        return self.leave(("TERM", self.take()))


def evaluate(node, postings, all_docs):
    op = node[0]
    if op == "TERM":
        return postings.get(node[1], set())
    if op == "NOT":
        return all_docs - evaluate(node[1], postings, all_docs)
    left = evaluate(node[1], postings, all_docs)
    right = evaluate(node[2], postings, all_docs)
    return left & right if op == "AND" else left | right


if __name__ == '__main__':
    p = TracingParser(tokenize('paper OR date AND book'))
    tree = p.expr()
    print('\n'.join(p.log))
    print('tree:', tree)
    assert tree == ('OR', ('TERM', 'paper'), ('AND', ('TERM', 'date'), ('TERM', 'book')))
    postings = {'paper': {1, 2}, 'date': {2, 3}, 'book': {3, 4}}
    alld = {1, 2, 3, 4, 5}
    for q in ['paper OR date AND book', '(paper OR date) AND book', 'NOT paper AND book',
              'paper AND NOT (date OR book)', 'NOT a AND b OR c', 'NOT (paper OR date)',
              'NOT paper OR date']:
        t = TracingParser(tokenize(q)).expr()
        print(f'{q!r}: {t} -> {sorted(evaluate(t, postings, alld))}')

    # The page's evaluation table and the grammar section's example tree.
    def ev0(q):
        return sorted(evaluate(TracingParser(tokenize(q)).expr(), postings, alld))
    assert ev0('NOT paper AND book') == [3, 4] and ev0('paper AND NOT (date OR book)') == [1]
    assert TracingParser(tokenize('NOT a AND b OR c')).expr() == \
        ('OR', ('AND', ('NOT', ('TERM', 'a')), ('TERM', 'b')), ('TERM', 'c'))
    # Westlaw syntax (space = OR, tightest; & = AND): paper date & book is (paper OR date) AND book.
    assert ev0('(paper OR date) AND book') == [3]

    # The strict parser's errors (the article's parse(): expr, then no tokens may remain).
    def strict_error(q):
        p = TracingParser(tokenize(q))
        try:
            p.expr()
            if p.peek() is not None:
                raise SyntaxError(f"unexpected {p.peek()} at position {p.pos}")
        except SyntaxError as e:
            return str(e)
        return None
    print('\n== Strict parser errors')
    errors = {q: strict_error(q) for q in ['paper AND', '(paper OR date', 'paper date']}
    for q, e in errors.items():
        print(f'  {q!r}: {e}')
    assert errors == {'paper AND': 'expected a term at position 2, found None',
                      '(paper OR date': 'expected ) at position 4, found None',
                      'paper date': 'unexpected date at position 1'}

    # A removed word in a mixed query: date AND of OR book (analysis section).
    assert sorted((postings['date'] & set()) | postings['book']) == [3, 4]        # of as the empty set
    assert sorted(postings['date'] | postings['book']) == [2, 3, 4]               # intended: date OR book
    assert sorted((postings['date'] & alld) | postings['book']) == [2, 3, 4]      # of as all documents

    parse = load_app_module('query').parse
    print('\n== the site parser (app/query.py)')
    for q in ['paper OR date AND book', 'paper OR date book', 'NOT a AND b OR c',
              '(stemming OR lemmatization) AND NOT porter', '"inverted index" -bm25 OR title:pagerank',
              'crawl* AND NOT robots.txt', 'paper AND', '(paper OR date', 'a AND OR b',
              'paper date', '(1+1)-ES', 'f(x)', '-(a OR b)', '(a)OR(b)', '(a OR b), c',
              '(selection OR mutation)-ES', "Porter's AND stemmer"]:
        print(f'{q!r}\n    -> {parse(q)}')

    # The page's two tables of the site parser, written in the page's notation.
    def show(n):
        kind = n[0]
        if kind in ('and', 'or'):
            return f"{kind}[{', '.join(show(c) for c in n[1])}]"
        if kind == 'not':
            return f'not {show(n[1])}'
        word = ' '.join(n[1]) if kind == 'phrase' else n[1]
        word = f'phrase "{word}"' if kind == 'phrase' else f'prefix {word}' if kind == 'prefix' else word
        return f'{n[2]}:{word}' if n[2] else word
    trees = {'paper OR date AND book': 'or[paper, and[date, book]]',
             'paper OR date book': 'or[paper, and[date, book]]',
             'NOT a AND b OR c': 'or[and[not a, b], c]',
             '(stemming OR lemmatization) AND NOT porter': 'and[or[stemming, lemmatization], not porter]',
             '"inverted index" -bm25 OR title:pagerank':
                 'or[and[phrase "inverted index", not bm25], title:pagerank]',
             'crawl* AND NOT robots.txt': 'and[prefix crawl, not phrase "robots txt"]',
             '(selection OR mutation)-ES': 'and[or[selection, mutation], not ES]'}
    for q, want in trees.items():
        tree_q, notes = parse(q)
        assert show(tree_q) == want and notes == [], (q, show(tree_q), notes)
    repairs = {'(paper OR date': ('or[paper, date]', ['added a missing ")"']),
               'a AND OR b': ('and[a, b]', ['ignored OR with nothing before it']),
               'paper AND': ('paper', ['ignored AND with nothing after it'])}
    for q, (want, want_notes) in repairs.items():
        tree_q, notes = parse(q)
        assert (show(tree_q), notes) == (want, want_notes), (q, show(tree_q), notes)
    print('  site-parser tree and repair tables: ok')
    print('\n== Reference pass (Nov 2026)')
    from itertools import product
    stem = load_app_module('porter').stem
    # The Porter stemmer is not idempotent: a second pass changes some stems.
    for w in ('defense', 'purpose'):
        print(f'  {w} -> {stem(w)} -> {stem(stem(w))}')
    assert (stem('defense'), stem(stem('defense'))) == ('defens', 'defen')
    assert (stem('purpose'), stem(stem('purpose'))) == ('purpos', 'purpo')

    def ev(q):
        return sorted(evaluate(TracingParser(tokenize(q)).expr(), postings, alld))

    assert ev('NOT paper OR date') == [2, 3, 4, 5] and ev('NOT (paper OR date)') == [4, 5]
    assert ev('paper OR date AND book') == [1, 2, 3] and ev('(paper OR date) AND book') == [3]

    print('\n== Worked problems')
    # Problem 1: every AND/OR combination of a three-word query, left to right and by precedence.
    def left_to_right(words, ops):
        cur = postings[words[0]]
        for op, w in zip(ops, words[1:]):
            cur = cur & postings[w] if op == 'AND' else cur | postings[w]
        return sorted(cur)

    words = ['paper', 'date', 'book']
    table = {}
    for ops in product(['AND', 'OR'], repeat=2):
        q = ' '.join([words[0]] + [x for pair in zip(ops, words[1:]) for x in pair])
        table[ops] = (left_to_right(words, ops), ev(q))
        print(f'  {q:26s} left to right {table[ops][0]}  precedence {table[ops][1]}')
    assert table == {('AND', 'AND'): ([], []), ('AND', 'OR'): ([2, 3, 4], [2, 3, 4]),
                     ('OR', 'AND'): ([3], [1, 2, 3]), ('OR', 'OR'): ([1, 2, 3, 4], [1, 2, 3, 4])}
    # how many operator strings can be read differently: those with an OR somewhere before an AND
    for n_words in (2, 3, 4):
        strings = list(product('AO', repeat=n_words - 1))
        differ = [s for s in strings if any(s[i] == 'O' and 'A' in s[i + 1:] for i in range(len(s)))]
        print(f'  {n_words} words: {len(strings)} combinations, {len(differ)} with an OR before an AND')
        assert len(strings) == 2 ** (n_words - 1) and len(differ) == len(strings) - n_words
    assert 2 + 4 + 8 == 14

    # Problem 2: NOT paper AND (date OR book), traced.
    p2 = TracingParser(tokenize('NOT paper AND (date OR book)'))
    tree2 = p2.expr()
    print('\n'.join('  ' + line for line in p2.log))
    assert tree2 == ('AND', ('NOT', ('TERM', 'paper')), ('OR', ('TERM', 'date'), ('TERM', 'book')))
    assert sorted(alld - postings['paper']) == [3, 4, 5] and sorted(postings['date'] | postings['book']) == [2, 3, 4]
    assert ev('NOT paper AND (date OR book)') == [3, 4]
    assert ev('NOT paper AND date OR book') == [3, 4] and ev('NOT (paper AND date) OR book') == [1, 3, 4, 5]

    # Problem 3: a removed stop word as an empty set, as all documents, and as the operator's identity.
    assert sorted(postings['date'] & set() & postings['book']) == []
    assert sorted(postings['date'] & alld & postings['book']) == [3] == sorted(postings['date'] & postings['book'])
    assert sorted(postings['date'] | alld) == [1, 2, 3, 4, 5] and sorted(postings['date'] | set()) == [2, 3]
    print('  date AND of AND book: empty-set reading [], identity reading [3]; date OR of: all-documents reading '
          '[1, 2, 3, 4, 5], identity reading [2, 3]')
