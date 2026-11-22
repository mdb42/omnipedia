"""TransE and DistMult in NumPy with the gradients written out, and filtered link-prediction evaluation.

The module of the article `knowledge-graph-embeddings`. Every gradient here is the one derived on the page;
nothing is differentiated automatically. Needs NumPy only (the system Python 3.13 with NumPy 2.2 was used
for the recorded runs; floating-point sums may differ in the last digits under another NumPy or BLAS).

Data: integer triples, an array of shape (n, 3) with columns head, relation, tail.

TransE (Bordes et al., 2013, Algorithm 1): entity and relation vectors drawn uniform on
[-6/sqrt(d), 6/sqrt(d)], relations normalized once; before each minibatch every entity vector is
normalized to unit L2 norm; for each training triple one corrupted triple is drawn by replacing the head
or the tail (each with probability 1/2) by an entity drawn uniformly (the corrupted triple may happen to
be true, as in the paper's equation 2); loss  sum [gamma + d(h + r, t) - d(h' + r, t')]_+  with d the L1
or L2 distance; plain minibatch SGD with a constant learning rate.

DistMult (Yang et al., 2015, section 3.3 and 4): score <h, r, t> = sum_i h_i r_i t_i; for each training
triple two negatives, one with the head and one with the tail corrupted, each redrawn until it is not a
training triple; loss  sum max(f(neg) - f(pos) + 1, 0)  plus lambda ||r||^2 on the relations of the batch;
AdaGrad; entity vectors renormalized to unit length after each step.

Evaluation: for each test triple the tail is replaced by every entity (and, separately, the head), the
candidates that form a triple of train, validation or test (other than the test triple) are removed
("filtered", Bordes et al. 2013, section 4.2), and the rank of the true entity is the expected rank under
random tie-breaking (Sun et al., 2020, "RANDOM"): with b candidates scoring strictly higher and s scoring
the same, the true entity is equally likely at ranks b+1, ..., b+s+1. Reciprocal rank and Hits@k are their
expectations over that draw, computed exactly.
"""
import numpy as np


def harmonic(n):
    """H(n) = 1 + 1/2 + ... + 1/n for an integer array n >= 0 (exact enough in float64 up to 10^6)."""
    n = np.asarray(n, dtype=np.int64)
    top = int(n.max()) if n.size else 0
    table = np.concatenate([[0.0], np.cumsum(1.0 / np.arange(1, top + 1))])
    return table[n]


def expected_metrics(better, ties, ks=(1, 3, 10)):
    """Expected reciprocal rank and Hits@k per query, under uniform tie-breaking.
    better, ties: integer arrays (candidates strictly better / equally scored, true entity excluded)."""
    better = np.asarray(better, dtype=np.int64)
    ties = np.asarray(ties, dtype=np.int64)
    rr = (harmonic(better + ties + 1) - harmonic(better)) / (ties + 1)
    hits = {k: np.clip(np.minimum(k, better + ties + 1) - better, 0, None) / (ties + 1) for k in ks}
    rank = better + (ties + 2) / 2.0   # the expected rank, (b+1 + b+s+1)/2
    return rr, hits, rank


class Filter:
    """For each (h, r) the set of true tails and for each (r, t) the set of true heads, over all splits."""

    def __init__(self, *splits):
        self.tails, self.heads = {}, {}
        for split in splits:
            for h, r, t in split.tolist():
                self.tails.setdefault((h, r), set()).add(t)
                self.heads.setdefault((r, t), set()).add(h)


def rank_counts(scores, true_idx, known):
    """(better, ties) for one query: scores over all entities, the true entity, the other true entities."""
    s_true = scores[true_idx]
    mask = np.ones(scores.shape[0], dtype=bool)
    if known:
        mask[list(known)] = False
    mask[true_idx] = False
    cand = scores[mask]
    return int(np.count_nonzero(cand > s_true)), int(np.count_nonzero(cand == s_true))


def key(triples, n_ent, n_rel):
    """One int64 per triple: (h * n_rel + r) * n_ent + t."""
    t = np.asarray(triples, dtype=np.int64)
    return (t[:, 0] * n_rel + t[:, 1]) * n_ent + t[:, 2]


def scatter(rows, values):
    """Sum the gradient rows that belong to the same parameter row: (unique rows, summed values).
    Equivalent to np.add.at into a full zero matrix, but touches only the rows that occur."""
    rows = np.concatenate(rows)
    values = np.concatenate(values)
    order = np.argsort(rows, kind='stable')
    rows, values = rows[order], values[order]
    starts = np.flatnonzero(np.r_[True, rows[1:] != rows[:-1]])
    return rows[starts], np.add.reduceat(values, starts, axis=0)


