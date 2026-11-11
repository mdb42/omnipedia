"""Numbers for the Library article prompt-engineering.

Temperature and nucleus (top-p) sampling worked on one invented next-token distribution: five
candidate tokens with logits 4.0, 3.0, 2.5, 1.0 and 0.0. For temperature t the probabilities
are softmax(logits / t) (Holtzman et al., 2020, eq. 4, after Ackley, Hinton and Sejnowski, 1985).
For each t in {0.25, 0.5, 1, 1.5, 2} the table gives the five probabilities and the entropy in
bits; t -> 0 is greedy decoding (the largest logit with probability 1). The nucleus for p = 0.9
at t = 1 is the smallest set of most probable tokens whose probabilities sum to at least 0.9,
renormalized. Finally, 10,000 draws at each temperature (seed 0) to show the share of draws
that are not the most likely token.
Writes data/prompt-engineering.json.

Run: python tools/experiments/data-science/prompt-engineering.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsdata import jsonable, save  # noqa: E402

TOK = ['Paris', 'Lyon', 'the', 'France', 'banana']
LOGITS = np.array([4.0, 3.0, 2.5, 1.0, 0.0])
TS = [0.25, 0.5, 1.0, 1.5, 2.0]


def softmax_t(z, t):
    z = z / t
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


rows = {}
rng = np.random.default_rng(0)
for t in TS:
    p = softmax_t(LOGITS, t)
    H = -np.sum(p * np.log2(p))
    draws = rng.choice(len(p), size=10_000, p=p)
    rows[str(t)] = dict(p=p, entropy=H, not_top=np.mean(draws != 0))
    print(f't={t:<4}', ' '.join(f'{x:.3f}' for x in p), f' H={H:.3f} bits  draws not top: {np.mean(draws != 0):.3f}')
p1 = softmax_t(LOGITS, 1.0)
order = np.argsort(-p1)
cum = np.cumsum(p1[order])
k = int(np.searchsorted(cum, 0.9) + 1)
nuc = order[:k]
pn = p1[nuc] / p1[nuc].sum()
print('cumulative at t=1:', np.round(cum, 3), 'nucleus p=0.9:', [TOK[i] for i in nuc], np.round(pn, 3))
print('max entropy for 5 tokens', np.log2(5))
save('prompt-engineering', jsonable(dict(tokens=TOK, logits=LOGITS, temps=TS, rows=rows,
                                         nucleus=[TOK[i] for i in nuc], nucleus_p=pn, cum=cum)))
