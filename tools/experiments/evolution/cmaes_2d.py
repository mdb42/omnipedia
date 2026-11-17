"""CMA-ES in two dimensions, step by step: the Python twin of the cma-es-2d demo.

Article: cma-es (the worked generation, the snapshot figure, and the demo check).

The algorithm is the one in cmaes.py (Hansen 2016, Appendix A, positive weights only) for
n = 2, so lambda = 6 and mu = 3. It is written out with plain floats so that the browser demo
app/static/wiki/demos/cma-es-2d.js can do exactly the same arithmetic:
  * random numbers come from mulberry32(seed), the 32-bit generator used by the site's demos;
    a standard normal is sqrt(-2 ln(1 - u1)) cos(2 pi u2) from two consecutive uniforms
    (Box-Muller, cosine branch only); a generation draws z_1, ..., z_lambda in that order,
    first coordinate first;
  * the eigendecomposition of the 2 x 2 matrix C is computed in closed form (eig2 below);
  * ranking is a stable sort by f (ties keep sampling order).
Switches, used by the demo: rank_one (c_1 = 0 when off), rank_mu (c_mu = 0 when off) and
csa (sigma fixed when off).

Functions (minimized), with the demo's starting points:
  ellipse     f = u^2 + 100 v^2, where (u, v) are the coordinates of x in axes rotated by
              30 degrees: u = x1 cos 30 + x2 sin 30, v = -x1 sin 30 + x2 cos 30.
              Condition number 100. m0 = (-2, 2), sigma0 = 1.
  rosenbrock  f = 100 (x2 - x1^2)^2 + (1 - x1)^2, m0 = (-1.2, 1), sigma0 = 0.5.
  sphere      f = x1^2 + x2^2, m0 = (2, 2), sigma0 = 1.

Run: python tools/experiments/evolution/cmaes_2d.py
  prints the first generation on the ellipse with seed 1 in full (every intermediate value of
  the article's worked example), then a summary of 60 generations of each function, which
  the demo must reproduce (node tools/experiments/evolution/cmaes_2d_check.js compares them).
"""
import math

ANGLE = math.pi / 6
KAPPA = 100.0
FUNCS = {
    "ellipse": {"m0": (-2.0, 2.0), "sigma0": 1.0},
    "rosenbrock": {"m0": (-1.2, 1.0), "sigma0": 0.5},
    "sphere": {"m0": (2.0, 2.0), "sigma0": 1.0},
}


def f_value(name, x):
    x1, x2 = x
    if name == "ellipse":
        c, s = math.cos(ANGLE), math.sin(ANGLE)
        u = c * x1 + s * x2
        v = -s * x1 + c * x2
        return u * u + KAPPA * v * v
    if name == "rosenbrock":
        return 100 * (x2 - x1 * x1) ** 2 + (1 - x1) ** 2
    return x1 * x1 + x2 * x2


