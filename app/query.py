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

Parentheses group only when they stand apart from a word: "(a OR b)" groups,
but "(1+1)-ES", "(μ,λ)-ES" and "f(x)" are single written words, searched as
their parts. A sign written against the ")" of a group that holds an operator,
as in "(a OR b)-c", applies to the next word: (a OR b) AND NOT c. A possessive
"'s" is dropped, so "Porter's" searches for "Porter", as the index does. Greek letters are searched by name (μ as "mu"), matching the
names the index gives Greek letters in the articles' mathematics.

The parser produces a tree of tuples:
    ('term', surface_word, field)      ('phrase', [surface_words], field)
    ('prefix', surface_prefix, field)  ('not', node)
    ('and', [nodes])  ('or', [nodes])  ('free', should, must, must_not)
Words are left unanalyzed here; the index stems them when it evaluates the tree.
"""
import re
import unicodedata

FIELD_NAMES = {'title': 'title', 'intitle': 'title', 'summary': 'summary',
               'heading': 'headings', 'headings': 'headings', 'body': 'body', 'text': 'body'}
OPERATORS = {'AND', 'OR', 'NOT'}

_LEXEME = re.compile(r'''
    (?P<atom>[+-]?(?:[A-Za-z]+:)?"[^"]*"?)
  | (?P<chunk>[^\s"]+)
''', re.X)
_WORDS = re.compile(r'[0-9]+(?:\.[0-9]+)+|[^\W_]+')     # a decimal (4.5) is one word, as in app/search.py
MAX_DEPTH = 16          # deeper parentheses are ignored (with a note)
# An operator written against a parenthesis, as in (a)OR(b) or x)AND y.
_OP_AT_PAREN = re.compile(r'(?:(?<=\))|^)(AND|OR|NOT|&&|\|\|)(?=\(|$)')

# Greek letters by name (capitals are matched too).
GREEK = {'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta', 'ε': 'epsilon', 'ϵ': 'epsilon',
         'ζ': 'zeta', 'η': 'eta', 'θ': 'theta', 'ϑ': 'theta', 'ι': 'iota', 'κ': 'kappa',
         'λ': 'lambda', 'μ': 'mu', 'ν': 'nu', 'ξ': 'xi', 'ο': 'omicron', 'π': 'pi', 'ρ': 'rho',
         'σ': 'sigma', 'ς': 'sigma', 'τ': 'tau', 'υ': 'upsilon', 'φ': 'phi', 'ϕ': 'phi',
         'χ': 'chi', 'ψ': 'psi', 'ω': 'omega'}
_GREEK_CHAR = re.compile('[µͰ-Ͽἀ-῿]')   # with accented forms and µ


def _greek_name(m):
    base = unicodedata.normalize('NFKD', m.group(0))[:1].lower()    # ά -> α, µ -> μ, Σ -> σ
    return ' ' + GREEK[base] + ' ' if base in GREEK else m.group(0)


def greek_names(text):
    """Replace each Greek letter with its name, as a separate word."""
    return _GREEK_CHAR.sub(_greek_name, text)


# A possessive "'s" (or "’s") at the end of a word; dropped from page text and
# queries alike, so "Porter's" is the word "Porter" and not "Porter" plus "s".
_POSSESSIVE = re.compile(r"(?<=[^\W_])['’][sS](?![^\W_])")


def strip_possessive(text):
    return _POSSESSIVE.sub('', text)


def words(text):
    """The searchable words of a piece of query text, Greek letters named."""
    return _WORDS.findall(greek_names(strip_possessive(text)))


def _balanced(text):
    depth = 0
    for c in text:
        depth += (c == '(') - (c == ')')
        if depth < 0:
            return False
    return depth == 0


def _split_parens(chunk):
    """Leading "(" and trailing ")" of a whitespace-separated chunk are
    grouping parentheses only if what they enclose is balanced; otherwise the
    parentheses belong to the word, as in (1+1)-ES or f(x)."""
    if set(chunk) <= set('()'):
        return list(chunk)
    tail = re.search(r'\)([^\w()*]+)$', chunk)        # "(a OR b)," : punctuation after ")"
    if tail:
        return _split_parens(chunk[:tail.start(1)]) + [tail.group(1)]
    lead = len(chunk) - len(chunk.lstrip('('))
    trail = len(chunk) - len(chunk.rstrip(')'))
    for r in range(trail, -1, -1):
        for l in range(lead, -1, -1):
            inner = chunk[l:len(chunk) - r]
            if inner and _balanced(inner):
                return ['('] * l + [inner] + [')'] * r
    return [chunk]


_OPERATOR_WORD = re.compile(r'(?<!\S)(?:AND|OR|NOT|&&|\|\|)(?!\S)|(?<=\))(?:AND|OR|NOT)(?=\()')


def _space_group_signs(query):
    """Put a space between a group's ")" and a sign written against it, as in
    "(a OR b)-c", when the group holds an operator. A group without one, such
    as the "(μ, λ)" of "(μ, λ)-ES", is left alone: it is part of a word."""
    stack, cuts, quoted = [], [], False
    for i, c in enumerate(query):
        if c == '"':
            quoted = not quoted
        elif quoted:
            continue
        elif c == '(':
            stack.append(i)
        elif c == ')' and stack:
            j = stack.pop()
            if query[i + 1:i + 2] in ('-', '+') and _OPERATOR_WORD.search(query[j + 1:i]):
                cuts.append(i + 1)
    for i in reversed(cuts):
        query = query[:i] + ' ' + query[i:]
    return query


def lex(query):
    """Split a query into ('(' | ')' | 'OP' | 'ATOM', text) pairs."""
    out = []
    query = _space_group_signs(query)
    for m in _LEXEME.finditer(query):
        text = m.group(0)
        if m.group('atom'):
            out.append(('ATOM', text))
            continue
        for part in _OP_AT_PAREN.split(text):     # (a)OR(b), x)AND NOT y
            if not part:
                continue
            pieces = _split_parens(part)
            if part[:2] in ('-(', '+(') and _split_parens(part[1:])[0] == '(':
                pieces = (['NOT'] if part[0] == '-' else []) + _split_parens(part[1:])  # -(a OR b)
            for piece in pieces:
                if piece in ('(', ')'):
                    out.append((piece, piece))
                elif piece in OPERATORS:
                    out.append(('OP', piece))
                elif piece in ('&&', '||'):
                    out.append(('OP', 'AND' if piece == '&&' else 'OR'))
                else:
                    out.append(('ATOM', piece))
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
        ws = words(text.strip('"'))
        if not ws:
            return sign, None
        return sign, ('phrase', ws, field) if len(ws) > 1 else ('term', ws[0], field)
    if text.endswith('*') and len(words(text)) == 1:
        word = words(text)[0]
        if len(word) >= 2:
            return sign, ('prefix', word, field)
    ws = words(text)
    if not ws:
        return sign, None
    if len(ws) == 1:
        return sign, ('term', ws[0], field)
    # k-means, tf-idf, robots.txt, (1+1)-ES: one written word, several tokens
    return sign, ('phrase', ws, field)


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
        self.depth = 0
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
            nxt = self.and_expr()
            if nxt is None:
                self.notes.append('ignored OR with nothing after it')
            parts.append(nxt)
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
                nxt = self.not_expr()
                if nxt is None and self.peek()[1] not in ('AND', 'OR'):
                    self.notes.append('ignored AND with nothing after it')
                parts.append(nxt)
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
            if self.depth >= MAX_DEPTH:
                if 'ignored parentheses nested too deeply' not in self.notes:
                    self.notes.append('ignored parentheses nested too deeply')
                while self.peek()[0] == '(':       # iteratively, so no query is too deep
                    self.take()
                return self.not_expr()
            self.depth += 1
            node = self.or_expr()
            self.depth -= 1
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
            return self.not_expr()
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
        if _POSSESSIVE.match(query, m.start() - 1) and word in ('s', 'S'):
            continue
        spans.append((m.start(), m.end(), word))
    return spans
