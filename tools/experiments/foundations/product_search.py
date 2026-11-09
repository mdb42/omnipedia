"""Worked examples for /wiki/enterprise-personal-and-product-search.

1. Faceted product search on a twelve-item catalog: text matching for the query
   `running shoes`, facet counts before and after selecting values, with the
   usual rule that values within one facet are ORed and facets are ANDed, and that
   each facet's counts are computed with every selection except its own.
   The demo app/static/wiki/demos/facet-explorer.js uses the same catalog and rule.
2. Query relaxation for `red leather jacket size m` on a small jacket catalog.
3. Late binding of access control: how many candidates must be checked to fill a
   page of 10 readable results when each candidate is readable with probability a
   (negative binomial: mean 10/a; 95th percentile from scipy).

Run: python tools/experiments/foundations/product_search.py
"""
import re

from scipy.stats import nbinom

# id, title, brand, price (USD), rating, sizes in stock
CATALOG = [
    ('P1', 'Brooks Ghost 15 running shoe', 'Brooks', 140, 4.6, (9, 10, 11)),
    ('P2', 'Brooks Adrenaline GTS running shoe', 'Brooks', 140, 4.5, (10, 11)),
    ('P3', 'Brooks trail running shoe Cascadia', 'Brooks', 130, 4.2, (9,)),
    ('P4', 'Asics Gel-Kayano running shoe', 'Asics', 160, 4.7, (9, 10)),
    ('P5', 'Asics Novablast running shoe', 'Asics', 140, 4.4, (11,)),
    ('P6', 'Asics running socks, 3 pack', 'Asics', 20, 4.3, (9, 10, 11)),
    ('P7', 'Saucony Ride running shoe', 'Saucony', 140, 4.5, (10,)),
    ('P8', 'Saucony Kinvara lightweight running shoe', 'Saucony', 120, 4.1, (9, 10, 11)),
    ('P9', 'Saucony Peregrine trail shoe', 'Saucony', 135, 4.4, (10, 11)),
    ('P10', 'Nike Pegasus running shoe', 'Nike', 130, 4.3, (9, 10, 11)),
    ('P11', 'Nike Vaporfly racing shoe for running', 'Nike', 250, 4.6, (10,)),
    ('P12', 'Nike basketball shoe', 'Nike', 120, 4.4, (10, 11)),
]


def price_band(p):
    return 'under 125' if p < 125 else '125 to 149' if p < 150 else '150 and up'


def values(item, facet):
    _, _, brand, price, rating, sizes = item
    if facet == 'brand':
        return {brand}
    if facet == 'size':
        return {str(s) for s in sizes}
    if facet == 'price':
        return {price_band(price)}
    if facet == 'rating':
        return {'4.5 and up'} if rating >= 4.5 else set()
    raise KeyError(facet)


FACETS = ('brand', 'size', 'price', 'rating')


def stem(w):
    return w[:-1] if w.endswith('s') and not w.endswith('ss') else w


def text_match(item, query):
    words = {stem(w) for w in re.findall(r'[a-z0-9]+', item[1].lower())}
    return all(stem(q) in words for q in query.split())


def passes(item, selected, skip=None):
    """selected: {facet: set of values}. OR within a facet, AND across facets."""
    for f, chosen in selected.items():
        if f == skip or not chosen:
            continue
        if not (values(item, f) & chosen):
            return False
    return True


def facet_counts(items, selected):
    out = {}
    for f in FACETS:
        counts = {}
        for it in items:
            if passes(it, selected, skip=f):
                for v in values(it, f):
                    counts[v] = counts.get(v, 0) + 1
        out[f] = dict(sorted(counts.items()))
    return out


def show(title, items, selected):
    hits = [it[0] for it in items if passes(it, selected)]
    print(f'\n{title}: {len(hits)} results {hits}')
    for f, c in facet_counts(items, selected).items():
        print(f'  {f}: {c}')
    return hits


# ---- query relaxation -------------------------------------------------
JACKETS = [
    ('J1', 'jacket', 'leather', 'burgundy', 'M'),
    ('J2', 'jacket', 'leather', 'red', 'L'),
    ('J3', 'jacket', 'leather', 'black', 'M'),
    ('J4', 'jacket', 'suede', 'red', 'M'),
    ('J5', 'jacket', 'denim', 'red', 'M'),
    ('J6', 'coat', 'leather', 'red', 'M'),
]
SIMILAR_COLORS = {'red': {'red', 'burgundy'}}


def relax():
    want = dict(kind='jacket', material='leather', color='red', size='M')
    keys = ['kind', 'material', 'color', 'size']

    def ok(j, dropped=(), widen_color=False):
        rec = dict(zip(['id'] + keys, j))
        for k in keys:
            if k in dropped:
                continue
            if k == 'color' and widen_color:
                if rec['color'] not in SIMILAR_COLORS['red']:
                    return False
            elif rec[k] != want[k]:
                return False
        return True

    print('\nrelaxation of red leather jacket size M')
    print('  exact:', [j[0] for j in JACKETS if ok(j)])
    print('  widen color to similar shades:', [j[0] for j in JACKETS if ok(j, widen_color=True)])
    for k in keys:
        print(f'  drop {k}:', [j[0] for j in JACKETS if ok(j, dropped=(k,))])


def late_binding():
    print('\nlate binding: candidates checked to fill 10 readable results')
    for a in (0.9, 0.5, 0.2, 0.05):
        # nbinom counts failures before the 10th success; candidates = failures + 10
        mean = 10 / a
        p95 = nbinom.ppf(0.95, 10, a) + 10
        print(f'  readable fraction {a:.2f}: mean {mean:.0f}, 95th percentile {p95:.0f}')


if __name__ == '__main__':
    matches = [it for it in CATALOG if text_match(it, 'running shoes')]
    print('text matches for "running shoes":', [it[0] for it in matches])
    print('non-matches:', [it[0] for it in CATALOG if it not in matches])
    show('no selection', matches, {})
    show('brand = Brooks', matches, {'brand': {'Brooks'}})
    show('brand = Brooks or Saucony', matches, {'brand': {'Brooks', 'Saucony'}})
    show('brand = Brooks or Saucony, size 10', matches, {'brand': {'Brooks', 'Saucony'}, 'size': {'10'}})
    # the naive alternative: counts computed over the current results only
    hits = [it for it in matches if passes(it, {'brand': {'Brooks'}})]
    naive = {}
    for it in hits:
        for v in values(it, 'brand'):
            naive[v] = naive.get(v, 0) + 1
    print('\nnaive brand counts after selecting Brooks (counted over results):', naive)
    relax()
    late_binding()
