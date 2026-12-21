"""Numbers for the probability-ranking-principle article.

1. The four-document example: expected relevant documents and expected 1/0 loss at every
   cutoff, for the sorted order and for every one of the 24 orderings.
2. The exchange step: swapping an adjacent pair changes expected precision at one cutoff only.
3. The stopping threshold for unequal costs.
4. The ambiguous-query example where the PRP is not optimal: three documents about one sense of
   a query (relevant to the 60 percent of users who mean it) and one about the other sense
   (40 percent). Expected relevant documents versus probability of at least one relevant
   document, for every ordering.

Needs no data: python prp_examples.py
"""
import itertools

P = {'d1': 0.2, 'd2': 0.9, 'd3': 0.5, 'd4': 0.6}

print('1. Expected relevant in the top k, and expected 1/0 loss of returning the top k')
sorted_order = sorted(P, key=lambda d: -P[d])
for name, order in (('sorted', sorted_order), ('as given', list(P))):
    er = [sum(P[d] for d in order[:k]) for k in range(1, 5)]
    total = sum(P.values())
    # loss: each returned nonrelevant document and each relevant document left out costs 1
    loss = [sum(1 - P[d] for d in order[:k]) + sum(P[d] for d in order[k:]) for k in range(1, 5)]
    print(f'  {name:9s} {order}: E[rel@k] {[round(x, 3) for x in er]}  P@k {[round(x / k, 3) for k, x in enumerate(er, 1)]}'
          f'  E[loss@k] {[round(x, 3) for x in loss]}')
    print(f'            total expected relevant {total:.2f}')
best = {k: max(sum(P[d] for d in o[:k]) for o in itertools.permutations(P)) for k in range(1, 5)}
print('  best achievable E[rel@k] over all 24 orderings:', {k: round(v, 3) for k, v in best.items()})
for k in range(0, 5):
    print(f'  returning top {k} of the sorted list: expected loss',
          round(sum(1 - P[d] for d in sorted_order[:k]) + sum(P[d] for d in sorted_order[k:]), 3))

print('\n2. Exchange: order (0.9, 0.5, 0.6, 0.2) versus sorted; E[rel@k] differ only at k = 2')
o = ['d2', 'd3', 'd4', 'd1']
print('  ', [round(sum(P[d] for d in o[:k]), 3) for k in range(1, 5)])

print('\n3. Threshold C0 / (C0 + C1):')
for r in (1, 9, 1 / 9):
    print(f'  C1 = {r:.3g} C0 -> retrieve when p > {1 / (1 + r):.3f}')

print('\n4. Ambiguous query: A1, A2, A3 relevant iff the user means sense A (prob 0.6); B iff sense B (0.4)')
sense = {'A1': 'A', 'A2': 'A', 'A3': 'A', 'B': 'B'}
pr = {'A': 0.6, 'B': 0.4}
div = {}
for order in itertools.permutations(sense):
    er = [sum(pr[sense[d]] for d in order[:k]) for k in range(1, 5)]
    one = [sum(pr[s] for s in pr if any(sense[d] == s for d in order[:k])) for k in range(1, 5)]
    div[' '.join(order)] = (er, one)
for name in ('A1 A2 A3 B', 'A1 B A2 A3'):
    er, one = div[name]
    print(f'  {name}: E[rel@k] {[round(x, 2) for x in er]}  P(at least one relevant in top k) {[round(x, 2) for x in one]}')
k = 2
print(f'  at k = 2, best E[rel] over orderings {max(v[0][1] for v in div.values()):.2f}; '
      f'best P(at least one) {max(v[1][1] for v in div.values()):.2f}')

print('\n== Reference pass (Nov 2026)')
def R(xs, n=2): return [round(x, n) for x in xs]
def loss(order, k, probs, c0=1.0, c1=1.0):
    return c0 * sum(1 - probs[d] for d in order[:k]) + c1 * sum(probs[d] for d in order[k:])

print('Theorem (1/0 loss): L(S) = k + T - 2 sum_S p, least for the top k; Bayes set = {p > 1/2}')
T = sum(P.values())
assert abs(2 + T - 2 * (0.9 + 0.6) - 1.2) < 1e-12
for k in range(5):   # over every subset of size k, the sorted top k has the least expected loss
    for S in itertools.combinations(P, k):
        L = sum(1 - P[d] for d in S) + sum(P[d] for d in P if d not in S)
        assert abs(L - (k + T - 2 * sum(P[d] for d in S))) < 1e-12
        assert L >= loss(sorted_order, k, P) - 1e-12
