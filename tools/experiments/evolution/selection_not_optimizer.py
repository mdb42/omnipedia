"""Selection that lowers mean fitness: frequency-dependent fitness in a cooperation game.

Article: limits-of-the-evolutionary-metaphor.

Two heritable types in a large (deterministic) haploid population. Cooperators pay a cost c
to give a benefit b that is shared at random among the population, so every individual
receives b times the frequency p of cooperators:
    w_C = 1 + b p - c,    w_D = 1 + b p,    wbar = p w_C + (1 - p) w_D = 1 + (b - c) p.
Defectors are fitter than cooperators at every frequency, by exactly c, so selection
p' = p w_C / wbar drives p to 0, and mean fitness falls from 1 + (b - c) p0 to 1.
Worked for b = 0.5, c = 0.1, p0 = 0.99. A second run starts from p0 = 0.5.
Also: what an EA designer would do instead, i.e. maximize wbar over p directly, which
gives p = 1 (all cooperators, wbar = 1.4).
Run: python tools/experiments/evolution/selection_not_optimizer.py
"""
B, COST = 0.5, 0.1


def step(p):
    wc, wd = 1 + B * p - COST, 1 + B * p
    wbar = p * wc + (1 - p) * wd
    return p * wc / wbar, wc, wd, wbar


def run(p0, gens=200):
    rows, p = [], p0
    for t in range(gens + 1):
        nxt, wc, wd, wbar = step(p)
        rows.append((t, p, wc, wd, wbar))
        p = nxt
    return rows


if __name__ == "__main__":
    for p0 in (0.99, 0.5):
        rows = run(p0)
        print(f"b = {B}, c = {COST}, p0 = {p0}:  t, p, w_C, w_D, wbar")
        for t, p, wc, wd, wbar in rows:
            if t in (0, 1, 2, 10, 20, 30, 40, 50, 60, 80, 100, 150, 200):
                print(f"  t={t:3d}  p={p:.4f}  w_C={wc:.4f}  w_D={wd:.4f}  wbar={wbar:.4f}")
        half = next(t for t, p, *_ in rows if p < 0.5) if p0 > 0.5 else 0
        tiny = next(t for t, p, *_ in rows if p < 0.01)
        print(f"  first generation with p < 0.5: {half}; with p < 0.01: {tiny}")
    print(f"mean fitness 1 + (b - c) p is largest at p = 1: {1 + (B - COST):.2f}")
    # Constant fitness: wbar' - wbar = Var(w) / wbar >= 0. Check one step, s = 0.1, p = 0.01.
    s, p = 0.1, 0.01
    wbar = 1 + s * p
    var = s * s * p * (1 - p)
    p1 = p * (1 + s) / wbar
    print(f"constant fitness, s = {s}, p = {p}: wbar = {wbar:.6f}, Var(w) = {var:.7f}, "
          f"wbar + Var/wbar = {wbar + var / wbar:.7f}, wbar next generation = {1 + s * p1:.7f}")
    # Cooperation game, first step from p0 = 0.99: the change in wbar
    p1, wc, wd, w0 = step(0.99)
    print(f"cooperation game, p0 = 0.99: wbar {w0:.6f} -> {1 + (B - COST) * p1:.6f}; "
          f"Var(w)/wbar = {0.99 * 0.01 * COST ** 2 / w0:.7f} (the constant-fitness formula would "
          f"predict a rise)")

    print('\n== Reference pass (Nov 2026)')
    # p' - p = -c p (1 - p)/wbar and wbar' - wbar = (b - c)(p' - p): both negative at every step.
    for t, p, wc, wd, wbar in run(0.99):
        nxt = step(p)[0]
        assert abs((wc - wbar) + COST * (1 - p)) < 1e-15
        assert abs((nxt - p) + COST * p * (1 - p) / wbar) < 1e-15
        wnext = 1 + (B - COST) * nxt
        assert abs((wnext - wbar) - (B - COST) * (nxt - p)) < 1e-15
        assert nxt < p and wnext < wbar
    print("  p and mean fitness fall at each of the 200 generations from p0 = 0.99")
    # Example (a misstated OneMax): counting adjacent differing pairs, n = 8.
    n = 8
    score = lambda s: sum(a != b for a, b in zip(s, s[1:]))
    strings = [format(x, f"0{n}b") for x in range(2 ** n)]
    best = max(map(score, strings))
    winners = sorted(s for s in strings if score(s) == best)
    assert best == n - 1 and winners == ["01010101", "10101010"] and score("1" * n) == 0
    print(f"  differing adjacent pairs, n = {n}: maximum {best}, reached only by {winners}; all ones scores 0")
    print("  all reference-pass assertions hold")
