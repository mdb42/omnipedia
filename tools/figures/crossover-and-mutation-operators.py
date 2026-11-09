"""Figures for the article crossover-and-mutation-operators.

  binary-crossover.svg   the article's one-point, two-point and uniform examples, cell by cell
  disruption.svg         probability that crossover separates two fixed positions, L = 10
  real-offspring.svg     where a child lands: BLX-0.5 and SBX (eta 2 and 15) for parents 2 and 5,
                         and polynomial mutation of x = 3 in [0, 10] (eta_m 2 and 20)
  permutation-cycles.svg the three cycles of P1 and P2 used by cycle crossover
  mutation-rate.svg      best fitness per generation on OneMax for six bit-flip rates
                         (tools/experiments/evolution/mutation_rate.py)

Also prints the numbers quoted in the article that are computed here: the two-point
disruption formula against enumeration, a Monte Carlo check of the SBX and polynomial-mutation
densities, and the cycle decomposition and cycle-crossover children.

Run: python tools/figures/crossover-and-mutation-operators.py [png_dir]
"""
import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402

SLUG = 'crossover-and-mutation-operators'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# ------------------------------------------------------------------ binary crossover diagram

def binary_crossover():
    A, B = '11010011', '01101100'
    rows = []  # (label, list of (bit, source), cut positions after which a line is drawn)
    rows.append(('A', [(b, 'A') for b in A], []))
    rows.append(('B', [(b, 'B') for b in B], []))

    def make(src):  # src: string of 'A'/'B' for child 1
        c1 = [(A[i] if s == 'A' else B[i], s) for i, s in enumerate(src)]
        c2 = [(B[i] if s == 'A' else A[i], 'B' if s == 'A' else 'A') for i, s in enumerate(src)]
        return c1, c2

    ops = [('One-point crossover, cut after position 3', 'AAABBBBB', [3]),
           ('Two-point crossover, cuts after positions 2 and 6', 'AABBBBAA', [2, 6]),
           ('Uniform crossover, mask 10110010 (1 = child 1 takes A)', 'ABAABBAB', [])]
    fig, ax = new(7, 6.2)
    ax.set_axis_off()
    ax.grid(False)
    y = 0
    cw, ch = 0.62, 0.5
    x0 = 2.3

    def draw_row(y, label, cells, cuts, sub=None):
        ax.text(x0 - 0.25, y + ch / 2, label, ha='right', va='center', fontsize=11, color=C.text)
        for i, (bit, s) in enumerate(cells):
            x = x0 + i * cw
            if s == 'A':
                r = mpatches.Rectangle((x, y), cw - 0.06, ch, facecolor=C.series[0], edgecolor=C.series[0])
            else:
                r = mpatches.Rectangle((x, y), cw - 0.06, ch, facecolor=C.surface2, edgecolor=C.series[1],
                                       hatch='///', linewidth=1.2)
            ax.add_patch(r)
            ax.text(x + (cw - 0.06) / 2, y + ch / 2, bit, ha='center', va='center', fontsize=12,
                    color='white' if s == 'A' else C.text, fontweight='bold')
        for c in cuts:
            xc = x0 + c * cw - 0.03
            ax.plot([xc, xc], [y - 0.08, y + ch + 0.08], color=C.text, lw=1.6, ls='--')
        if sub:
            ax.text(x0 + 8 * cw + 0.15, y + ch / 2, sub, ha='left', va='center', fontsize=11, color=C.muted)

    # positions header
    for i in range(8):
        ax.text(x0 + i * cw + (cw - 0.06) / 2, 0.75, str(i + 1), ha='center', va='center', fontsize=11,
                color=C.muted)
    ax.text(x0 - 0.25, 0.75, 'position', ha='right', va='center', fontsize=11, color=C.muted)
    y = 0
    draw_row(y, 'parent A', rows[0][1], [])
    y -= 0.62
    draw_row(y, 'parent B', rows[1][1], [])
    for name, src, cuts in ops:
        y -= 1.35
        c1, c2 = make(src)
        ax.text(0.3, y + ch + 0.25, name, ha='left', va='center', fontsize=11, color=C.accent)
        draw_row(y, 'child 1', c1, cuts, ''.join(b for b, _ in c1))
        y -= 0.62
        draw_row(y, 'child 2', c2, cuts, ''.join(b for b, _ in c2))
    # legend
    y -= 0.9
    ax.add_patch(mpatches.Rectangle((x0, y), cw - 0.06, ch, facecolor=C.series[0]))
    ax.text(x0 + cw + 0.05, y + ch / 2, 'bit copied from A', va='center', fontsize=11, color=C.text)
    ax.add_patch(mpatches.Rectangle((x0 + 3.2, y), cw - 0.06, ch, facecolor=C.surface2,
                                    edgecolor=C.series[1], hatch='///', linewidth=1.2))
    ax.text(x0 + 3.2 + cw + 0.05, y + ch / 2, 'bit copied from B', va='center', fontsize=11, color=C.text)
    ax.set_xlim(-0.1, x0 + 8 * cw + 1.6)
    ax.set_ylim(y - 0.2, 1.05)
    ax.set_aspect('equal')
    out(fig, 'binary-crossover.svg')