allsets = [S for k in range(5) for S in itertools.combinations(P, k)]
assert abs(min(sum(1 - P[d] for d in S) + sum(P[d] for d in P if d not in S) for S in allsets)
           - sum(min(p, 1 - p) for p in P.values())) < 1e-12
assert max(v[0][1] for v in div.values()) == 1.2 and max(v[1][1] for v in div.values()) == 1.0 and len(div) == 24

print('Worked problem 1')
Q = {'a': 0.7, 'b': 0.3, 'c': 0.45, 'd': 0.85, 'e': 0.1}
so = sorted(Q, key=lambda d: -Q[d])
er = [sum(Q[d] for d in so[:k]) for k in range(1, 6)]
assert R(er) == [0.85, 1.55, 2.0, 2.3, 2.4]
assert R([x / k for k, x in enumerate(er, 1)], 3) == [0.85, 0.775, 0.667, 0.575, 0.48]
assert R([loss(so, k, Q) for k in range(6)]) == [2.4, 1.7, 1.3, 1.4, 1.8, 2.6]
for k in range(1, 6):
    assert abs(er[k - 1] - max(sum(Q[d] for d in o[:k]) for o in itertools.permutations(Q))) < 1e-12
print('Worked problem 2')
assert R([loss(so, k, Q, 1, 3) for k in range(6)]) == [7.2, 4.8, 3.0, 2.2, 2.0, 2.6]
assert [d for d in so if Q[d] > 1 / 4] == so[:4] and [d for d in so if Q[d] > 3 / 4] == so[:1]
print('Worked problem 3')
sense3 = {'A1': 'A', 'A2': 'A', 'B': 'B', 'C': 'C'}
pr3 = {'A': 0.5, 'B': 0.3, 'C': 0.2}
def stats(order):
    er_ = [sum(pr3[sense3[d]] for d in order[:k]) for k in range(1, 5)]
    one_ = [sum(pr3[s] for s in pr3 if any(sense3[d] == s for d in order[:k])) for k in range(1, 5)]
    rr = sum(pr3[s] / min(i for i, d in enumerate(order, 1) if sense3[d] == s) for s in pr3)
    return er_, one_, rr
e1, o1, r1 = stats(('A1', 'A2', 'B', 'C'))
e2, o2, r2 = stats(('A1', 'B', 'C', 'A2'))
assert R(e1) == [0.5, 1.0, 1.3, 1.5] and R(e2) == [0.5, 0.8, 1.0, 1.5]
assert R(o1) == [0.5, 0.5, 0.8, 1.0] and R(o2) == [0.5, 0.8, 1.0, 1.0]
assert round(r1, 3) == 0.650 and round(r2, 3) == 0.717
allo = [stats(o) for o in itertools.permutations(sense3)]
assert len(allo) == 24 and abs(max(a[2] for a in allo) - r2) < 1e-12
assert not any(a[0][1] >= 1.0 - 1e-9 and a[1][1] >= 0.8 - 1e-9 for a in allo)

print('Numbers in the article body (rounded as the page prints them)')
er_sorted = [sum(P[d] for d in sorted_order[:k]) for k in range(1, 5)]
er_given = [sum(P[d] for d in list(P)[:k]) for k in range(1, 5)]
assert R(er_sorted) == [0.9, 1.5, 2.0, 2.2]
assert R([x / k for k, x in enumerate(er_sorted, 1)], 3) == [0.9, 0.75, 0.667, 0.55]
assert R([x / k for k, x in enumerate(er_given, 1)], 3) == [0.2, 0.55, 0.533, 0.55]
assert R([sum(P[d] for d in ['d2', 'd3', 'd4', 'd1'][:k]) for k in range(1, 5)]) == [0.9, 1.4, 2.0, 2.2]   # exchange check
assert R([loss(sorted_order, k, P) for k in range(5)]) == [2.2, 1.4, 1.2, 1.2, 1.8]
assert round(1 / (1 + 1), 3) == 0.5 and round(1 / (1 + 9), 3) == 0.1                 # thresholds
assert [d for d in sorted_order if P[d] > 0.1] == sorted_order                         # all four at C1 = 9 C0
er_prp, one_prp = div['A1 A2 A3 B']
er_div, one_div = div['A1 B A2 A3']
assert R(er_prp) == [0.6, 1.2, 1.8, 2.2] and R(one_prp) == [0.6, 0.6, 0.6, 1.0]
assert R(er_div) == [0.6, 1.0, 1.6, 2.2] and R(one_div) == [0.6, 1.0, 1.0, 1.0]
print('   all asserts passed')