# ---------------------------------------------------------------- TransE

class TransE:
    def __init__(self, n_ent, n_rel, dim, norm=1, seed=0):
        self.rng = np.random.default_rng(seed)
        b = 6.0 / np.sqrt(dim)
        self.E = self.rng.uniform(-b, b, size=(n_ent, dim))
        self.R = self.rng.uniform(-b, b, size=(n_rel, dim))
        self.R /= np.linalg.norm(self.R, axis=1, keepdims=True)
        self.E /= np.linalg.norm(self.E, axis=1, keepdims=True)   # line 5 of Algorithm 1, first pass
        self.norm = norm
        self.n_ent = n_ent

    def dist(self, h, r, t):
        """d(h + r, t) for index arrays."""
        diff = self.E[h] + self.R[r] - self.E[t]
        return np.abs(diff).sum(axis=1) if self.norm == 1 else np.linalg.norm(diff, axis=1)

    def grad_dir(self, diff):
        """The gradient of d with respect to (h + r - t): sign(diff) for L1, diff/||diff|| for L2."""
        if self.norm == 1:
            return np.sign(diff)
        n = np.linalg.norm(diff, axis=1, keepdims=True)
        return diff / np.where(n > 0, n, 1.0)

    def corrupt(self, batch):
        neg = batch.copy()
        side = self.rng.random(len(batch)) < 0.5
        repl = self.rng.integers(0, self.n_ent, size=len(batch))
        neg[side, 0] = repl[side]
        neg[~side, 2] = repl[~side]
        return neg

    def step(self, batch, gamma, lr):
        """One minibatch of Algorithm 1: corrupt, take the SGD step, renormalize. Returns the loss.
        The paper normalizes every entity vector before each minibatch; only the rows a step changed can
        have left the unit sphere, so renormalizing those rows after the step leaves the same state."""
        neg = self.corrupt(batch)
        h, r, t = batch[:, 0], batch[:, 1], batch[:, 2]
        h2, t2 = neg[:, 0], neg[:, 2]
        dp = self.E[h] + self.R[r] - self.E[t]
        dn = self.E[h2] + self.R[r] - self.E[t2]
        lp = np.abs(dp).sum(1) if self.norm == 1 else np.linalg.norm(dp, axis=1)
        ln = np.abs(dn).sum(1) if self.norm == 1 else np.linalg.norm(dn, axis=1)
        viol = gamma + lp - ln
        act = viol > 0
        if act.any():
            gp = self.grad_dir(dp[act])      # gradient of the positive distance w.r.t. h + r - t
            gn = self.grad_dir(dn[act])      # the same for the corrupted triple
            rows, g = scatter([h[act], t[act], h2[act], t2[act]], [gp, -gp, -gn, gn])
            self.E[rows] -= lr * g
            rrows, gr = scatter([r[act]], [gp - gn])
            self.R[rrows] -= lr * gr
            self.E[rows] /= np.linalg.norm(self.E[rows], axis=1, keepdims=True)
        return float(np.maximum(viol, 0).sum())

    def tail_scores(self, h, r):
        """f(h, r, e) = -d(h + r, e) for every entity e. For L2 the squared distance is returned instead,
        ||e||^2 - 2 e.x + ||x||^2, which ranks the candidates identically and needs one matrix product."""
        return self._scores(self.E[h] + self.R[r])

    def head_scores(self, r, t):
        return self._scores(self.E[t] - self.R[r])

    def _scores(self, x):
        if self.norm == 1:
            return -np.abs(self.E - x).sum(1)
        if getattr(self, '_sq', None) is None or self._sq_version is not self.E:
            self._sq, self._sq_version = (self.E ** 2).sum(1), self.E
        return -(self._sq - 2 * (self.E @ x) + x @ x)

    def finish(self):
        pass


# ---------------------------------------------------------------- DistMult

