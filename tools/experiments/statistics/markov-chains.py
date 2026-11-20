"""Numbers for the library article `markov-chains` (Markov Chains and Stationary Distributions),
statistics collection, unit Stochastic Processes and Time Series.

Needs NumPy and SciPy (system Python 3.13 or the repository environment); about 30 seconds. Reads
data/site-link-graph.json (written by build_site_link_graph.py: the [[links]] of the site's 825 pages at
commit cce51f7). Run from the repository root:

    python tools/experiments/statistics/markov-chains.py [--draft]

Sections:
1. The Land of Oz chain (Grinstead and Snell, Example 11.1), in exact fractions: P^2, the stationary
   distribution, mean return times, mean first passage to a nice day, the contraction coefficient,
   the exact distance d(n) from stationarity, the eigenvalues.
2. The site's link graph as a Markov chain (the random surfer without teleportation): classes, the
   closed class of three pages and its period, expected clicks until the surfer is caught (fundamental
   matrix), the largest strongly connected class and its slow mixing (second eigenvalue, the algebra
   pages), d(n) by repeated squaring.
3. PageRank (teleportation 0.15): stationary distribution, top pages, d(n) against 0.85^n, the
   contraction coefficient.
4. The undirected link graph: random walk, stationary distribution proportional to degree, detailed
   balance, eigenvalues, the spectral bound against the exact distance.
5. Simulation of the surfer with teleportation: 30 seeds (9,000,000 + s), 100,000 clicks each from the
   statistics collection page: time fractions (ergodic theorem) and return times (pi_i = 1/m_i).
6. Worked problems in exact arithmetic: two coin patterns as an absorbing chain, a two-state chain,
   the periodic class of the site.
"""
import json
import math
import os
import sys
from fractions import Fraction as F

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402

page = Page('markov-chains', allow_missing=('--draft' in sys.argv))
show, text = page.show, page.text


def fmat_mul(A, B):
    return [[sum((A[i][k] * B[k][j] for k in range(len(B))), F(0)) for j in range(len(B[0]))] for i in range(len(A))]


def finv(M):
    """Inverse of a square matrix of Fractions by Gauss-Jordan elimination."""
    n = len(M)
    A = [list(row) + [F(int(i == j)) for j in range(n)] for i, row in enumerate(M)]
    for c in range(n):
        p = next(r for r in range(c, n) if A[r][c] != 0)
        A[c], A[p] = A[p], A[c]
        piv = A[c][c]
        A[c] = [x / piv for x in A[c]]
        for r in range(n):
            if r != c and A[r][c] != 0:
                f = A[r][c]
                A[r] = [x - f * y for x, y in zip(A[r], A[c])]
    return [row[n:] for row in A]


def tv(p, q):
    return sum((abs(a - b) for a, b in zip(p, q)), F(0)) / 2


def dobrushin(M):
    """max over pairs of rows of the total variation distance between them (exact for Fractions)."""
    return max(tv(M[i], M[k]) for i in range(len(M)) for k in range(len(M)))


# ------------------------------------------------------------------ 1. Land of Oz
print('=== 1. Land of Oz ===')
h, q = F(1, 2), F(1, 4)
OZ = [[h, q, q], [h, F(0), h], [q, q, h]]               # states R, N, S
P2 = fmat_mul(OZ, OZ)
assert P2 == [[F(7, 16), F(3, 16), F(3, 8)], [F(3, 8), F(1, 4), F(3, 8)], [F(3, 8), F(3, 16), F(7, 16)]]
show('P2 RR', P2[0][0], 4, near='7/16')
show('P2 NN', P2[1][1], 2, near='P^2')
pi_oz = [F(2, 5), F(1, 5), F(2, 5)]
assert fmat_mul([pi_oz], OZ)[0] == pi_oz
show('pi R', pi_oz[0], 1, near='rain')
show('pi N', pi_oz[1], 1, near='nice')
m_oz = [1 / x for x in pi_oz]
assert m_oz == [F(5, 2), F(5), F(5, 2)]
show('m_N', m_oz[1], 0, near='return')
show('m_R', m_oz[0], 1, near='rainy days')
# first passage to N: make N absorbing; transient R, S
Qoz = [[h, q], [q, h]]
Noz = finv([[F(int(i == j)) - Qoz[i][j] for j in range(2)] for i in range(2)])
assert Noz == [[F(8, 3), F(4, 3)], [F(4, 3), F(8, 3)]]
t_oz = [sum(r, F(0)) for r in Noz]
assert t_oz == [4, 4]
assert 1 + OZ[1][0] * t_oz[0] + OZ[1][2] * t_oz[1] == m_oz[1]     # m_N = 1 + (1/2)4 + (1/2)4
show('first passage R->N', t_oz[0], 0, near='first nice day')
dP = dobrushin(OZ)
assert dP == F(1, 4)
dn_oz = []
Pn = [row[:] for row in OZ]
for n in range(1, 7):
    dn_oz.append(max(tv(r, pi_oz) for r in Pn))
    Pn = fmat_mul(Pn, OZ)