def mulberry32(seed):
    a = seed & 0xFFFFFFFF

    def imul(x, y):
        return (x * y) & 0xFFFFFFFF

    def r():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = a
        t = imul(t ^ (t >> 15), t | 1)
        t ^= (t + imul(t ^ (t >> 7), t | 61)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    return r


def normal(r):
    u1 = r()
    u2 = r()
    return math.sqrt(-2 * math.log(1 - u1)) * math.cos(2 * math.pi * u2)


def eig2(C):
    """Eigendecomposition of a symmetric 2 x 2 matrix [[a, b], [b, c]].
    Returns (B, D) with B = [[b11, b12], [b21, b22]] (columns are unit eigenvectors) and
    D = (sqrt(l1), sqrt(l2)), l1 >= l2."""
    a, b, c = C[0][0], C[0][1], C[1][1]
    mean = (a + c) / 2
    h = math.sqrt(((a - c) / 2) ** 2 + b * b)
    l1, l2 = mean + h, mean - h
    if b == 0:
        if a >= c:
            v1 = (1.0, 0.0)
        else:
            v1 = (0.0, 1.0)
    else:
        vx, vy = l1 - c, b
        nv = math.hypot(vx, vy)
        v1 = (vx / nv, vy / nv)
    v2 = (-v1[1], v1[0])
    B = [[v1[0], v2[0]], [v1[1], v2[1]]]
    return B, (math.sqrt(max(l1, 0.0)), math.sqrt(max(l2, 0.0)))


class CMA2:
    def __init__(self, name, seed, rank_one=True, rank_mu=True, csa=True):
        n = 2
        self.name = name
        self.n = n
        self.r = mulberry32(seed)
        self.lam = 4 + int(math.floor(3 * math.log(n)))      # 6
        self.mu = self.lam // 2                              # 3
        raw = [math.log((self.lam + 1) / 2) - math.log(i + 1) for i in range(self.mu)]
        s = sum(raw)
        self.raw = raw
        self.w = [v / s for v in raw]
        self.mueff = 1 / sum(v * v for v in self.w)
        me = self.mueff
        self.cs = (me + 2) / (n + me + 5)
        self.ds = 1 + 2 * max(0.0, math.sqrt((me - 1) / (n + 1)) - 1) + self.cs
        self.cc = (4 + me / n) / (n + 4 + 2 * me / n)
        c1 = 2 / ((n + 1.3) ** 2 + me)
        cmu = min(1 - c1, 2 * (0.25 + me + 1 / me - 2) / ((n + 2) ** 2 + me))
        self.c1 = c1 if rank_one else 0.0
        self.cmu = cmu if rank_mu else 0.0
        self.csa = csa
        self.chiN = math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
        self.m = list(FUNCS[name]["m0"])
        self.sigma = FUNCS[name]["sigma0"]
        self.C = [[1.0, 0.0], [0.0, 1.0]]
        self.B = [[1.0, 0.0], [0.0, 1.0]]
        self.D = (1.0, 1.0)
        self.ps = [0.0, 0.0]
        self.pc = [0.0, 0.0]
        self.g = 0
        self.evals = 0

    def step(self):
        """One generation. Returns a dict with every intermediate value."""
        n, lam, mu = self.n, self.lam, self.mu
        B, D, m, sigma = self.B, self.D, self.m, self.sigma
        Z, Y, X, F = [], [], [], []
        for k in range(lam):
            z = (normal(self.r), normal(self.r))
            dz = (D[0] * z[0], D[1] * z[1])
            y = (B[0][0] * dz[0] + B[0][1] * dz[1], B[1][0] * dz[0] + B[1][1] * dz[1])
            x = (m[0] + sigma * y[0], m[1] + sigma * y[1])
            Z.append(z)
            Y.append(y)
            X.append(x)
            F.append(f_value(self.name, x))
        self.evals += lam
        order = sorted(range(lam), key=lambda k: F[k])         # stable
        sel = order[:mu]
        yw = [sum(self.w[i] * Y[sel[i]][j] for i in range(mu)) for j in range(n)]
        m_old = list(m)
        self.m = [m[j] + sigma * yw[j] for j in range(n)]
        # C^(-1/2) yw = B D^-1 B^T yw, with B and D from before the update
        bt = (B[0][0] * yw[0] + B[1][0] * yw[1], B[0][1] * yw[0] + B[1][1] * yw[1])
        bt = (bt[0] / D[0], bt[1] / D[1])
        cy = (B[0][0] * bt[0] + B[0][1] * bt[1], B[1][0] * bt[0] + B[1][1] * bt[1])
        self.g += 1
        a = math.sqrt(self.cs * (2 - self.cs) * self.mueff)
        self.ps = [(1 - self.cs) * self.ps[j] + a * cy[j] for j in range(n)]
        nps = math.hypot(self.ps[0], self.ps[1])
        sigma_old = sigma
        if self.csa:
            self.sigma = sigma * math.exp((self.cs / self.ds) * (nps / self.chiN - 1))
        hs = 1 if nps / math.sqrt(1 - (1 - self.cs) ** (2 * self.g)) < (1.4 + 2 / (n + 1)) * self.chiN else 0
        ac = math.sqrt(self.cc * (2 - self.cc) * self.mueff)
        self.pc = [(1 - self.cc) * self.pc[j] + hs * ac * yw[j] for j in range(n)]
        delta = (1 - hs) * self.cc * (2 - self.cc)
        keep = 1 + self.c1 * delta - self.c1 - self.cmu
        rank_mu = [[sum(self.w[i] * Y[sel[i]][r] * Y[sel[i]][c] for i in range(mu)) for c in range(n)] for r in range(n)]
        rank_one = [[self.pc[r] * self.pc[c] for c in range(n)] for r in range(n)]
        C_old = [row[:] for row in self.C]
        Cn = [[keep * C_old[r][c] + self.c1 * rank_one[r][c] + self.cmu * rank_mu[r][c] for c in range(n)] for r in range(n)]
        Cn[0][1] = Cn[1][0] = (Cn[0][1] + Cn[1][0]) / 2
        self.C = Cn
        self.B, self.D = eig2(Cn)
        return {"Z": Z, "Y": Y, "X": X, "F": F, "order": order, "sel": sel, "yw": yw, "m_old": m_old,
                "m": list(self.m), "Cinvsqrt_yw": cy, "ps": list(self.ps), "nps": nps, "sigma_old": sigma_old,
                "sigma": self.sigma, "hs": hs, "pc": list(self.pc), "rank_mu": rank_mu, "rank_one": rank_one,
                "keep": keep, "C_old": C_old, "C": Cn, "B": self.B, "D": self.D}


def fmt_v(v, d=4):
    return "(" + ", ".join(f"{x:.{d}f}" for x in v) + ")"


def fmt_m(M, d=4):
    return "[" + "; ".join(fmt_v(r, d) for r in M) + "]"


def worked():
    es = CMA2("ellipse", 1)
    print("Parameters, n = 2:")
    print(f"  lambda = {es.lam}, mu = {es.mu}")
    print("  raw weights ln((lambda+1)/2) - ln i:", fmt_v(es.raw))
    print("  weights:", fmt_v(es.w), " sum", sum(es.w))
    print(f"  mu_eff = {es.mueff:.4f}")
    print(f"  c_sigma = {es.cs:.4f}, d_sigma = {es.ds:.4f}, c_c = {es.cc:.4f}, c_1 = {es.c1:.4f}, c_mu = {es.cmu:.4f}")
    print(f"  E|N(0,I)| approx = {es.chiN:.4f} (exact {math.sqrt(2) * math.gamma(1.5) / math.gamma(1):.4f})")
    print(f"  sqrt(c_sigma (2 - c_sigma) mu_eff) = {math.sqrt(es.cs * (2 - es.cs) * es.mueff):.4f}")
    print(f"  sqrt(c_c (2 - c_c) mu_eff) = {math.sqrt(es.cc * (2 - es.cc) * es.mueff):.4f}")
    print(f"  h_sigma threshold (1.4 + 2/(n+1)) E|N| = {(1.4 + 2 / 3) * es.chiN:.4f}")
    print(f"  m0 = {fmt_v(es.m)}, f(m0) = {f_value('ellipse', es.m):.4f}, sigma0 = {es.sigma}")
    d = es.step()
    print("\nGeneration 1 on the ellipse, seed 1 (C = I, so y = z):")
    for k in range(es.lam):
        rank = d["order"].index(k) + 1
        print(f"  k={k + 1}: z = {fmt_v(d['Z'][k])}, x = {fmt_v(d['X'][k])}, f = {d['F'][k]:.3f}, rank {rank}")
    print("  selected (best first):", [k + 1 for k in d["sel"]])
    print("  <y>_w =", fmt_v(d["yw"]))
    print("  new mean m =", fmt_v(d["m"]), f" f(m) = {f_value('ellipse', d['m']):.4f}")
    print("  C^-1/2 <y>_w =", fmt_v(d["Cinvsqrt_yw"]))
    print("  p_sigma =", fmt_v(d["ps"]), f" |p_sigma| = {d['nps']:.4f}, ratio to E|N| = {d['nps'] / es.chiN:.4f}")
    print(f"  sigma: {d['sigma_old']} -> {d['sigma']:.4f} (factor {d['sigma'] / d['sigma_old']:.4f})")
    print(f"  h_sigma = {d['hs']} (|p_sigma| / sqrt(1 - (1 - c_sigma)^2) = {d['nps'] / math.sqrt(1 - (1 - es.cs) ** 2):.4f})")
    print("  p_c =", fmt_v(d["pc"]))
    print("  rank-one matrix p_c p_c^T =", fmt_m(d["rank_one"]))
    print("  rank-mu matrix sum w_i y_i y_i^T =", fmt_m(d["rank_mu"]))
    print(f"  keep factor 1 - c_1 - c_mu = {d['keep']:.4f}")
    print("  new C =", fmt_m(d["C"]))
    print("  eigenvectors (columns) B =", fmt_m(d["B"]), " D =", fmt_v(d["D"]))
    lead = math.degrees(math.atan2(d["B"][1][0], d["B"][0][0]))
    print(f"  principal axis angle = {lead:.1f} degrees, axis ratio D1/D2 = {d['D'][0] / d['D'][1]:.4f}")
    # Contributions to the change of C, by entry
    print("  contributions: c_1 p_c p_c^T =", fmt_m([[es.c1 * v for v in row] for row in d["rank_one"]]),
          " c_mu sum =", fmt_m([[es.cmu * v for v in row] for row in d["rank_mu"]]))


def summary(name, seed=1, gens=60, **kw):
    es = CMA2(name, seed, **kw)
    out = []
    for g in range(gens):
        es.step()
        out.append((es.g, es.evals, f_value(name, es.m), es.sigma, es.D[0] / es.D[1]))
    return es, out


def angle_deg(es):
    a = math.degrees(math.atan2(es.B[1][0], es.B[0][0]))
    return (a + 90) % 180 - 90


def reference_pass():
    """Numbers added to the article by the reference pass (default parameters for n = 10)."""
    print('\n== Reference pass (Nov 2026)')
    n, lam, mu = 10, 10, 5
    raw = [math.log((lam + 1) / 2) - math.log(i) for i in range(1, mu + 1)]
    w = [v / sum(raw) for v in raw]
    sq = [v * v for v in w]
    mueff = 1 / sum(sq)
    print("   w^2 =", " ".join(f"{v:.4f}" for v in sq), f"sum {sum(sq):.4f}, mu_eff {mueff:.3f}")
    assert [f"{v:.3f}" for v in w] == ["0.456", "0.271", "0.162", "0.085", "0.026"]
    assert [f"{v:.4f}" for v in sq] == ["0.2082", "0.0733", "0.0263", "0.0073", "0.0007"]
    assert f"{sum(sq):.4f}" == "0.3157" and f"{mueff:.3f}" == "3.167"
    cc = (4 + mueff / n) / (n + 4 + 2 * mueff / n)
    c1 = 2 / ((n + 1.3) ** 2 + mueff)
    cmu = min(1 - c1, 2 * (0.25 + mueff + 1 / mueff - 2) / ((n + 2) ** 2 + mueff))
    cs = (mueff + 2) / (n + mueff + 5)
    assert f"{cc:.4f}" == "0.2950" and f"{cmu:.5f}" == "0.02355" and f"{cs:.4f}" == "0.2844"
    # stationary path under a constant step: p = (a / c) y, longer than sqrt(mu_eff) y by sqrt((2 - c) / c)
    a = math.sqrt(cc * (2 - cc) * mueff)
    p = 0.0
    for _ in range(200):
        p = (1 - cc) * p + a * 1.0
    gain = p / math.sqrt(mueff)
    print(f"   constant step: path / normalized step = {gain:.4f}; sqrt((2 - c_c) / c_c) = {math.sqrt((2 - cc) / cc):.4f}")
    assert abs(gain - math.sqrt((2 - cc) / cc)) < 1e-9 and f"{gain:.2f}" == "2.40"
    assert 1 / math.sqrt(cc) <= gain < math.sqrt(2 / cc)
    # variance recursion v <- (1 - c)^2 v + c (2 - c): fixed point 1, v_g = 1 - (1 - c)^(2g) from v_0 = 0
    v = 0.0
    for g in range(1, 41):
        v = (1 - cs) ** 2 * v + cs * (2 - cs)
        assert abs(v - (1 - (1 - cs) ** (2 * g))) < 1e-12
    # from p_sigma = 0 the path is shorter than stationary for a few multiples of 1 / c_sigma generations
    horizon = round(3 / cs)
    print(f"   path variance from p = 0: after 1 generation {1 - (1 - cs) ** 2:.3f}, "
          f"after {horizon} (3 / c_sigma) {1 - (1 - cs) ** (2 * horizon):.4f}")
    assert 1 - (1 - cs) ** 2 < 0.5 and 1 - (1 - cs) ** (2 * horizon) > 0.99
    # worked generation (n = 2, seed 1): direction of the mean's step against the long axis of the new C
    d = CMA2("ellipse", 1).step()
    step_angle = math.degrees(math.atan2(d["yw"][1], d["yw"][0]))
    axis_angle = (math.degrees(math.atan2(d["B"][1][0], d["B"][0][0])) + 90) % 180 - 90
    print(f"   worked generation: mean step at {step_angle:.1f} degrees, long axis of the new C at {axis_angle:.1f}")
    assert f"{step_angle:.1f}" == "-34.8" and f"{axis_angle:.0f}" == "-36" and abs(step_angle - axis_angle) < 1.5
    # decay of old information in the rank-mu update after 1 / c_mu generations
    decay = (1 - cmu) ** (1 / cmu)
    print(f"   (1 - c_mu)^(1 / c_mu) = {decay:.3f}; 1/e = {math.exp(-1):.3f}")
    assert f"{decay:.3f}" == "0.364" and decay < math.exp(-1) < 0.37
    print("   all reference-pass checks passed")


if __name__ == "__main__":
    worked()
    print()
    for name in FUNCS:
        es, out = summary(name)
        for g, ev, fm, sg, ratio in out:
            if g in (1, 5, 10, 20, 30, 40, 60):
                print(f"{name:10s} g={g:3d} evals={ev:4d} f(m)={fm:.6e} sigma={sg:.6e} axis ratio={ratio:.4f}")
        print(f"{name:10s} principal axis angle after 60 generations: {angle_deg(es):.2f} degrees")
    # generations to f(m) <= 1e-8, all switches, seed 1, ellipse and rosenbrock
    for name in ("ellipse", "rosenbrock", "sphere"):
        for kw in ({}, {"rank_one": False}, {"rank_mu": False}, {"csa": False}):
            es = CMA2(name, 1, **kw)
            hit = None
            for g in range(1, 2001):
                es.step()
                if f_value(name, es.m) <= 1e-8:
                    hit = g
                    break
            print(f"{name:10s} {str(kw):22s} generations to f(m) <= 1e-8: {hit}")
    reference_pass()
