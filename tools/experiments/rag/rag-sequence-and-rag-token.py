"""Numbers for the library article `rag-sequence-and-rag-token` (The RAG Models).

Standard library only; runs under the system Python (3.13) or the repository's .venv (3.11) with identical output.
Everything is exact rational arithmetic (fractions.Fraction) except where a float is named; one seeded random
check (seed 20261118) counts how often each model gives the larger likelihood on random small cases.

What it computes, each value shown on the page asserted against the page:
  1. the two-passage, three-token example: retriever prior, per-passage token probabilities, the RAG-Sequence and
     RAG-Token likelihoods, the posterior over passages after each token, and the per-token posteriors that
     RAG-Token's Figure 2 plots;
  2. the gradients of both log-likelihoods with respect to the retrieval scores, from the closed forms proved on
     the page, checked against central finite differences;
  3. the T = 2 covariance identity P_Tok - P_Seq = -Cov(a_1, a_2), on the second example and on random cases;
  4. for T = 3, random cases where each model is larger, the exact three-token identity, and the comonotone
     sign rule (Proposition 4b) on 20,000 random cases;
  5. the collapse case (a generator that ignores the passage): posterior = prior, zero retrieval gradient;
  6. Thorough and Fast decoding of RAG-Sequence on a two-token vocabulary;
  7. arithmetic on the RAG paper's reported sizes (parameters, index values).
Writes data/rag-sequence-and-rag-token.json.
"""
from __future__ import annotations

import itertools
import json
import math
import os
import random
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qaeval as Q  # noqa: E402  (half_up and the page checker)

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PAGE = os.path.join(ROOT, 'app', 'content', 'library', 'rag-sequence-and-rag-token.md')
OUT = os.path.join(HERE, 'data', 'rag-sequence-and-rag-token.json')


def p_seq(prior, a):
    """RAG-Sequence: sum_i prior_i prod_t a[i][t]."""
    return sum(pi * math.prod(ai) for pi, ai in zip(prior, a))


def p_tok(prior, a):
    """RAG-Token: prod_t sum_i prior_i a[i][t]."""
    T = len(a[0])
    return math.prod(sum(pi * ai[t] for pi, ai in zip(prior, a)) for t in range(T))


def posterior_after(prior, a, t):
    """P(p_i | q, y_1..y_t) under RAG-Sequence (t = 0 gives the prior)."""
    w = [pi * math.prod(ai[:t]) for pi, ai in zip(prior, a)]
    z = sum(w)
    return [x / z for x in w]


def token_posterior(prior, a, t):
    """RAG-Token's per-token posterior rho_t(i) = prior_i a_t(i) / sum_j prior_j a_t(j)."""
    w = [pi * ai[t] for pi, ai in zip(prior, a)]
    z = sum(w)
    return [x / z for x in w]


def softmax(scores):
    m = max(scores)
    e = [math.exp(s - m) for s in scores]
    z = math.fsum(e)
    return [x / z for x in e]


def grad_seq(prior, a):
    post = posterior_after(prior, a, len(a[0]))
    return [po - pi for po, pi in zip(post, prior)]


def grad_tok(prior, a):
    T = len(a[0])
    return [sum(token_posterior(prior, a, t)[j] - prior[j] for t in range(T)) for j in range(len(prior))]


def finite_diff(f, scores, a, j, h=1e-6):
    up = list(scores); up[j] += h
    dn = list(scores); dn[j] -= h
    fa = [[float(x) for x in row] for row in a]
    return (math.log(f(softmax(up), fa)) - math.log(f(softmax(dn), fa))) / (2 * h)