for n, d in enumerate(dn_oz, 1):
    assert d == F(1, 5) * F(1, 4) ** (n - 1), (n, d)
show('d(1) Oz', dn_oz[0], 1, near='d(1)')
show('d(2) Oz', dn_oz[1], 2, near='d(2)')
# eigenvalues 1, 1/4, -1/4: trace and determinant
tr = OZ[0][0] + OZ[1][1] + OZ[2][2]
det = (OZ[0][0] * (OZ[1][1] * OZ[2][2] - OZ[1][2] * OZ[2][1]) - OZ[0][1] * (OZ[1][0] * OZ[2][2] - OZ[1][2] * OZ[2][0])
       + OZ[0][2] * (OZ[1][0] * OZ[2][1] - OZ[1][1] * OZ[2][0]))
assert tr == 1 and det == F(-1, 16)          # 1 + 1/4 - 1/4 = 1 and 1 * 1/4 * (-1/4)
ev = np.sort(np.linalg.eigvals(np.array(OZ, dtype=float)).real)
assert np.allclose(ev, [-0.25, 0.25, 1.0])

# ------------------------------------------------------------------ 2. the site's link graph
print('=== 2. Site graph ===')
g = json.load(open(os.path.join(HERE, 'data', 'site-link-graph.json'), encoding='utf-8'))
assert g['commit'].startswith('cce51f7')
slugs, out = g['slugs'], g['out']
n = len(slugs)
ix = {s: i for i, s in enumerate(slugs)}
nlinks = sum(len(o) for o in out)
show('pages', n, 0, near='pages')
show('links', nlinks, 0, near='links')
assert all(out)                                  # every page links somewhere
deg_out = np.array([len(o) for o in out])
show('median out-links', float(np.median(deg_out)), 0, near='median')
P = np.zeros((n, n))
for i, o in enumerate(out):
    P[i, o] = 1.0 / len(o)
ncl, lab = connected_components(csr_matrix(P > 0), directed=True, connection='strong')
sizes = np.bincount(lab)
assert ncl == 5 and sorted(sizes.tolist()) == [1, 1, 1, 3, 819]
show('classes', ncl, 0, near='communicating classes')
big = int(np.argmax(sizes))
show('largest class', int(sizes[big]), 0, near='largest')
TRAP = ['introducing-our-science-blog', 'long-running-claude-for-scientific-computing', 'vibe-physics']
trap = [ix[s] for s in TRAP]
assert len({lab[i] for i in trap}) == 1 and sizes[lab[trap[0]]] == 3
# closed: no link leaves the trap
assert all(set(out[i]) <= set(trap) for i in trap)
assert out[trap[0]] == sorted(trap[1:]) and out[trap[1]] == [trap[0]] and out[trap[2]] == [trap[0]]
indeg = np.bincount([j for o in out for j in o], minlength=n)
assert [slugs[i] for i in range(n) if indeg[i] == 0] == ['information-retrieval']
others = [slugs[i] for i in range(n) if sizes[lab[i]] == 1]
assert sorted(others) == ['early-progress-on-accelerating-drug-development', 'information-retrieval',
                          'using-claude-science-to-map-the-sky-in-uv-light']
