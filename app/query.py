"""Query language for the site search.

Two modes, chosen by the query itself:

Free text (the default), in the style of web search engines:
    bm25 okapi            ranked by BM25F; any word may match
    "inverted index"      a quoted phrase, which every result must contain
    +stemmer              a word every result must contain
    -bm25f  -"k-means"    words or phrases no result may contain
    title:pagerank        a word that must appear in the title (also summary:, heading:, body:)
    crawl*                any word starting with "crawl"

Boolean, used when the query contains AND, OR, or NOT (in capitals) or parentheses:
    (stemming OR lemmatization) AND NOT porter
Precedence, tightest first, is NOT, then AND, then OR; adjacent terms are
joined by AND. The parser is a recursive-descent parser for

    or_expr  := and_expr ("OR" and_expr)*
    and_expr := not_expr (["AND"] not_expr)*
    not_expr := "NOT" not_expr | primary
    primary  := "(" or_expr ")" | atom

and it never fails: a missing ")" is supplied, a stray ")" or a dangling
operator is dropped, and each repair is reported in `notes`.

The parser produces a tree of tuples:
    ('term', surface_word, field)      ('phrase', [surface_words], field)
    ('prefix', surface_prefix, field)  ('not', node)
    ('and', [nodes])  ('or', [nodes])  ('free', should, must, must_not)
Words are left unanalyzed here; the index stems them when it evaluates the tree.
"""
import re

FIELD_NAMES = {'title': 'title', 'intitle': 'title', 'summary': 'summary',
               'heading': 'headings', 'headings': 'headings', 'body': 'body', 'text': 'body'}
OPERATORS = {'AND', 'OR', 'NOT'}

_LEXEME = re.compile(r'''
    (?P<paren>[()])
  | (?P<atom>[+-]?(?:[A-Za-z]+:)?"[^"]*"?)
  | (?P<word>[^\s()"]+)
''', re.X)
_WORDS = re.compile(r'[^\W_]+')


def lex(query):
    """Split a query into ('(' | ')' | 'OP' | 'ATOM', text) pairs."""
    out = []
    for m in _LEXEME.finditer(query):
        text = m.group(0)
        if m.group('paren'):
            out.append((text, text))
        elif text in OPERATORS:
            out.append(('OP', text))
        elif text in ('&&', '||'):
            out.append(('OP', 'AND' if text == '&&' else 'OR'))
        else:
            out.append(('ATOM', text))
    return out


def parse_atom(text):
    """One atom to (sign, node). sign is '+', '-', or ''. Returns node None
    for an atom with no words in it, such as a lone '-'."""
    sign = ''
    if text[:1] in '+-' and len(text) > 1:
        sign, text = text[0], text[1:]
    field = None
    m = re.match(r'([A-Za-z]+):(.+)', text)
    if m and m.group(1).lower() in FIELD_NAMES:
        field, text = FIELD_NAMES[m.group(1).lower()], m.group(2)
    if text.startswith('"'):
        words = _WORDS.findall(text.strip('"'))
        if not words:
            return sign, None
        return sign, ('phrase', words, field) if len(words) > 1 else ('term', words[0], field)
    if text.endswith('*') and len(_WORDS.findall(text)) == 1:
        word = _WORDS.findall(text)[0]
        if len(word) >= 2:
            return sign, ('prefix', word, field)
    words = _WORDS.findall(text)
    if not words:
        return sign, None
    if len(words) == 1:
        return sign, ('term', words[0], field)
    # k-means, tf-idf, robots.txt: one written word, several tokens
    return sign, ('phrase', words, field)


def is_boolean(lexemes):
    return any(kind in ('OP', '(', ')') for kind, _ in lexemes)


def parse(query):
    """Parse a query string into (tree, notes)."""
    lexemes = lex(query)
    if is_boolean(lexemes):
        return _BooleanParser(lexemes).parse()
    return _parse_free(lexemes), []


def _parse_free(lexemes):
    should, must, must_not = [], [], []
    for _, text in lexemes:
        sign, node = parse_atom(text)
        if node is None:
            continue
        quoted = re.sub(r'^[+-]?(?:[A-Za-z]+:)?', '', text).startswith('"')
        field = node[2]
        if sign == '-':
            must_not.append(node)
        elif sign == '+' or quoted or field:
            # explicit requirements, quoted phrases, and field-restricted atoms
            must.append(node)
        elif node[0] == 'phrase':
            # an unquoted hyphenated word ranks by its parts
            should.extend(('term', w, None) for w in node[1])
        else:
            should.append(node)
    return ('free', should, must, must_not)


class _BooleanParser:
    def __init__(self, lexemes):
        self.toks = lexemes
        self.i = 0
        self.notes = []

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def parse(self):
        node = self.or_expr()
        while self.i < len(self.toks):          # leftovers: stray ')' etc.
            kind, text = self.take()
            self.notes.append(f'ignored unmatched "{text}"')
            if kind not in (')', 'OP'):
                self.i -= 1
                more = self.or_expr()
                if more is not None:
                    node = more if node is None else ('and', [node, more])
        return node, self.notes

    def or_expr(self):
        parts = [self.and_expr()]
        while self.peek() == ('OP', 'OR'):
            self.take()
            parts.append(self.and_expr())
        parts = [p for p in parts if p is not None]
        if not parts:
            return None
        return parts[0] if len(parts) == 1 else ('or', parts)

    def and_expr(self):
        parts = [self.not_expr()]
        while True:
            kind, text = self.peek()
            if (kind, text) == ('OP', 'AND'):
                self.take()
                parts.append(self.not_expr())
            elif kind in ('ATOM', '(') or (kind, text) == ('OP', 'NOT'):
                parts.append(self.not_expr())    # implicit AND
            else:
                break
        parts = [p for p in parts if p is not None]
        if not parts:
            return None
        return parts[0] if len(parts) == 1 else ('and', parts)

    def not_expr(self):
        if self.peek() == ('OP', 'NOT'):
            self.take()
            inner = self.not_expr()
            if inner is None:
                self.notes.append('ignored NOT with nothing after it')
                return None
            return ('not', inner)
        return self.primary()

    def primary(self):
        kind, text = self.peek()
        if kind == '(':
            self.take()
            node = self.or_expr()
            if self.peek()[0] == ')':
                self.take()
            else:
                self.notes.append('added a missing ")"')
            return node
        if kind == 'ATOM':
            self.take()
            sign, node = parse_atom(text)
            if node is not None and sign == '-':
                node = ('not', node)
            return node
        if kind == 'OP':                         # AND/OR where a term belongs
            self.take()
            self.notes.append(f'ignored {text} with nothing before it')
            return self.primary()
        return None


def word_spans(query):
    """(start, end, word) for each searchable word in the raw query: not an
    operator, not a field name, not a prefix pattern."""
    spans = []
    for m in _WORDS.finditer(query):
        word = m.group(0)
        after = query[m.end():m.end() + 1]
        if word in OPERATORS or after == ':' and word.lower() in FIELD_NAMES or after == '*':
            continue
        spans.append((m.start(), m.end(), word))
    return spans
