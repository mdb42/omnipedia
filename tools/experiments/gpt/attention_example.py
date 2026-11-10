"""The masked scaled dot-product attention worked example in the research article
building-self-attention, with every intermediate value.

Three positions, head size 2, hand-picked queries, keys and values (not learned ones).
Computes the same operations as SelfAttentionHead.forward in github.com/mdb42/ml-demos
gpt_text_model/train_gpt.py: Q K^T / sqrt(head_size), masked_fill with -inf above the
diagonal, softmax over each row, then weights @ V.

Also checks the scaling argument of Vaswani et al. (2017), footnote 4: for q and k with
independent mean-0, variance-1 components, q.k has variance d_k.

    python attention_example.py
"""
import numpy as np

np.set_printoptions(precision=4, suppress=True)

Q = np.array([[1.0, 0.0], [0.0, 2.0], [1.0, 1.0]])
K = np.array([[2.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
V = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
hs = Q.shape[1]

raw = Q @ K.T
scores = raw / np.sqrt(hs)
T = len(Q)
mask = np.tril(np.ones((T, T)))
masked = np.where(mask == 0, -np.inf, scores)
w = np.exp(masked - masked.max(axis=1, keepdims=True))
w = w / w.sum(axis=1, keepdims=True)
out = w @ V

print('Q K^T =\n', raw)
print('divided by sqrt(2) =\n', scores)
print('masked =\n', masked)
print('softmax weights =\n', w)
print('row sums', w.sum(axis=1))
print('output = weights @ V =\n', out)

# Footnote 4 of Vaswani et al.: Var(q.k) = d_k
rng = np.random.default_rng(0)
for dk in (8, 64, 512):
    q = rng.standard_normal((200_000, dk))
    k = rng.standard_normal((200_000, dk))
    d = (q * k).sum(axis=1)
    print(f'd_k={dk:4}: var(q.k)={d.var():8.2f}  var(q.k/sqrt(d_k))={(d / np.sqrt(dk)).var():.3f}')

# How sharp softmax gets on unscaled scores: largest weight of a softmax over 8 N(0, d_k) scores
for dk in (8, 64, 512):
    s = rng.standard_normal((20_000, 8)) * np.sqrt(dk)
    p = np.exp(s - s.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    s2 = s / np.sqrt(dk)
    p2 = np.exp(s2 - s2.max(axis=1, keepdims=True))
    p2 /= p2.sum(axis=1, keepdims=True)
    print(f'd_k={dk:4}: median max weight unscaled {np.median(p.max(axis=1)):.3f}, scaled {np.median(p2.max(axis=1)):.3f}')