links_in_trap = [i for i in range(n) if i not in trap and P[i, trap].sum() > 0]
show('pages linking into trap', len(links_in_trap), 0, near='led into it')
# links leaving the largest class
S = np.where(lab == big)[0]
inS = np.zeros(n, bool)
inS[S] = True
leaving = sum(1 for s in S for t in out[s] if not inS[t])
show('links leaving largest class', leaving, 0, near='left the largest')
# stationary distribution of the closed class: intro 1/2, the other two 1/4 (exact)
Ptr = [[F(0), F(1, 2), F(1, 2)], [F(1), F(0), F(0)], [F(1), F(0), F(0)]]
pi_tr = [F(1, 2), F(1, 4), F(1, 4)]
assert fmat_mul([pi_tr], Ptr)[0] == pi_tr
P2tr = fmat_mul(Ptr, Ptr)
assert P2tr[0][0] == 1 and P2tr[0][1] == 0 and Ptr[0][0] == 0     # period 2
# expected clicks until caught: fundamental matrix over the 822 transient pages
tr_idx = [i for i in range(n) if i not in trap]
Q = P[np.ix_(tr_idx, tr_idx)]
N = np.linalg.inv(np.eye(len(tr_idx)) - Q)
assert N.min() > -1e-9
tcl = N.sum(axis=1)
assert np.allclose(tcl, 1 + Q @ tcl)                                # t = 1 + Q t
B = N @ P[np.ix_(tr_idx, trap)]
assert np.allclose(B.sum(axis=1), 1)                                # absorption is certain
show('transient pages', len(tr_idx), 0, near='transient')
show('clicks median', float(np.median(tcl)), 0, near='median')
k_stat = tr_idx.index(ix['statistics'])
show('clicks from statistics', float(tcl[k_stat]), 0, near='statistics')
show('clicks max', float(tcl.max()), 0, near='longest')
assert slugs[tr_idx[int(tcl.argmax())]] == 'polynomial-arithmetic'
show('clicks min', float(tcl.min()), 0, near='1 click')
# into which trap page first, from statistics
show('enter via introducing, from statistics', float(B[k_stat, 0]), 3, near='first')
# the largest class on its own: delete the links that leave it
m = len(S)
pos = {int(s): k for k, s in enumerate(S)}
PS = np.zeros((m, m))
for s in S:
    tg = [pos[t] for t in out[s] if t in pos]
    PS[pos[int(s)], tg] = 1.0 / len(tg)
# period of the largest class: gcd of (level(x) + 1 - level(y)) over its links, from breadth-first levels
from collections import deque
level, queue, per = {0: 0}, deque([0]), 0
while queue:
    x = queue.popleft()
    for y in np.nonzero(PS[x])[0]:
        y = int(y)
        if y not in level:
            level[y] = level[x] + 1
            queue.append(y)
        else:
            per = math.gcd(per, level[x] + 1 - level[y])