# ------------------------------------------------------------------ disruption vs defining length

def disruption_check(L=10):
    print('Two-point disruption: formula d(L-1-d)/C(L-1,2) against enumeration, L =', L)
    pairs = list(itertools.combinations(range(1, L), 2))
    for d in range(1, L):
        i, j = 0, d  # 0-based positions 1 and 1+d
        sep = sum(1 for c1, c2 in pairs if (c1 <= i < c2) != (c1 <= j < c2))
        formula = d * (L - 1 - d) / len(pairs)
        print(f'  delta={d}: enumeration {sep / len(pairs):.4f}, formula {formula:.4f}, '
              f'one-point {d / (L - 1):.4f}')
        assert abs(sep / len(pairs) - formula) < 1e-12


def disruption():
    L = 10
    d = np.arange(1, L)
    one = d / (L - 1)
    two = d * (L - 1 - d) / ((L - 1) * (L - 2) / 2)
    uni = np.full_like(one, 0.5)
    fig, ax = new(7, 3.8)
    ax.plot(d, one, '-o', color=C.series[0], label='one-point')
    ax.plot(d, two, '--s', color=C.series[1], label='two-point')
    ax.plot(d, uni, ':^', color=C.series[2], label='uniform')
    ax.text(8.6, 0.93, 'one-point', color=C.series[0], ha='right', va='center')
    ax.text(5.0, 0.6, 'two-point', color=C.series[1], ha='center', va='bottom')
    ax.text(1.2, 0.53, 'uniform', color=C.series[2], ha='left', va='bottom')
    ax.set_xlabel('defining length δ (distance between the two fixed positions), L = 10')
    ax.set_ylabel('P(separated)')
    ax.set_xticks(d)
    ax.set_ylim(0, 1.05)
    out(fig, 'disruption.svg')


# ------------------------------------------------------------------ real-valued offspring

def sbx_density(c, p1, p2, eta):
    m, dd = (p1 + p2) / 2, abs(p2 - p1)
    beta = np.maximum(np.abs(2 * (c - m) / dd), 1e-12)
    P = np.where(beta <= 1, 0.5 * (eta + 1) * beta ** eta, 0.5 * (eta + 1) / beta ** (eta + 2))
    return P / dd  # density of one child picked at random from the pair


def sbx_sample(p1, p2, eta, n, rng):
    u = rng.random(n)
    beta = np.where(u <= 0.5, (2 * u) ** (1 / (eta + 1)), (1 / (2 * (1 - u))) ** (1 / (eta + 1)))
    c1 = 0.5 * ((1 + beta) * p1 + (1 - beta) * p2)
    c2 = 0.5 * ((1 - beta) * p1 + (1 + beta) * p2)
    pick = rng.random(n) < 0.5
    return np.where(pick, c1, c2)


def pm_density(xp, x, lo, hi, eta):
    delta = (xp - x) / (hi - lo)
    dens = np.where(np.abs(delta) < 1, 0.5 * (eta + 1) * (1 - np.abs(delta)) ** eta, 0.0)
    return dens / (hi - lo)


