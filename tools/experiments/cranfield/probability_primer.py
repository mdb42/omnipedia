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

    print('\n== Reference pass (Nov 2026)')
    print('Worked problems, problem 4 (Cranfield counts)')
    assert (N, len(a), len(b), both) == (1400, 45, 56, 20)
    assert (len(rel), len(a & rel), len(b & rel), len(a & b & rel)) == (9, 9, 9, 9)
    assert (nr, len(an), len(bn), bothn) == (1391, 36, 47, 11)
    assert round(both / len(a), 3) == 0.444 and round(both / len(b), 3) == 0.357
    assert abs(both / len(a) * (len(a) / N) / (len(b) / N) - both / len(b)) < 1e-12
    true_odds = 9 / 11
    lr_a, lr_b = 1 / (len(an) / nr), 1 / (len(bn) / nr)
    naive = len(rel) / nr * lr_a * lr_b
    assert round(lr_a, 2) == 38.64 and round(lr_b, 2) == 29.60
    assert round(naive, 2) == 7.40 and round(naive / (1 + naive), 3) == 0.881
    assert round(true_odds, 3) == 0.818 and round(naive / true_odds, 2) == 9.04
    assert round(bothn / (len(an) * len(bn) / nr), 2) == 9.04
    print(f'   P(R | both) = 9/20 = {9 / 20}; naive odds {naive:.2f}, prob {naive / (1 + naive):.3f}; inflation {naive / true_odds:.2f}')

print('\n== Reference pass (Nov 2026)')
print('Mean of a Beta density: I(a+1, b) / I(a, b) = a / (a + b), by numerical integration')
def _I(a_, b_, n_=400000):
    return sum(((i + .5) / n_) ** (a_ - 1) * (1 - (i + .5) / n_) ** (b_ - 1) for i in range(n_)) / n_
for a_, b_ in ((1.5, 3.5), (2.0, 4.0), (3.0, 2.0)):
    assert abs(_I(a_ + 1, b_) / _I(a_, b_) - a_ / (a_ + b_)) < 1e-4
    assert abs(_I(a_, b_) - _I(a_ + 1, b_) - _I(a_, b_ + 1)) < 1e-9
# posterior means for s = 1 of S = 4 by integration: I(s + a + 1, S - s + a) / I(s + a, S - s + a)
assert round(_I(1 + .5 + 1, 3 + .5) / _I(1 + .5, 3 + .5), 3) == 0.300 and round(_I(1 + 1 + 1, 3 + 1) / _I(1 + 1, 3 + 1), 3) == 0.333
print('Example (absent term): posterior odds and probability')
assert round(po * 0.2 / 0.95, 5) == 0.00213 and round(po * 0.2 / 0.95 / (1 + po * 0.2 / 0.95), 4) == 0.0021
print('Worked problems 1 to 3')
for s_, S_ in ((0, 4), (1, 4), (3, 7), (9, 9)):   # the likelihood p^s (1-p)^(S-s) peaks at s/S
    best = max(range(1001), key=lambda i: (i / 1000) ** s_ * (1 - i / 1000) ** (S_ - s_))
    assert abs(best / 1000 - s_ / S_) <= 0.0005 + 1e-12, (s_, S_, best)
thr = (1 / 16) / (1 + 1 / 16)
assert abs(thr - 1 / 17) < 1e-15 and round(thr, 4) == 0.0588
assert abs(thr / (1 - thr) * 16 - 1) < 1e-12
lr3 = 16 * (0.4 / 0.9)
o3 = po * lr3
assert round(0.4 / 0.9, 4) == 0.4444 and round(o3, 5) == 0.07183 and round(o3 / (1 + o3), 4) == 0.0670
assert round(math.log(0.4 / 0.9), 4) == -0.8109 and round(math.log(o3), 3) == -2.633
print('   all asserts passed')

print('\n== Second-opinion pass (Nov 2026)')
# Independence does not imply conditional independence: two fair coins, A = first heads,
# B = second heads, C = the two agree.
from itertools import product
outcomes = list(product('HT', repeat=2))
P = lambda ev: sum(1 for o in outcomes if ev(o)) / 4
A_, B_, C_ = (lambda o: o[0] == 'H'), (lambda o: o[1] == 'H'), (lambda o: o[0] == o[1])
assert P(lambda o: A_(o) and B_(o)) == P(A_) * P(B_) == 0.25
pc = P(C_)
assert P(lambda o: A_(o) and B_(o) and C_(o)) / pc == 0.5
assert (P(lambda o: A_(o) and C_(o)) / pc) * (P(lambda o: B_(o) and C_(o)) / pc) == 0.25
# The add-1/2 weight with no judgments (S = s = 0) reduces to log((N - df + 1/2) / (df + 1/2)).
for N_, df_ in ((1400, 45), (1400, 56), (10, 3)):
    p_, u_ = 0.5 / 1, (df_ + 0.5) / (N_ + 1)
    w = math.log(p_ * (1 - u_) / (u_ * (1 - p_)))
    assert abs(w - math.log((N_ - df_ + 0.5) / (df_ + 0.5))) < 1e-12
# Problem 3: the absent second term multiplies the odds by 0.444
assert round(0.4 / 0.9, 3) == 0.444
print('   coin example and no-judgment RSJ weight checked; all asserts passed')