assert len(level) == m and per == 1                  # irreducible and aperiodic
w, V = np.linalg.eig(PS.T)
order = np.argsort(-np.abs(w))
lam2 = float(w[order[1]].real)
assert abs(w[order[1]].imag) < 1e-12
show('lambda2 largest class', lam2, 5, near='second')
show('relaxation', 1 / (1 - lam2), 0, near='relaxation')
# the slow function: the RIGHT eigenvector of lambda_2 (P h = lambda_2 h); split by sign, smaller side
wr, Vr = np.linalg.eig(PS)
kr = int(np.argmin(np.abs(wr - lam2)))
h2 = np.real(Vr[:, kr])
side = h2 > 0 if (h2 > 0).sum() < (h2 < 0).sum() else h2 < 0
cluster = sorted(slugs[S[k]] for k in np.where(side)[0])
# the abstract algebra course's pages: topic pages with course mth-532 and the articles under them
alg_topics = {s for s, c in zip(slugs, g['course']) if c == 'mth-532'}
algebra = sorted(s for s, t in zip(slugs, g['topic']) if s in alg_topics or t in alg_topics)
assert cluster == algebra, (set(cluster) ^ set(algebra))
assert 'hill-climbing-8-queens-8-puzzle' not in cluster
show('cluster size', len(cluster), 0, near='algebra')
# the left-eigenvector split adds one evolutionary-computing page
v2 = np.real(V[:, order[1]])
sideL = v2 > 0 if (v2 > 0).sum() < (v2 < 0).sum() else v2 < 0
assert sorted(slugs[S[k]] for k in np.where(sideL)[0]) == sorted(cluster + ['hill-climbing-8-queens-8-puzzle'])
cl = {ix[s] for s in cluster}
leave = sorted((slugs[i], slugs[t]) for i in cl for t in out[i] if t not in cl)
enter = sorted((slugs[i], slugs[t]) for i in range(n) if i not in cl for t in out[i] if t in cl)
assert leave == [('symmetric-groups', 'hill-climbing-8-queens-8-puzzle')]
assert len(enter) == 4 and sum(a == 'limits-of-single-vector-retrieval' for a, _ in enter) == 3
assert ('hill-climbing-8-queens-8-puzzle', 'symmetric-groups') in enter
show('links out of algebra', len(leave), 0, near='algebra')
show('links into algebra', len(enter), 0, near='lead in')
piS = np.real(V[:, order[0]])
piS = piS / piS.sum()
show('stationary mass of algebra pages', float(piS[[pos[i] for i in cl]].sum()), 3, near='algebra')
# d(n) of the largest class by repeated squaring
M = PS.copy()
dS = {}
for k in range(1, 14):
    M = M @ M
    dS[2 ** k] = 0.5 * np.abs(M - piS).sum(axis=1).max()
show('d(256) class', dS[256], 2, near='256')
show('d(1024) class', dS[1024], 2, near='1,024')
show('d(4096) class', dS[4096], 3, near='4,096')

# ------------------------------------------------------------------ 3. PageRank
print('=== 3. PageRank ===')
d = 0.85
G = d * P + (1 - d) / n
w, V = np.linalg.eig(G.T)
k = int(np.argmin(np.abs(w - 1)))
pr = np.real(V[:, k])
pr = pr / pr.sum()
assert np.allclose(pr @ G, pr)
top = np.argsort(-pr)[:5]
assert [slugs[t] for t in top] == ['introducing-our-science-blog', 'significance-testing', 'relevance-judgments',
                                   'probability-inequalities', 'chi-squared-and-t-distributions']
for t in top:
    show('PageRank ' + slugs[t], float(pr[t]), 4)
show('PageRank of trap', float(pr[trap].sum()), 3, near='three')
show('trap over uniform share', float(pr[trap].sum()) / (3 / n), 1, near='uniform share')
show('PageRank of statistics', float(pr[ix['statistics']]), 4, near='statistics')
for slug_, k_ in (('significance-testing', 56), ('relevance-judgments', 39), ('probability-inequalities', 47),
                  ('chi-squared-and-t-distributions', 45)):
    assert indeg[ix[slug_]] == k_
    show('in-degree ' + slug_, k_, 0, near=['in-links', 'chi-squared and t'])
assert indeg[ix['statistics']] == 1
show('statistics in-degree', 1, 0, near='only 1 page')
show('uniform share', 1 / n, 4, near='uniform share')
show('teleport floor', (1 - d) / n, 4, near='teleportation alone')
show('statistics share of uniform', pr[ix['statistics']] * n, 2, near='about a fifth')
dG = []
Mt = np.eye(n)
for s in range(1, 41):
    Mt = Mt @ G
    dG.append(0.5 * np.abs(Mt - pr).sum(axis=1).max())
    if s == 20:
        d20_intro = 0.5 * np.abs(Mt[trap[0]] - pr).sum()
for s in (1, 5, 10, 20, 40):
    show(f'd({s}) Google', dG[s - 1], 4 if s < 40 else 6, near=f'{s}')
    assert dG[s - 1] <= d ** s + 1e-12
