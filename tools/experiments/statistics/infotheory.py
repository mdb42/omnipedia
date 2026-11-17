"""Entropy, cross-entropy, Kullback-Leibler divergence and mutual information for the
Information Theory unit (library collection `statistics`), with the unit's two datasets.

Not run on its own: the article scripts in this folder import it. Standard library only
(the Reuters loader needs NLTK and the experiment module ../reuters/reuters_nb.py).
Runs under the system Python (3.13) and the repository environment (3.11) with the same output:
every sum over floats is math.fsum over terms in a fixed (sorted) order.

Functions take counts (integers) or probabilities; a distribution is a dict {outcome: weight}
or a sequence of weights, and weights are normalized by their exact integer total where they
are integers. `base` is 2 for bits and math.e for nats.

    entropy(w, base)                 H(p) = -sum p log p                (0 log 0 = 0)
    cross_entropy(w, q, base)        H(p, q) = -sum p log q             (inf if q = 0 where p > 0)
    kl(w, q, base)                   D(p || q) = sum p log(p / q)       (inf likewise)
    joint_entropies(table, base)     H(X), H(Y), H(X, Y), H(Y | X), H(X | Y), I(X; Y) of a table {(x, y): count}
    mutual_information(table, base)  I(X; Y) summed cell by cell as sum p(x,y) log[p(x,y) / (p(x) p(y))]
    marginal(table, axis)            marginal counts of a table

Data
    shakespeare()        the Tiny Shakespeare text (1,115,394 characters), loaded by
                         ../gpt/dataset_stats.py: load() (cached in the system temporary directory),
                         checked by SHA-256
    reuters_train()      (train_ids, tokens, labels) of Reuters-21578 (ModApte split through NLTK), with
                         the text processing of ../reuters/reuters_nb.py. NLTK_DATA_DIR names the
                         directory holding corpora/reuters.zip; default <system temp>/nltk_data
"""
import hashlib
import math
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHAKESPEARE_SHA256 = '86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed'


def _items(w):
    """(key, weight) pairs in a fixed order, zero weights dropped."""
    if isinstance(w, dict):
        return [(k, w[k]) for k in sorted(w, key=repr) if w[k]]
    return [(i, v) for i, v in enumerate(w) if v]


def _total(vals):
    return sum(vals) if all(isinstance(v, int) for v in vals) else math.fsum(vals)


def entropy(w, base=2.0):
    items = _items(w)
    n = _total([v for _, v in items])
    return -math.fsum(v / n * math.log(v / n) for _, v in items) / math.log(base) + 0.0     # + 0.0: no negative zero


def cross_entropy(w, q, base=2.0):
    """H(p, q) with p from the weights w and q a dict or sequence of weights on the same keys."""
    items = _items(w)
    n = _total([v for _, v in items])
    qitems = dict(_items(q))
    nq = _total(list(qitems.values()))
    if any(k not in qitems for k, _ in items):
        return math.inf
    return -math.fsum(v / n * math.log(qitems[k] / nq) for k, v in items) / math.log(base)


def kl(w, q, base=2.0):
    """D(p || q), summed term by term (not as a difference of two entropies)."""
    items = _items(w)
    n = _total([v for _, v in items])
    qitems = dict(_items(q))
    nq = _total(list(qitems.values()))
    if any(k not in qitems for k, _ in items):
        return math.inf
    return math.fsum(v / n * math.log((v / n) / (qitems[k] / nq)) for k, v in items) / math.log(base)


def marginal(table, axis):
    m = Counter()
    for key, v in table.items():
        m[key[axis]] += v
    return dict(m)


def mutual_information(table, base=2.0):
    """I(X; Y) of a table {(x, y): count or probability}, as the divergence of the joint
    distribution from the product of its marginals."""
    items = _items(table)
    n = _total([v for _, v in items])
    mx, my = marginal(table, 0), marginal(table, 1)
    return math.fsum(v / n * math.log(v * n / (mx[k[0]] * my[k[1]])) for k, v in items) / math.log(base)


def joint_entropies(table, base=2.0):
    """dict with HX, HY, HXY, HY_X (= H(Y | X), averaged over x), HX_Y and I, each computed from its
    own definition so that the identities between them are checks, not tautologies."""
    items = _items(table)
    n = _total([v for _, v in items])
    mx, my = marginal(table, 0), marginal(table, 1)
    lb = math.log(base)
    return {
        'HX': entropy(mx, base), 'HY': entropy(my, base), 'HXY': entropy(table, base),
        'HY_X': -math.fsum(v / n * math.log(v / mx[k[0]]) for k, v in items) / lb,
        'HX_Y': -math.fsum(v / n * math.log(v / my[k[1]]) for k, v in items) / lb,
        'I': mutual_information(table, base),
    }


def shakespeare():
    sys.path.insert(0, str(HERE.parent / 'gpt'))
    from dataset_stats import load
    text = load()
    got = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if got != SHAKESPEARE_SHA256:
        raise RuntimeError(f'tiny-shakespeare: SHA-256 {got} does not match {SHAKESPEARE_SHA256}')
    return text


def reuters_train():
    os.environ.setdefault('NLTK_DATA_DIR', str(Path(tempfile.gettempdir()) / 'nltk_data'))
    sys.path.insert(0, str(HERE.parent / 'reuters'))
    import reuters_nb as rn
    return rn.train_ids, rn.tokens, rn.labels


def half_up(x, places):
    """Format a float to `places` decimals. The float is formatted from its exact decimal expansion
    (decimal.Decimal(x)), rounding half up, so the result does not depend on the platform's printf."""
    from decimal import ROUND_HALF_UP, Decimal
    q = Decimal(1).scaleb(-places)
    return f'{Decimal(x).quantize(q, rounding=ROUND_HALF_UP):,}'


class Page:
    """chk(value, shown): assert that value rounds to the string shown and that the page shows it."""

    def __init__(self, slug):
        path = HERE.parents[2] / 'app' / 'content' / 'library' / f'{slug}.md'
        self.text = path.read_text(encoding='utf-8') if path.exists() else None
        self.missing = []

    def chk(self, value, shown):
        places = len(shown.split('.')[1]) if '.' in shown else 0
        got = half_up(value, places)
        assert got == shown, (got, shown)
        # a thousands separator inside math is written {,} on the page
        if self.text is not None and shown not in self.text and shown.replace(',', '{,}') not in self.text:
            self.missing.append(shown)

    def done(self):
        if self.text is None:
            print('page not found: numbers asserted, presence on the page not checked')
        else:
            assert not self.missing, f'not on the page: {self.missing}'
            print('every asserted number appears on the page')
