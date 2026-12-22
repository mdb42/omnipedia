"""How the Dirichlet concentration shapes topic mixtures (LDA article). Requires numpy."""
import numpy as np
rng = np.random.default_rng(0); K = 20
largest = []
for a in (1 / K, 0.5, 1.0, 10.0):
    th = rng.dirichlet([a] * K, size=10000)
    largest.append(np.mean(th.max(1)))
    print(f"alpha {a:5.2f}: largest share {np.mean(th.max(1)):.2f} on average; topics above 0.1: {np.mean((th > 0.1).sum(1)):.2f}")
assert [f"{v:.2f}" for v in largest] == ["0.65", "0.25", "0.18", "0.08"]   # the LDA page's table

print('\n== Reference pass (Nov 2026)')
# The expected number of topics above a tenth, exactly: each component of a symmetric Dirichlet(alpha) with K
# components is Beta(alpha, (K - 1) alpha), so the expectation is K P(Beta > 0.1). The 10,000-draw estimate above
# prints 2.25 for alpha = 1/K; the exact value is 2.24.
from scipy.stats import beta
p_above = float(beta(1 / K, (K - 1) / K).sf(0.1))
exact = K * p_above
big = np.random.default_rng(1).dirichlet([1 / K] * K, size=400000)
sim = float((big > 0.1).sum(1).mean())
print(f"P(component > 0.1) = {p_above:.4f}; expected topics above 0.1: exact {exact:.4f}, 400,000 draws {sim:.4f}")
assert f"{p_above:.3f}" == "0.112" and f"{exact:.2f}" == "2.24" and abs(sim - exact) < 0.01
# the marginal really is that beta: compare a quantile of one component with the beta's
assert abs(np.quantile(big[:, 0], 0.95) - beta(1 / K, (K - 1) / K).ppf(0.95)) < 0.01
print("all reference-pass checks passed")