def pm_sample(x, lo, hi, eta, n, rng):
    u = rng.random(n)
    delta = np.where(u < 0.5, (2 * u) ** (1 / (eta + 1)) - 1, 1 - (2 * (1 - u)) ** (1 / (eta + 1)))
    return x + delta * (hi - lo)


def real_checks():
    rng = np.random.default_rng(0)
    p1, p2 = 2.0, 5.0
    print('\nSBX child density (one child of the pair, parents 2 and 5): Monte Carlo, 10^6 samples')
    for eta in (2, 15):
        s = sbx_sample(p1, p2, eta, 1_000_000, rng)
        for a, b in ((2.0, 5.0), (1.0, 6.0), (3.0, 4.0)):
            grid = np.linspace(a, b, 20001)
            exact = np.trapezoid(sbx_density(grid, p1, p2, eta), grid)
            mc = np.mean((s >= a) & (s <= b))
            print(f'  eta={eta:2d}: P({a} <= c <= {b}) density {exact:.4f}, sample {mc:.4f}')
    print('  BLX-0.5: P(2 <= c <= 5) = 3/6 = 0.5000; P(child outside the parents) = 0.5000')
    print('\nPolynomial mutation of x = 3 in [0, 10]: share of mutants outside the bounds')
    for eta in (2, 20):
        s = pm_sample(3.0, 0.0, 10.0, eta, 1_000_000, rng)
        # P(x' < 0) = P(delta < -0.3) = 0.5 (0.7)^(eta+1); P(x' > 10) = P(delta > 0.7) = 0.5 (0.3)^(eta+1)
        exact = 0.5 * 0.7 ** (eta + 1) + 0.5 * 0.3 ** (eta + 1)
        print(f'  eta_m={eta:2d}: exact {exact:.4f}, sample {np.mean((s < 0) | (s > 10)):.4f}; '
              f'P(|x\' - x| < 0.5) exact {1 - (1 - 0.05) ** (eta + 1):.4f}')


def real_offspring():
    p1, p2 = 2.0, 5.0
    fig, (ax1, ax2) = new(7, 5.6, nrows=2)
    c = np.linspace(-1.0, 8.0, 4001)
    blx = np.where((c >= 0.5) & (c <= 6.5), 1 / 6, 0.0)
    ax1.plot(c, blx, color=C.series[0], lw=2, ls='-')
    ax1.plot(c, sbx_density(c, p1, p2, 2), color=C.series[1], lw=2, ls='--')
    ax1.plot(c, sbx_density(c, p1, p2, 15), color=C.series[2], lw=2, ls=':')
    for p in (p1, p2):
        ax1.axvline(p, color=C.muted, lw=1)
    ax1.text(1.9, 2.75, 'p₁ = 2', ha='right', va='top', color=C.muted, fontsize=11)
    ax1.text(5.1, 2.75, 'p₂ = 5', ha='left', va='top', color=C.muted, fontsize=11)
    ax1.text(6.6, 0.2, 'BLX-0.5', color=C.series[0], ha='left', va='bottom', fontsize=11)
    ax1.text(5.55, 0.62, 'SBX, η = 2', color=C.series[1], ha='left', va='bottom', fontsize=11)
    ax1.text(4.75, 1.6, 'SBX, η = 15', color=C.series[2], ha='right', va='center', fontsize=11)
    ax1.set_xlim(-1, 8)
    ax1.set_ylim(0, 2.85)
    ax1.set_ylabel('density of a child')
    ax1.set_title('Crossover of the parents 2 and 5', loc='left')
    xp = np.linspace(-8, 14, 4001)
    ax2.axvspan(-8, 0, color=C.surface2)
    ax2.axvspan(10, 14, color=C.surface2)
    ax2.plot(xp, pm_density(xp, 3.0, 0, 10, 2), color=C.series[1], lw=2, ls='--')
    ax2.plot(xp, pm_density(xp, 3.0, 0, 10, 20), color=C.series[2], lw=2, ls=':')
    ax2.axvline(3.0, color=C.muted, lw=1)
    ax2.text(3.3, 1.08, 'x = 3', ha='left', va='top', color=C.muted, fontsize=11)
    ax2.text(-7.6, 0.9, 'outside\nthe bounds', ha='left', va='top', color=C.muted, fontsize=11)
    ax2.text(10.3, 0.9, 'outside\nthe bounds', ha='left', va='top', color=C.muted, fontsize=11)
    ax2.text(5.0, 0.12, 'ηₘ = 2', color=C.series[1], ha='left', fontsize=11)
    ax2.text(4.0, 0.6, 'ηₘ = 20', color=C.series[2], ha='left', fontsize=11)
    ax2.set_xlim(-8, 14)
    ax2.set_ylim(0, 1.1)
    ax2.set_ylabel('density of x′')
    ax2.set_xlabel('value')
    ax2.set_title('Polynomial mutation of x = 3 in [0, 10]', loc='left')
    fig.tight_layout()
    out(fig, 'real-offspring.svg')


