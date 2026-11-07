"""How the Dirichlet concentration shapes topic mixtures (LDA article). Requires numpy."""
import numpy as np
rng = np.random.default_rng(0); K = 20
for a in (1 / K, 0.5, 1.0, 10.0):
    th = rng.dirichlet([a] * K, size=10000)
    print(f"alpha {a:5.2f}: largest share {np.mean(th.max(1)):.2f} on average; topics above 0.1: {np.mean((th > 0.1).sum(1)):.2f}")
