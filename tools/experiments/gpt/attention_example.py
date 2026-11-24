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

# The numbers in the article's worked example, to four decimals (exponentials and total to three)
assert np.allclose(raw, [[2, 0, 1], [0, 2, 2], [2, 1, 2]])
assert np.allclose(scores.round(4), [[1.4142, 0, 0.7071], [0, 1.4142, 1.4142], [1.4142, 0.7071, 1.4142]])
assert np.allclose(w.round(4), [[1, 0, 0], [0.1956, 0.8044, 0], [0.4011, 0.1978, 0.4011]])
assert np.allclose(w.sum(axis=1), 1)
assert np.allclose(out.round(4), [[1, 0], [0.1956, 0.8044], [0.8022, 0.5989]])
assert round(np.exp(np.sqrt(2)), 3) == 4.113 and round(np.exp(1 / np.sqrt(2)), 3) == 2.028
assert round(1 + np.exp(np.sqrt(2)), 3) == 5.113
assert round(2 * np.exp(np.sqrt(2)) + np.exp(1 / np.sqrt(2)), 3) == 10.255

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
    unscaled, scaled = np.median(p.max(axis=1)), np.median(p2.max(axis=1))
    print(f'd_k={dk:4}: median max weight unscaled {unscaled:.3f}, scaled {scaled:.3f}')
    assert f'{unscaled:.3f}' == {8: '0.664', 64: '0.965', 512: '1.000'}[dk]  # the article's numbers
    assert round(scaled, 2) in (0.33, 0.34)  # "about 0.33"

# Parameter counts quoted in the article (V = 65 characters, C = 32, block_size = 8)
assert 65 * 32 + (32 * 65 + 65) == 65 * 65 == 4225
assert 65 * 32 + 8 * 32 + 3 * 32 * 32 + (32 * 65 + 65) == 7553
print('all asserts passed')