# ------------------------------------------------------------------ cycle crossover

P1 = [1, 2, 3, 4, 5, 6, 7, 8, 9]
P2 = [9, 3, 7, 8, 2, 6, 5, 1, 4]


def cycles(p1, p2):
    """Cycles of positions: from position i, go to the position in p1 of the value p2[i]."""
    pos1 = {v: i for i, v in enumerate(p1)}
    seen, out_ = set(), []
    for start in range(len(p1)):
        if start in seen:
            continue
        cyc, i = [], start
        while i not in seen:
            seen.add(i)
            cyc.append(i)
            i = pos1[p2[i]]
        out_.append(cyc)
    return out_


def cycle_crossover(p1, p2):
    """Alternate cycles: child 1 takes cycle 1 from p1, cycle 2 from p2, cycle 3 from p1..."""
    c1, c2 = [None] * len(p1), [None] * len(p1)
    for k, cyc in enumerate(cycles(p1, p2)):
        for i in cyc:
            a, b = (p1[i], p2[i]) if k % 2 == 0 else (p2[i], p1[i])
            c1[i], c2[i] = a, b
    return c1, c2


def cycle_checks():
    cyc = cycles(P1, P2)
    print('\nCycle crossover, P1 =', P1, 'P2 =', P2)
    for k, cy in enumerate(cyc):
        print(f'  cycle {k + 1}: positions {[i + 1 for i in cy]}, values in P1 {[P1[i] for i in cy]}')
    c1, c2 = cycle_crossover(P1, P2)
    print('  children (alternate cycles):', c1, c2)
    # Cicirello's (2023) example: exchanging one cycle
    q1, q2 = [0, 1, 2, 3, 4, 5], [2, 1, 4, 5, 0, 3]
    cq = cycles(q1, q2)
    print('  Cicirello example cycles (values):', [[q1[i] for i in cy] for cy in cq])
    rng = np.random.default_rng(0)
    ok = 0
    for _ in range(10000):
        n = int(rng.integers(3, 12))
        a, b = list(rng.permutation(n)), list(rng.permutation(n))
        x, y = cycle_crossover(a, b)
        ok += sorted(x) == list(range(n)) and sorted(y) == list(range(n)) and \
            all(x[i] in (a[i], b[i]) for i in range(n))
    import operators as ops
    def edges(t):
        return {frozenset((t[i], t[(i + 1) % len(t)])) for i in range(len(t))}
    print('  child | positions equal to P1 | to P2 | tour edges (cyclic, undirected) found in a parent')
    for name, ch in (('PMX', ops.pmx(P1, P2, 3, 7)), ('OX', ops.ox(P1, P2, 3, 7)), ('CX', c1)):
        e1 = sum(x == y for x, y in zip(ch, P1))
        e2 = sum(x == y for x, y in zip(ch, P2))
        inh = len(edges(ch) & (edges(P1) | edges(P2)))
        print(f'  {name} {ch}: {e1} | {e2} | {inh} of 9')
    print(f'  random pairs where both children are permutations with every value from a parent '
          f'at its position: {ok} of 10000')


