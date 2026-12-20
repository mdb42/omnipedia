"""p-norm (extended Boolean) scores for the boolean-search-in-practice article.

Salton, Fox, and Wu (1983): for weights w_i in [0, 1],
  OR  = (sum w_i^p / n)^(1/p)
  AND = 1 - (sum (1 - w_i)^p / n)^(1/p)
Run: python pnorm.py
"""
import math


def p_or(w, p):
    if math.isinf(p):
        return max(w)
    return (sum(x ** p for x in w) / len(w)) ** (1 / p)


def p_and(w, p):
    if math.isinf(p):
        return min(w)
    return 1 - (sum((1 - x) ** p for x in w) / len(w)) ** (1 / p)


DOCS = {'A': (1.0, 1.0), 'B': (0.8, 0.6), 'C': (1.0, 0.0), 'D': (0.5, 0.5), 'E': (0.3, 0.2)}

if __name__ == '__main__':
    print('== one term fully present, one absent: w = (1, 0)')
    for p in (1, 2, 5, 50, math.inf):
        print(f'  p={p}: AND {p_and((1, 0), p):.3f}  OR {p_or((1, 0), p):.3f}')
    print('== five documents, query t1 AND t2')
    ps = (1, 2, 5, math.inf)
    print('  doc  w1   w2   strict  ' + '  '.join(f'p={p}' for p in ps))
    for d, w in DOCS.items():
        strict = 'yes' if all(x > 0 for x in w) else 'no'
        print(f'  {d}   {w[0]:.1f}  {w[1]:.1f}  {strict:6s}  ' + '  '.join(f'{p_and(w, p):.3f}' for p in ps))
    for p in ps:
        order = sorted(DOCS, key=lambda d: (-round(p_and(DOCS[d], p), 9), d))
        print(f'  ranking at p={p}: {" > ".join(order)}')
    print('== same documents, query t1 OR t2')
    for d, w in DOCS.items():
        print(f'  {d}  ' + '  '.join(f'{p_or(w, p):.3f}' for p in ps))
    for p in ps:
        order = sorted(DOCS, key=lambda d: (-round(p_or(DOCS[d], p), 9), d))
        print(f'  ranking at p={p}: {" > ".join(order)}')
    print('\n== Reference pass (Nov 2026)')
    # numbers already in the article, pinned
    assert [round(p_and((1, 0), p), 3) for p in (1, 2, 5, 50)] == [0.5, 0.293, 0.129, 0.014]
    assert [round(p_or((1, 0), p), 3) for p in (1, 2, 5, 50)] == [0.5, 0.707, 0.871, 0.986]
    assert all(abs(p_and(DOCS['D'], p) - 0.5) < 1e-12 for p in (1, 2, 5, 50, 500))
    assert round(p_or(DOCS['C'], 5), 3) == 0.871 and round(p_or(DOCS['B'], 5), 3) == 0.727
    # truncation: which words a prefix matches
    words = ['employee', 'employer', 'employed', 'employees', 'employment', 'employ']
    assert [w for w in words if w.startswith('employe')] == ['employee', 'employer', 'employed', 'employees']
    assert all(w.startswith('employ') for w in words) and 'employment'[6] == 'm'
    # the AND table: every score at p = 1, 2, 5 and infinity
    and_table = {d: [round(p_and(w, p), 3) for p in ps] for d, w in DOCS.items()}
    assert and_table == {'A': [1.0, 1.0, 1.0, 1.0], 'B': [0.7, 0.684, 0.65, 0.6], 'C': [0.5, 0.293, 0.129, 0.0],
                         'D': [0.5, 0.5, 0.5, 0.5], 'E': [0.25, 0.248, 0.243, 0.2]}
    # fuzzy-set AND (the minimum) ties weights 0.6, 0.6 with 0.6, 1.0
    assert min(0.6, 0.6) == min(0.6, 1.0) == 0.6
    # C against E under t1 AND t2: C is above E at p = 2 and below it from about p = 2.4
    lo, hi = 2.0, 3.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if p_and(DOCS['C'], mid) > p_and(DOCS['E'], mid) else (lo, mid)
    print(f'  C falls below E at p = {lo:.2f}')
    assert round(lo, 2) == 2.44 and p_and(DOCS['C'], 2) > p_and(DOCS['E'], 2)
    assert all(p_and(DOCS['C'], p) < p_and(DOCS['E'], p) for p in (2.5, 3, 5, 10, 50))

    print('\n== Worked problems')
    # Problem 2: the five documents under t1 OR t2.
    table = {d: [round(p_or(w, p), 3) for p in ps] for d, w in DOCS.items()}
    for d, row in table.items():
        print(f'  {d}  ' + '  '.join(f'{v:.3f}' for v in row))
    assert table == {'A': [1.0, 1.0, 1.0, 1.0], 'B': [0.7, 0.707, 0.727, 0.8], 'C': [0.5, 0.707, 0.871, 1.0],
                     'D': [0.5, 0.5, 0.5, 0.5], 'E': [0.25, 0.255, 0.268, 0.3]}
    rank = lambda f, p: sorted(DOCS, key=lambda d: (-round(f(DOCS[d], p), 9), d))
    assert rank(p_or, 1) == ['A', 'B', 'C', 'D', 'E'] and rank(p_or, 5) == ['A', 'C', 'B', 'D', 'E']
    assert abs(p_or(DOCS['B'], 2) - p_or(DOCS['C'], 2)) < 1e-12        # both sqrt(0.5)
    assert rank(p_and, 1) == ['A', 'B', 'C', 'D', 'E'] and rank(p_and, 2) == ['A', 'B', 'D', 'C', 'E']
    assert rank(p_and, 5) == ['A', 'B', 'D', 'E', 'C']

    # Problem 3: query-term weights (Salton, Fox, and Wu 1983).
    def wp_or(w, a, p):
        return (sum((ai * wi) ** p for ai, wi in zip(a, w)) / sum(ai ** p for ai in a)) ** (1 / p)

    def wp_and(w, a, p):
        return 1 - (sum((ai * (1 - wi)) ** p for ai, wi in zip(a, w)) / sum(ai ** p for ai in a)) ** (1 / p)

    for d, w in DOCS.items():
        assert abs(wp_and(w, (1, 1), 2) - p_and(w, 2)) < 1e-12 and abs(wp_or(w, (3, 3), 5) - p_or(w, 5)) < 1e-12
    c21, c12 = wp_and(DOCS['C'], (2, 1), 2), wp_and(DOCS['C'], (1, 2), 2)
    print(f'  C under t1 AND t2, p = 2: weights (2, 1) {c21:.3f}; (1, 1) {p_and(DOCS["C"], 2):.3f}; (1, 2) {c12:.3f}')
    assert (round(c21, 3), round(c12, 3)) == (0.553, 0.106)
    assert round(1 - (1 / 5) ** 0.5, 3) == 0.553 and round(1 - (4 / 5) ** 0.5, 3) == 0.106

    # Problem 1: truncation and the forms of "disclose"; and what nurse! adds
    forms = ['disclose', 'discloses', 'disclosed', 'disclosing', 'disclosure', 'disclosures']
    assert [w for w in forms if w.startswith('disclose')] == ['disclose', 'discloses', 'disclosed']
    assert [w for w in forms if w.startswith('disclos')] == forms and 'disclosing'[7] == 'i'
    nurse = ['nurse', 'nurses', 'nursed', 'nursery', 'nursing']
    assert [w for w in nurse if w.startswith('nurse')] == ['nurse', 'nurses', 'nursed', 'nursery']

    # Problem 4: required, prohibited and optional clauses on five documents.
    post = {'paper': {1, 2}, 'date': {2, 3}, 'book': {3, 4}}
    assert post['date'] - post['book'] == {2} and post['paper'] & {2} == {2}
    assert post['date'] - post['paper'] == {3} and post['book'] & {3} == {3}
    assert post['paper'] | post['book'] == {1, 2, 3, 4}