show('0.85^20', d ** 20, 4, near='0.85')
# the closed class has period 2, so P has eigenvalue -1 (left eigenvector (1, -1/2, -1/2) on the three pages)
# and G = dP + (1-d)/n 11^T has eigenvalue -d exactly (the vector sums to 0)
e = np.zeros(n)
e[trap[0]], e[trap[1]], e[trap[2]] = 1, -0.5, -0.5
assert np.allclose(e @ P, -e) and np.allclose(e @ G, -d * e)
assert abs(d20_intro - dG[19]) < 1e-12                # the worst start at n = 20 is the introduction page
show('d(20)/0.85^20 from introduction', d20_intro / d ** 20, 2, near='the factor is')
evG = np.linalg.eigvals(G)
near085 = sorted(float(x.real) for x in evG if abs(x.imag) < 1e-12 and 0.849 < x.real < 0.8500)
assert len(near085) == 2
show('G eigenvalue a', near085[1], 5, near='eigenvalues')
show('G eigenvalue b', near085[0], 5, near='eigenvalues')
# contraction coefficient of G: d * delta(P) exactly
TVrows = 0.0
for i in range(n):
    TVrows = max(TVrows, 0.5 * np.abs(P[i] - P).sum(axis=1).max())
assert abs(TVrows - 1) < 1e-12           # some two pages share no out-link
show('delta(G)', d * TVrows, 2, near='contraction')

# ------------------------------------------------------------------ 4. undirected graph
print('=== 4. Undirected graph ===')
A = np.zeros((n, n))
for i, o in enumerate(out):
    A[i, o] = 1
A = np.maximum(A, A.T)
deg = A.sum(axis=1)
E = int(A.sum() // 2)
show('undirected edges', E, 0, near='edges')
assert deg.min() >= 1
W = A / deg[:, None]
piU = deg / (2 * E)
assert np.allclose(piU @ W, piU)
flow = piU[:, None] * W
assert np.allclose(flow, flow.T)                  # detailed balance
# symmetric form D^1/2 W D^-1/2
Ssym = np.sqrt(piU)[:, None] * W / np.sqrt(piU)[None, :]
assert np.allclose(Ssym, Ssym.T)
evU = np.sort(np.linalg.eigvalsh(Ssym))[::-1]
lam2U, lamminU = float(evU[1]), float(evU[-1])
lstar = max(lam2U, -lamminU)
assert lstar == lam2U
# the second eigenvector of the undirected walk still isolates the algebra pages; their boundary edges
evals, evecs = np.linalg.eigh(Ssym)
f2 = evecs[:, -2] / np.sqrt(piU)
sideU = f2 > 0 if (f2 > 0).sum() < (f2 < 0).sum() else f2 < 0
setU = {slugs[i] for i in np.where(sideU)[0]}
assert set(cluster) <= setU and len(setU) == 47
assert setU - set(cluster) == {'hill-climbing-8-queens-8-puzzle', 'limits-of-single-vector-retrieval'}
bnd = sum(1 for i in cl for j in range(n) if j not in cl and A[i, j])
show('undirected boundary edges of algebra', bnd, 0, near='boundary edges')
show('relaxation undirected', 1 / (1 - lam2U), 0, near='relaxation')
assert deg.min() == 2
show('constant for degree 2', 0.5 * math.sqrt((1 - 2 / (2 * E)) / (2 / (2 * E))), 1, near='two neighbors')
show('lambda2 undirected', lam2U, 4, near='eigenvalues are')
show('lambda min undirected', lamminU, 3, near='smallest')
top_deg = int(deg.argmax())
assert slugs[top_deg] == 'anthropic-research'
show('degree max', int(deg.max()), 0, near='degree')
dU = {}
M = W.copy()
for k in range(1, 12):
    M = M @ M
    dU[2 ** k] = (0.5 * np.abs(M - piU).sum(axis=1).max(), M)
pimin = piU.min()
for t in (256, 1024):
    dt, Mt = dU[t]
    bound = 0.5 * math.sqrt((1 - pimin) / pimin) * lstar ** t
    exact_worst = dt
    show(f'undirected d({t})', exact_worst, 3, near=f'{t:,}')
    show(f'undirected bound({t})', bound, 3, near=f'{t:,}')
    assert exact_worst <= bound
# the bound per starting page: the page with the largest degree
for t in (256, 1024):
    dt, Mt = dU[t]
    i = top_deg
    actual = 0.5 * np.abs(Mt[i] - piU).sum()
    bnd = 0.5 * math.sqrt((1 - piU[i]) / piU[i]) * lstar ** t
    assert actual <= bnd

# ------------------------------------------------------------------ 5. simulation
print('=== 5. Simulation ===')
STEPS, SEEDS = 100_000, range(1, 31)
start = ix['statistics']
best = int(top[0])                     # the page with the largest PageRank
outs = [np.array(o) for o in out]
frac_best, maxdev, mret = [], [], []
for s in SEEDS:
    rng = np.random.default_rng(9_000_000 + s)
    tele = rng.random(STEPS) < (1 - d)
    jump = rng.integers(0, n, STEPS)
    u = rng.random(STEPS)
    x = start
    visits = np.zeros(n, dtype=np.int64)
    last, gaps = None, []
    for t in range(STEPS):
        if tele[t]:
            x = int(jump[t])
        else:
            o = outs[x]
            x = int(o[int(u[t] * len(o))])
        visits[x] += 1
        if x == best:
            if last is not None:
                gaps.append(t - last)
            last = t
    fr = visits / STEPS
    frac_best.append(fr[best])
    maxdev.append(np.abs(fr - pr).max())
    mret.append(math.fsum(gaps) / len(gaps))


def med_iqr(v):
    v = np.sort(np.asarray(v, dtype=float))
    return float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))