def permutation_cycles():
    cyc = cycles(P1, P2)
    fig, ax = new(7, 2.9)
    ax.set_axis_off()
    ax.grid(False)
    cw = 0.7
    styles = [(C.series[0], '-', 'cycle 1'), (C.series[1], '--', 'cycle 2'), (C.series[2], ':', 'cycle 3')]
    which = {}
    for k, cy in enumerate(cyc):
        for i in cy:
            which[i] = k
    for row, (lab, perm, y) in enumerate((('P1', P1, 1.2), ('P2', P2, 0.0))):
        ax.text(-0.2, y + 0.25, lab, ha='right', va='center', fontsize=12, color=C.text)
        for i, v in enumerate(perm):
            col, ls, _ = styles[which[i]]
            ax.add_patch(mpatches.Rectangle((i * cw, y), cw - 0.08, 0.5, facecolor=C.surface2,
                                            edgecolor=col, linewidth=2, linestyle=ls))
            ax.text(i * cw + (cw - 0.08) / 2, y + 0.25, str(v), ha='center', va='center',
                    fontsize=12, color=C.text)
            ax.text(i * cw + (cw - 0.08) / 2, y - 0.25 if row else 1.95, str(i + 1) if not row else '',
                    ha='center', va='center', fontsize=11, color=C.muted)
    for i in range(9):
        ax.text(i * cw + (cw - 0.08) / 2, 1.95, str(i + 1), ha='center', va='center', fontsize=11, color=C.muted)
    ax.text(-0.2, 1.95, 'position', ha='right', va='center', fontsize=11, color=C.muted)
    # arrows: from P2 value at position i up to the same value's position in P1
    pos1 = {v: i for i, v in enumerate(P1)}
    for i, v in enumerate(P2):
        j = pos1[v]
        if i == j:
            continue
        col, ls, _ = styles[which[i]]
        ax.annotate('', xy=(j * cw + (cw - 0.08) / 2, 1.18), xytext=(i * cw + (cw - 0.08) / 2, 0.52),
                    arrowprops=dict(arrowstyle='->', color=col, lw=1.4, linestyle=ls))
    for k, (col, ls, lab) in enumerate(styles):
        members = [P1[i] for i in cyc[k]]
        x = 9 * cw + 0.3
        y = 1.5 - 0.6 * k
        ax.plot([x, x + 0.5], [y, y], color=col, lw=2, ls=ls)
        ax.text(x + 0.6, y, f'{lab}: values {{{", ".join(map(str, sorted(members)))}}}', va='center',
                fontsize=11, color=C.text)
    ax.set_xlim(-0.9, 9 * cw + 4.2)
    ax.set_ylim(-0.15, 2.15)
    ax.set_aspect('equal')
    out(fig, 'permutation-cycles.svg')


# ------------------------------------------------------------------ mutation rate experiment

def mutation_rate():
    import mutation_rate as mr
    hist = mr.history()
    gens = np.arange(mr.G + 1)
    fig, ax = new(7, 4.4)
    styles = ['-', '--', '-', '-.', ':', '--']
    label_pos = {'0': (300, 'right', -3), '0.5/L': (60, 'right', 1), '1/L': (150, 'left', -4),
                 '2/L': (300, 'right', 3.5), '5/L': (300, 'right', -5), '10/L': (300, 'right', -5)}
    for k, (lab, _) in enumerate(mr.RATES):
        h = hist[lab]
        q1, med, q3 = np.percentile(h, [25, 50, 75], axis=0)
        col = C.series[k]
        ax.fill_between(gens, q1, q3, color=col, alpha=0.18, linewidth=0)
        ax.plot(gens, med, color=col, ls=styles[k], lw=1.8)
        x, ha, dy = label_pos[lab]
        ax.text(x, med[min(x, mr.G)] + dy, f'pₘ = {lab}', color=col, ha=ha, va='center', fontsize=11)
    ax.set_xlim(0, mr.G)
    ax.set_ylim(55, 101)
    ax.set_xlabel('generation')
    ax.set_ylabel('best in population (OneMax, L = 100)')
    out(fig, 'mutation-rate.svg')
    for lab, _ in mr.RATES:
        print(f'  {lab}: median best at generation 300 = {np.median(hist[lab][:, -1])}')


if __name__ == '__main__':
    disruption_check()
    real_checks()
    cycle_checks()
    binary_crossover()
    disruption()
    real_offspring()
    permutation_cycles()
    mutation_rate()
