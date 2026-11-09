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