mb = med_iqr(frac_best)
md = med_iqr(maxdev)
mr = med_iqr(mret)
for lab_, vals, pl in (('fraction at best', mb, 4), ('max deviation', md, 4), ('mean return', mr, 1)):
    for name, v in zip(('median', 'q1', 'q3'), vals):
        show(f'{lab_} {name}', v, pl)
show('1/pi best', 1 / pr[best], 1, near='1/\\pi')

# ------------------------------------------------------------------ 6. worked problems
print('=== 6. Worked problems ===')
# coin patterns: transient states start, H, T; absorbing HH, TH
Qc = [[F(0), h, h], [F(0), F(0), h], [F(0), F(0), h]]
Rc = [[F(0), F(0)], [h, F(0)], [F(0), h]]
Nc = finv([[F(int(i == j)) - Qc[i][j] for j in range(3)] for i in range(3)])
assert Nc == [[1, h, F(3, 2)], [0, 1, 1], [0, 0, 2]]
tc = [sum(r, F(0)) for r in Nc]
assert tc == [3, 2, 2]
Bc = fmat_mul(Nc, Rc)
assert Bc[0] == [F(1, 4), F(3, 4)]
show('coin HH first', Bc[0][0], 2, section='Worked problems')
show('coin tosses', tc[0], 0, near='tosses', section='Worked problems')
# two-state chain a = 3/50, b = 2/25
a, b = F(3, 50), F(2, 25)
pi2 = (b / (a + b), a / (a + b))
assert pi2 == (F(4, 7), F(3, 7))
lam = 1 - a - b
assert lam == F(43, 50)
show('two-state lambda', lam, 2, section='Worked problems')
show('half-life weeks', math.log(2) / -math.log(float(lam)), 1, section='Worked problems')
show('sojourn 1/a', 1 / a, 1, section='Worked problems', near='weeks')
show('sojourn 1/b', 1 / b, 1, section='Worked problems', near='weeks')
P2s = [[1 - a, a], [b, 1 - b]]
Pn = [[F(1), F(0)], [F(0), F(1)]]
for _ in range(10):
    Pn = fmat_mul(Pn, P2s)
form = pi2[0] + lam ** 10 * a / (a + b)
assert Pn[0][0] == form
show('P^10 11', Pn[0][0], 3, section='Worked problems')

page.done()