def main():
    page = Q.Page(PAGE)
    chk, has = page.chk, page.has
    res = {}

    # ---- 1. the running example ---------------------------------------------------------------------------
    # Two passages; the retriever's scores differ by ln 3, so the top-2 softmax gives prior (3/4, 1/4).
    prior = [Fr(3, 4), Fr(1, 4)]
    sc = [math.log(3.0), 0.0]
    assert all(abs(x - float(y)) < 1e-15 for x, y in zip(softmax(sc), prior))
    # Per-passage probabilities of the three target tokens y1, y2, y3, each given the earlier ones.
    a = [[Fr(1, 10), Fr(4, 5), Fr(9, 10)],   # passage 1 (the biography; does not name the novel)
         [Fr(3, 5), Fr(9, 10), Fr(9, 10)]]   # passage 2 (names the novel)
    G = [math.prod(r) for r in a]
    assert G == [Fr(9, 125), Fr(243, 500)]
    chk(G[0], '0.072')
    chk(G[1], '0.486')
    ps, pt = p_seq(prior, a), p_tok(prior, a)
    assert ps == Fr(351, 2000) and pt == Fr(13365, 80000)
    chk(ps, '0.1755')
    chk(prior[0] * G[0], '0.054')
    chk(prior[1] * G[1], '0.1215')
    chk(pt, '0.1670625')
    for v, shown in ((prior[0] * a[0][0], '0.075'), (prior[1] * a[1][0], '0.15'), (prior[0] * a[0][0] * a[0][1], '0.06'),
                     (prior[1] * a[1][0] * a[1][1], '0.135')):
        chk(v, shown)
    chk(pt, '0.16706')
    mix = [sum(pi * ai[t] for pi, ai in zip(prior, a)) for t in range(3)]
    assert mix == [Fr(9, 40), Fr(33, 40), Fr(9, 10)]
    chk(mix[0], '0.225')
    chk(mix[1], '0.825')
    chk(mix[2], '0.9')
    posts = [posterior_after(prior, a, t) for t in range(4)]
    for t, pp in enumerate(posts):
        print('RAG-Seq posterior after', t, 'tokens:', [str(x) for x in pp], [float(x) for x in pp])
    assert posts[1] == [Fr(1, 3), Fr(2, 3)] and posts[3] == [Fr(4, 13), Fr(9, 13)]
    chk(posts[3][0], '0.308')
    chk(posts[2][1], '0.692')
    chk(posts[3][1], '0.692')
    assert posts[2] == posts[3]                    # a_3 is the same for both passages
    rhos = [token_posterior(prior, a, t) for t in range(3)]
    assert [r[1] for r in rhos] == [Fr(2, 3), Fr(3, 11), Fr(1, 4)]
    chk(rhos[1][1], '0.273')
    # The autoregressive form of RAG-Sequence: P(y_t | y_<t) = sum_i post_{t-1}(i) a_t(i)
    cond = [sum(po * ai[t] for po, ai in zip(posts[t], a)) for t in range(3)]
    assert math.prod(cond) == ps
    assert cond == [Fr(9, 40), Fr(13, 15), Fr(9, 10)]
    chk(cond[1], '0.867')
    res['example1'] = {'p_seq': str(ps), 'p_tok': str(pt), 'posteriors': [[str(x) for x in pp] for pp in posts]}

    # ---- 2. gradients with respect to the retrieval scores ------------------------------------------------
    gs, gt = grad_seq(prior, a), grad_tok(prior, a)
    assert gs == [Fr(-23, 52), Fr(23, 52)] and gt == [Fr(-29, 66), Fr(29, 66)]
    chk(gs[1], '0.442')
    chk(gt[1], '0.439')
    for f, g in ((p_seq, gs), (p_tok, gt)):
        for j in range(2):
            fd = finite_diff(f, sc, a, j)
            assert abs(fd - float(g[j])) < 1e-6, (fd, g[j])
    # REALM's form r(z) = (p(y|z,x)/p(y|x) - 1) p(z|x) equals posterior - prior
    r = [(Gi / ps - 1) * pi for Gi, pi in zip(G, prior)]
    assert r == gs
    # generator gradient weights = posterior
    res['grad'] = {'seq': [str(x) for x in gs], 'tok': [str(x) for x in gt]}

    # ---- 3. T = 2 covariance identity ---------------------------------------------------------------------
    prior2 = [Fr(1, 2), Fr(1, 2)]
    a2 = [[Fr(1, 10), Fr(4, 5)], [Fr(4, 5), Fr(1, 10)]]
    ps2, pt2 = p_seq(prior2, a2), p_tok(prior2, a2)
    assert ps2 == Fr(2, 25) and pt2 == Fr(81, 400)
    chk(ps2, '0.08')
    chk(pt2, '0.2025')
    E1 = sum(pi * ai[0] for pi, ai in zip(prior2, a2))
    E2 = sum(pi * ai[1] for pi, ai in zip(prior2, a2))
    E12 = sum(pi * ai[0] * ai[1] for pi, ai in zip(prior2, a2))
    cov = E12 - E1 * E2
    assert pt2 - ps2 == -cov == Fr(49, 400)
    chk(-cov, '0.1225')
    # the same passage supporting both tokens: positive covariance, RAG-Sequence larger
    a2b = [[Fr(4, 5), Fr(4, 5)], [Fr(1, 10), Fr(1, 10)]]
    ps2b, pt2b = p_seq(prior2, a2b), p_tok(prior2, a2b)
    assert ps2b == Fr(13, 40) and pt2b == Fr(81, 400) and ps2b - pt2b == Fr(49, 400)
    chk(ps2b, '0.325')
    SEED, N_PAIR = 20261118, 2000
    rng = random.Random(SEED)
    for _ in range(N_PAIR):
        k = rng.randint(2, 4)
        w = [Fr(rng.randint(1, 9)) for _ in range(k)]
        pr = [x / sum(w) for x in w]
        aa = [[Fr(rng.randint(1, 9), 10) for _ in range(2)] for _ in range(k)]
        e1 = sum(p * x[0] for p, x in zip(pr, aa)); e2 = sum(p * x[1] for p, x in zip(pr, aa))
        e12 = sum(p * x[0] * x[1] for p, x in zip(pr, aa))
        assert p_tok(pr, aa) - p_seq(pr, aa) == -(e12 - e1 * e2)
    # ---- 4. T = 3: random cases, the exact identity, and the comonotone sign rule ----------------------------
    tok_larger = seq_larger = equal = 0
    N_T3 = 10000
    for _ in range(N_T3):
        aa = [[Fr(rng.randint(1, 9), 10) for _ in range(3)] for _ in range(2)]
        w = [Fr(rng.randint(1, 9)) for _ in range(2)]
        pr = [x / sum(w) for x in w]
        d = p_tok(pr, aa) - p_seq(pr, aa)
        tok_larger += d > 0; seq_larger += d < 0; equal += d == 0
    print('T=3 random cases: token larger', tok_larger, 'sequence larger', seq_larger, 'equal', equal)
    chk(tok_larger, '5,423')
    chk(seq_larger, '4,235')
    chk(equal, '342')
    res['T3_random'] = [tok_larger, seq_larger, equal]
    # the three-token identity (exact, 2,000 random cases) and Proposition 4b (comonotone support), on a second
    # random stream so that the counts above are unchanged
    rng2 = random.Random(20261119)
    N_ID3, ks_id3 = 2000, set()
    for _ in range(N_ID3):
        k = rng2.randint(2, 5)
        ks_id3.add(k)
        w = [Fr(rng2.randint(1, 9)) for _ in range(k)]
        pr = [x / sum(w) for x in w]
        aa = [[Fr(rng2.randint(1, 9), 10) for _ in range(3)] for _ in range(k)]
        mu = [sum(p * x[t] for p, x in zip(pr, aa)) for t in range(3)]
        cov = lambda s_, t_: sum(p * (x[s_] - mu[s_]) * (x[t_] - mu[t_]) for p, x in zip(pr, aa))
        kap = sum(p * (x[0] - mu[0]) * (x[1] - mu[1]) * (x[2] - mu[2]) for p, x in zip(pr, aa))
        assert p_tok(pr, aa) - p_seq(pr, aa) == -(kap + mu[0] * cov(1, 2) + mu[1] * cov(0, 2) + mu[2] * cov(0, 1))
    violations = 0
    ks_4b, Ts_4b = set(), set()
    for _ in range(20000):
        k, T = rng2.randint(2, 5), rng2.randint(1, 5)
        ks_4b.add(k); Ts_4b.add(T)
        w = [Fr(rng2.randint(1, 9)) for _ in range(k)]
        pr = [x / sum(w) for x in w]
        cols = [sorted(Fr(rng2.randint(0, 10), 10) for _ in range(k)) for _ in range(T)]   # each token nondecreasing
        aa = [[cols[t][i] for t in range(T)] for i in range(k)]
        violations += p_seq(pr, aa) < p_tok(pr, aa)
    assert violations == 0
    chk(20000, '20,000')
    # the running example is comonotone in the order p1, p2
    assert all(a[0][t] <= a[1][t] for t in range(3))

    # ---- 5. collapse ---------------------------------------------------------------------------------------
    a_flat = [[Fr(1, 5), Fr(7, 10), Fr(9, 10)], [Fr(1, 5), Fr(7, 10), Fr(9, 10)]]
    assert grad_seq(prior, a_flat) == [0, 0] and grad_tok(prior, a_flat) == [0, 0]
    assert p_seq(prior, a_flat) == p_tok(prior, a_flat) == Fr(63, 500)
    chk(p_seq(prior, a_flat), '0.126')

    # ---- 6. Thorough and Fast decoding of RAG-Sequence on a two-token vocabulary {u, v}, T = 2 ----------------
    # Per-passage generator: first-token distribution, then second token given the first.
    gen = {
        0: {'first': {'u': Fr(11, 20), 'v': Fr(9, 20)}, 'second': {'u': {'u': Fr(3, 5), 'v': Fr(2, 5)},
                                                                     'v': {'u': Fr(1, 20), 'v': Fr(19, 20)}}},
        1: {'first': {'u': Fr(1, 10), 'v': Fr(9, 10)}, 'second': {'u': {'u': Fr(1, 2), 'v': Fr(1, 2)},
                                                                    'v': {'u': Fr(4, 9), 'v': Fr(5, 9)}}},
    }
    pr = [Fr(7, 10), Fr(3, 10)]

    def g(i, y):
        return gen[i]['first'][y[0]] * gen[i]['second'][y[0]][y[1]]

    seqs = [''.join(s) for s in itertools.product('uv', repeat=2)]
    full = {y: sum(pr[i] * g(i, y) for i in range(2)) for y in seqs}
    assert sum(full.values()) == 1

    def greedy(i):   # beam of size 1 for one passage
        y0 = max('uv', key=lambda c: gen[i]['first'][c])
        y1 = max('uv', key=lambda c: gen[i]['second'][y0][c])
        return y0 + y1
    beams = {i: greedy(i) for i in range(2)}
    cands = sorted(set(beams.values()))
    thorough = {y: full[y] for y in cands}
    fast = {y: sum(pr[i] * g(i, y) for i in range(2) if beams[i] == y) for y in cands}
    best_exact = max(seqs, key=lambda y: full[y])
    print('beams', beams, 'thorough', {k: str(v) for k, v in thorough.items()},
          'fast', {k: str(v) for k, v in fast.items()}, 'exact', {k: str(v) for k, v in full.items()})
    assert beams == {0: 'uu', 1: 'vv'} and best_exact == 'vv'
    assert max(thorough, key=thorough.get) == 'vv' and max(fast, key=fast.get) == 'uu'
    assert [g(0, y) for y in seqs] == [Fr(33, 100), Fr(22, 100), Fr(9, 400), Fr(171, 400)]
    assert [g(1, y) for y in seqs] == [Fr(1, 20), Fr(1, 20), Fr(2, 5), Fr(1, 2)]
    for y, shown in (('uu', '0.246'), ('uv', '0.169'), ('vu', '0.136'), ('vv', '0.449')):
        chk(full[y], shown)
    chk(fast['uu'], '0.231')
    chk(fast['vv'], '0.150')
    chk(g(0, 'vv'), '0.4275')
    res['decoding'] = {'full': {k: str(v) for k, v in full.items()}, 'thorough': {k: str(v) for k, v in thorough.items()},
                       'fast': {k: str(v) for k, v in fast.items()}, 'best_exact': best_exact}

    # ---- 7. sizes the RAG paper reports ----------------------------------------------------------------------
    assert 110 + 110 + 406 == 626
    n_pass = 21015324                    # Karpukhin et al. (2020) section 4.1
    chk(Fr(n_pass * 768, 10 ** 9), '16.1')
    chk(Fr(n_pass * 728, 10 ** 9), '15.3')
    chk(Fr(n_pass * 768 * 4, 10 ** 9), '64.6')
    chk(Fr(n_pass * 768 * 2, 10 ** 9), '32.3')
    chk(Fr(n_pass * 768 * 1, 10 ** 9), '16.1')
    chk(Fr(100 * 626 * 10 ** 6, n_pass * 768), '3.9')
    assert 110 + 406 == 516
    chk(Fr(100 * 516 * 10 ** 6, n_pass * 768), '3.2')
    has('516 million')
    has('16{,}139{,}768{,}832')
    has('21,015,324')

    # ---- 8. the settings the page states for the random checks (added in review; no output line changes) --------
    assert N_PAIR == N_ID3 == 2000 and N_T3 == 10000 and SEED == 20261118
    chk(N_ID3, '2,000')                   # three-token identity cases (the two-token check also runs 2,000)
    chk(N_T3, '10,000')                   # random three-token cases counted above
    has(str(SEED))                        # the seed of the counted cases
    assert ks_id3 == {2, 3, 4, 5}          # three-token identity: two to five passages
    has('two to five passages, probabilities in tenths')
    assert ks_4b == {2, 3, 4, 5} and Ts_4b == {1, 2, 3, 4, 5}   # Proposition 4b: passages and tokens drawn
    has('two to five passages and one to five tokens')

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1, sort_keys=True)

    # ---- 9. cross-page checks: the running example as fusion-in-decoder.md's Problem 5 uses it (appended) -----
    xp = Q.Page(os.path.join(ROOT, 'app', 'content', 'library', 'fusion-in-decoder.md'))
    xp.has(f'$({prior[0]}, {prior[1]})$')                                           # the retriever's prior
    xp.has(f'$G_1 = {Q.half_up(G[0], 3)}$ and $G_2 = {Q.half_up(G[1], 3)}$')        # 0.072 and 0.486
    xp.has(f'$g = ({Q.half_up(G[0], 3)}, {Q.half_up(G[1], 3)})/{Q.half_up(G[0] + G[1], 3)}')   # their sum, 0.558
    xp.has(f'\\tfrac14 \\cdot {Q.half_up(G[1], 3)} / {Q.half_up(ps, 4)} = {posts[3][1]}$')     # posterior 9/13
    xp.has(f'${posts[3][1]} - {prior[1]} = {Q.half_up(gs[1], 3)}$')                 # RAG-Sequence's gradient
    assert not xp.missing, f'fusion-in-decoder: not on the page: {xp.missing}'
    print(f'cross-page checks passed: {xp.n}')
    page.done('rag-sequence-and-rag-token')


if __name__ == '__main__':
    main()