class DistMult:
    def __init__(self, n_ent, n_rel, dim, seed=0):
        self.rng = np.random.default_rng(seed)
        b = 6.0 / np.sqrt(dim)
        self.E = self.rng.uniform(-b, b, size=(n_ent, dim))
        self.E /= np.linalg.norm(self.E, axis=1, keepdims=True)
        self.R = self.rng.uniform(-b, b, size=(n_rel, dim))
        self.gE = np.zeros_like(self.E)     # AdaGrad accumulators
        self.gR = np.zeros_like(self.R)
        self.n_ent = n_ent
        self.n_rel = n_rel

    def negatives(self, batch, known):
        """Two negatives per triple (head corrupted, tail corrupted), each redrawn until it is not known.
        known: sorted int64 array of the training triples' keys (see key())."""
        out = []
        for col in (0, 2):
            neg = batch.copy()
            neg[:, col] = self.rng.integers(0, self.n_ent, size=len(batch))
            while True:
                k = key(neg, self.n_ent, self.n_rel)
                pos = np.searchsorted(known, k)
                bad = (pos < len(known)) & (known[np.minimum(pos, len(known) - 1)] == k)
                if not bad.any():
                    break
                neg[bad, col] = self.rng.integers(0, self.n_ent, size=int(bad.sum()))
            out.append(neg)
        return out

    def step(self, batch, known, lr, lam):
        h, r, t = batch[:, 0], batch[:, 1], batch[:, 2]
        fp = np.einsum('ij,ij,ij->i', self.E[h], self.R[r], self.E[t])
        erows, evals, rrows, rvals = [], [], [r], [2 * lam * self.R[r] / np.bincount(r, minlength=self.n_rel)[r][:, None]]
        loss = float(lam * (self.R[np.unique(r)] ** 2).sum())
        for neg in self.negatives(batch, known):
            h2, t2 = neg[:, 0], neg[:, 2]
            fn = np.einsum('ij,ij,ij->i', self.E[h2], self.R[r], self.E[t2])
            viol = fn - fp + 1.0
            a = viol > 0
            loss += float(np.maximum(viol, 0).sum())
            if a.any():
                # gradient of f(neg) - f(pos): +grad f(neg), -grad f(pos)
                erows += [h[a], t[a], h2[a], t2[a]]
                evals += [-(self.R[r[a]] * self.E[t[a]]), -(self.E[h[a]] * self.R[r[a]]),
                          self.R[r[a]] * self.E[t2[a]], self.E[h2[a]] * self.R[r[a]]]
                rrows += [r[a], r[a]]
                rvals += [-(self.E[h[a]] * self.E[t[a]]), self.E[h2[a]] * self.E[t2[a]]]
        rr, gr = scatter(rrows, rvals)
        self.gR[rr] += gr ** 2
        self.R[rr] -= lr * gr / (np.sqrt(self.gR[rr]) + 1e-10)
        if erows:
            er, ge = scatter(erows, evals)
            self.gE[er] += ge ** 2
            self.E[er] -= lr * ge / (np.sqrt(self.gE[er]) + 1e-10)
            self.E[er] /= np.linalg.norm(self.E[er], axis=1, keepdims=True)
        return loss

    def tail_scores(self, h, r):
        return self.E @ (self.E[h] * self.R[r])

    def head_scores(self, r, t):
        return self.E @ (self.R[r] * self.E[t])

    def finish(self):
        pass


# ---------------------------------------------------------------- training and evaluation

def train_transe(train, n_ent, n_rel, dim, epochs, batches, gamma, lr, norm=1, seed=0):
    m = TransE(n_ent, n_rel, dim, norm=norm, seed=seed)
    losses = []
    for _ in range(epochs):
        order = m.rng.permutation(len(train))
        total = 0.0
        for chunk in np.array_split(order, batches):
            total += m.step(train[chunk], gamma, lr)
        losses.append(total)
    m.finish()
    return m, losses


def train_distmult(train, n_ent, n_rel, dim, epochs, batches, lr, lam, seed=0):
    m = DistMult(n_ent, n_rel, dim, seed=seed)
    known = np.unique(key(train, n_ent, n_rel))
    losses = []
    for _ in range(epochs):
        order = m.rng.permutation(len(train))
        total = 0.0
        for chunk in np.array_split(order, batches):
            total += m.step(train[chunk], known, lr, lam)
        losses.append(total)
    return m, losses


def evaluate(model, test, filt, ks=(1, 3, 10)):
    """Filtered link prediction on the test triples, both directions. Returns per-query arrays
    (2 per test triple: tail query then head query) and their means."""
    better, ties = [], []
    for h, r, t in test.tolist():
        b, s = rank_counts(model.tail_scores(h, r), t, filt.tails.get((h, r), set()) - {t})
        better.append(b)
        ties.append(s)
        b, s = rank_counts(model.head_scores(r, t), h, filt.heads.get((r, t), set()) - {h})
        better.append(b)
        ties.append(s)
    rr, hits, rank = expected_metrics(better, ties, ks)
    return {'better': np.array(better), 'ties': np.array(ties), 'rr': rr, 'hits': hits, 'rank': rank,
            'mrr': float(np.mean(rr)), 'mr': float(np.mean(rank)),
            **{f'hits@{k}': float(np.mean(v)) for k, v in hits.items()}}
