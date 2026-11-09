"""Numbers for the probability-for-information-retrieval article.

1. The opening example as natural frequencies (10,000 documents), Bayes' rule and odds form.
2. Log odds evidence accumulation for one and two terms.
3. Smoothing: maximum likelihood, add-1/2 and add-1 estimates from small samples, and the log
   odds each implies.
4. Conditional independence on Cranfield: how often panel and flutter occur together, against
   what independence predicts, in the whole collection and among the documents judged
   nonrelevant to query 185. (Needs ir_datasets and nltk; parts 1 to 3 do not.)

Run from this directory: python probability_primer.py
"""
import math

prior, p1, p0 = 0.01, 0.8, 0.05
n = 10000
rel = n * prior
print('1. Natural frequencies for', n, 'documents')
print(f'   relevant {rel:.0f}: with term {rel * p1:.0f}, without {rel * (1 - p1):.0f}')
print(f'   nonrelevant {n - rel:.0f}: with term {(n - rel) * p0:.0f}, without {(n - rel) * (1 - p0):.0f}')
post = rel * p1 / (rel * p1 + (n - rel) * p0)
print(f'   P(R | term) = {rel * p1:.0f} / {rel * p1 + (n - rel) * p0:.0f} = {post:.4f}')
po = prior / (1 - prior)
print(f'   prior odds {po:.5f}, LR {p1 / p0:.1f}, posterior odds {po * p1 / p0:.4f} -> prob {po * 16 / (1 + po * 16):.4f}')
print(f'   absent term: LR {(1 - p1) / (1 - p0):.4f}, posterior prob {po * (1 - p1) / (1 - p0) / (1 + po * (1 - p1) / (1 - p0)):.5f}')

print('\n2. Log odds (natural log)')
lo = math.log(po)
for name, lrs in (('term 1', [16]), ('terms 1 and 2', [16, 6])):
    s = lo + sum(math.log(x) for x in lrs)
    print(f'   {name}: {lo:.4f} + ' + ' + '.join(f'{math.log(x):.4f}' for x in lrs) + f' = {s:.4f}; odds {math.exp(s):.4f}; prob {math.exp(s) / (1 + math.exp(s)):.4f}')
for p in (0.001, 0.01, 0.1, 0.5):
    o = p / (1 - p) * 96
    print(f'   prior {p}: posterior with LR 96 = {o / (1 + o):.4f}; with LR 16 = {p / (1 - p) * 16 / (1 + p / (1 - p) * 16):.4f}')

print('\n3. Smoothing, S = 4 relevant documents')
S = 4
print('   s   ML      add-1/2  add-1    log-odds ML  add-1/2  add-1')
for s in range(S + 1):
    est = [s / S, (s + .5) / (S + 1), (s + 1) / (S + 2)]
    lo_ = ['  inf' if e in (0, 1) else f'{math.log(e / (1 - e)):6.3f}' for e in est]
    lo_[0] = ('  -inf' if est[0] == 0 else '  +inf') if est[0] in (0, 1) else lo_[0]
    print(f'   {s}  ' + '  '.join(f'{e:.4f}' for e in est) + '   ' + '  '.join(f'{x:>7s}' for x in lo_))

print('\n3b. Add-alpha as a posterior mean under a Beta(alpha, alpha) prior, checked by numerical integration')
grid = [(i + .5) / 200000 for i in range(200000)]
for alpha, s, S_ in ((0.5, 1, 4), (1.0, 1, 4), (0.5, 9, 9)):
    w = [p ** (s + alpha - 1) * (1 - p) ** (S_ - s + alpha - 1) for p in grid]
    mean_ = sum(p * x for p, x in zip(grid, w)) / sum(w)
    print(f'   alpha {alpha}, s {s} of {S_}: integral {mean_:.4f}, formula (s + a)/(S + 2a) = {(s + alpha) / (S_ + 2 * alpha):.4f}')

print('\n3c. Conditional independence does not imply independence')
q1, q0 = 0.6, 0.1      # second term: P(present | R = 1), P(present | R = 0)
both = prior * p1 * q1 + (1 - prior) * p0 * q0
pt1 = prior * p1 + (1 - prior) * p0
pt2 = prior * q1 + (1 - prior) * q0
print(f'   P(t1) {pt1:.4f}, P(t2) {pt2:.4f}, product {pt1 * pt2:.6f}; P(t1, t2) {both:.6f}; ratio {both / (pt1 * pt2):.2f}')

try:
    from cranexp import N, postings, qrels
except Exception as e:  # noqa: BLE001
    print('\n4. skipped:', e)
else:
    a, b = set(postings['panel']), set(postings['flutter'])
    both = len(a & b)
    print(f'\n4. N {N}; panel in {len(a)}, flutter in {len(b)}, both in {both}')
    print(f'   independence predicts {len(a) * len(b) / N:.2f} documents with both; ratio {both / (len(a) * len(b) / N):.1f}')
    print(f'   P(flutter) {len(b) / N:.4f}; P(flutter | panel) {both / len(a):.4f}')
    rel = {d for d, g in qrels['185'].items() if g > 0}
    nr = N - len(rel)
    an, bn = a - rel, b - rel
    bothn = len(an & bn)
    print(f'   nonrelevant to query 185 ({nr} docs): panel {len(an)}, flutter {len(bn)}, both {bothn}; '
          f'independence predicts {len(an) * len(bn) / nr:.2f}')
