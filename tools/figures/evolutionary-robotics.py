"""Figures for /wiki/evolutionary-robotics.

1. sims-genotype.svg: a directed-graph genotype in the style of Sims (1994, section 2 and
   Fig. 1) and the body it grows into, expanded by the procedure described there.
2. crawler-gait.svg and reality-gap.svg: the toy crawler of
   tools/experiments/evolution/reality_gap.py (re-run here: 30 runs per condition).

Run: python tools/figures/evolutionary-robotics.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import reality_gap as rg  # noqa: E402

SLUG = 'evolutionary-robotics'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


# ---------- Sims-style genotype and its expansion ----------

GENOTYPE = {
    # node: (size w x h, recursive limit, connections)
    # connection: (child, attach (side), reflected?, terminal_only?)
    'segment': ((1.0, 0.7), 4, [('segment', 'front', False, False),
                                ('leg', 'left', False, False),
                                ('leg', 'right', True, False),
                                ('head', 'front', False, True)]),
    'leg': ((0.7, 0.22), 2, [('leg', 'out', False, False)]),
    'head': ((0.55, 0.55), 1, []),
}


def expand(node, counts, depth=0):
    """Phenotype tree from the genotype graph: follow connections from the root; a node may
    be instanced at most its recursive limit times along a path; a terminal-only connection
    is followed only by the last instance of its node in a recursive chain."""
    counts = dict(counts)
    counts[node] = counts.get(node, 0) + 1
    size, limit, conns = GENOTYPE[node]
    last = counts[node] == limit
    kids = []
    for child, side, refl, term in conns:
        if term and not last:
            continue
        if child == node and last:
            continue
        if counts.get(child, 0) >= GENOTYPE[child][1] and child == node:
            continue
        kids.append((side, refl, expand(child, counts if child == node else {}, depth + 1)))
    return (node, kids)


def count_parts(tree):
    return 1 + sum(count_parts(k) for _, _, k in tree[1])


def draw_tree(ax, tree, x, y, sign=1, cols=None):
    """Top view: segments go along +x, legs out along +-y."""
    node, kids = tree
    w, h = GENOTYPE[node][0]
    col = cols[node]
    if node == 'leg':
        ax.add_patch(Rectangle((x - h / 2, y if sign > 0 else y - w), h, w, fc=col, ec=C.bg, lw=1.0))
    else:
        ax.add_patch(Rectangle((x, y - h / 2), w, h, fc=col, ec=C.bg, lw=1.0))
    for side, refl, child in kids:
        if node == 'segment':
            if side == 'front':
                draw_tree(ax, child, x + w + 0.05, y, 1, cols)
            elif side == 'left':
                draw_tree(ax, child, x + w / 2, y + h / 2 + 0.03, 1, cols)
            else:
                draw_tree(ax, child, x + w / 2, y - h / 2 - 0.03, -1, cols)
        elif node == 'leg':
            draw_tree(ax, child, x, y + sign * (w + 0.03), sign, cols)


def fig_sims():
    cols = {'segment': C.series[0], 'leg': C.series[2], 'head': C.series[3]}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.4), gridspec_kw={'width_ratios': [1, 1.25]})
    for ax in (a1, a2):
        ax.axis('off')
        ax.set_aspect('equal')
    # genotype graph
    a1.set_xlim(0, 6)
    a1.set_ylim(0, 5.2)
    nodes = {'segment': (1.8, 3.4), 'leg': (4.5, 3.4), 'head': (1.8, 0.9)}
    labels = {'segment': 'segment\nlimit 4', 'leg': 'leg\nlimit 2', 'head': 'head\nlimit 1'}
    for n, (x, y) in nodes.items():
        a1.add_patch(FancyBboxPatch((x - 0.8, y - 0.45), 1.6, 0.9, boxstyle='round,pad=0.03',
                                    fc=C.surface2, ec=cols[n], lw=1.8))
        a1.text(x, y, labels[n], ha='center', va='center', fontsize=10, color=C.text)

    def arr(p, q, rad, label, lx, ly, ls='-'):
        a1.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=12, lw=1.3, color=C.text,
                                     connectionstyle=f'arc3,rad={rad}', ls=ls))
        a1.text(lx, ly, label, fontsize=9.6, color=C.text, ha='center')
    arr((1.4, 3.86), (2.2, 3.86), -1.6, 'self: next segment', 1.8, 4.85)
    arr((2.6, 3.55), (3.7, 3.55), -0.25, 'left', 3.15, 3.95)
    arr((2.6, 3.25), (3.7, 3.25), 0.25, 'right (reflected)', 3.55, 2.45)
    arr((4.9, 3.86), (5.3, 3.5), -1.8, 'self', 5.55, 4.4)
    arr((1.8, 2.95), (1.8, 1.36), 0.0, '', 0, 0, ls='--')
    a1.text(1.7, 2.1, 'terminal\nonly', fontsize=9.6, color=C.text, ha='right', va='center')
    a1.set_title('Genotype: directed graph', fontsize=11)
    # phenotype
    tree = expand('segment', {})
    n = count_parts(tree)
    draw_tree(a2, tree, 0.0, 0.0, 1, cols)
    a2.set_xlim(-0.2, 4.9)
    a2.set_ylim(-2.0, 2.0)
    a2.set_title(f'Phenotype: {n} parts (top view)', fontsize=11)
    fig.tight_layout(w_pad=0.5)
    out(fig, 'sims-genotype.svg')
    print(f'Sims-style genotype: 3 nodes expand to {n} parts')
    print(f'  with one recursive limit raised by one: {limit_variants()}')


def limit_variants():
    """Part counts when one node's recursive limit is raised by one (the article's check)."""
    res = {}
    for name in ('leg', 'segment'):
        size, limit, conns = GENOTYPE[name]
        GENOTYPE[name] = (size, limit + 1, conns)
        res[f'{name} limit {limit + 1}'] = count_parts(expand('segment', {}))
        GENOTYPE[name] = (size, limit, conns)
    return res


# ---------- crawler ----------

def fig_crawler(results, real):
    G = results['nominal'][0]
    rm = results['nominal'][2]
    i = int(np.argsort(rm)[len(rm) // 2])   # the run with the median reality score
    g = G[i:i + 1]
    tr_n, tr_r = [], []
    one = (np.ones((1, 3)), np.ones((1, 3)), np.ones(1), np.zeros(1))
    vn = rg.simulate(g, *one, trace=tr_n)
    ms, mus, ks, ts = real
    # the "real" robot whose velocity is the median for this gait (rank 50 of 100)
    allr = rg.simulate(np.repeat(g, 100, axis=0), ms, mus, ks, ts)
    j = int(np.argsort(allr)[50])
    vr = rg.simulate(g, ms[j:j + 1], mus[j:j + 1], ks[j:j + 1], ts[j:j + 1], trace=tr_r)
    f, a1, a2, p2 = rg.decode(g)
    t = np.arange(1, len(tr_n) + 1) * 0.01
    Xn = 100 * np.array(tr_n)[:, 0, :]
    Xr = 100 * np.array(tr_r)[:, 0, :]
    cn = (Xn * (rg.M0 * np.ones(3))).sum(1) / (3 * rg.M0) - 100 * rg.L00
    wr = rg.M0 * ms[j]
    cr = (Xr * wr).sum(1) / wr.sum() - (100 * np.array([0.0, rg.L00, 2 * rg.L00]) * wr).sum() / wr.sum()
    print(f'Crawler figure: run {i}, f = {f[0]:.2f} Hz, A1 = {a1[0]:.3f}, A2 = {a2[0]:.3f}, '
          f'phase {np.degrees(p2[0]):.0f} deg; nominal {vn[0]:.2f} cm/s, real robot {j} {vr[0]:.2f} cm/s; '
          f'centre of mass at 10 s: nominal {cn[-1]:.1f} cm, real {cr[-1]:.1f} cm; '
          f'at 2 s: nominal {cn[199]:.1f} cm, real {cr[199]:.1f} cm')
    fig, (ax, az) = plt.subplots(1, 2, figsize=(7.0, 3.5), gridspec_kw={'width_ratios': [1.15, 1]})
    ax.axvspan(rg.T0, rg.T, color=C.surface2, lw=0)
    ax.plot(t, cn / 100, color=C.series[0], lw=1.8, ls='-')
    ax.plot(t, cr / 100, color=C.series[1], lw=1.8, ls='--')
    ax.text(6.3, cn[629] / 100 + 0.9, f'nominal simulator\n{vn[0]:.0f} cm/s', color=C.series[0],
            fontsize=10, ha='right', va='bottom')
    ax.text(7.0, cr[699] / 100 - 0.6, f'one "real" robot\n{vr[0]:.0f} cm/s', color=C.series[1],
            fontsize=10, ha='left', va='top')
    ax.text(6.0, 0.25, 'fitness window, 2 to 10 s', color=C.muted, fontsize=9.6, ha='center')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, None)
    ax.set_xlabel('time (s)')
    ax.set_ylabel('centre of mass position (m)')
    ax.set_title('Ten seconds of crawling', fontsize=11)
    # zoom: the three masses of the nominal robot over one second
    lo, hi = 500, 600
    base = Xn[lo - 1, 0]
    for k, ls in zip(range(3), ('-', '--', ':')):
        az.plot(t[lo:hi], Xn[lo:hi, k] - base, color=C.series[k], ls=ls, lw=1.5)
        az.text(t[hi - 1] + 0.02, Xn[hi - 1, k] - base, f'mass {k + 1}', color=C.series[k],
                fontsize=10, va='center')
    az.set_xlim(t[lo], t[hi - 1] + 0.27)
    az.set_xlabel('time (s)')
    az.set_ylabel('position (cm)')
    az.set_title('Nominal robot, 5 to 6 s', fontsize=11)
    fig.tight_layout()
    out(fig, 'crawler-gait.svg')


def fig_gap(results, real):
    """Velocity against gait frequency (both amplitudes at 30%, springs in phase) in the nominal
    simulator and on the 100 "real" robots, with the evolved frequencies marked below."""
    ms, mus, ks, ts = real
    u1 = np.linspace(0, 1, 91)                      # f from 0.5 to 5 Hz in steps of 0.05
    nf = len(u1)
    U = np.column_stack([u1, np.ones(nf), np.ones(nf), np.zeros(nf)])
    vn = rg.simulate(U, np.ones((nf, 3)), np.ones((nf, 3)), np.ones(nf), np.zeros(nf))
    V = rg.simulate(np.repeat(U, 100, axis=0), np.tile(ms, (nf, 1)), np.tile(mus, (nf, 1)),
                    np.tile(ks, nf), np.tile(ts, nf)).reshape(nf, 100)
    f = rg.decode(U)[0]
    vm, p10, p90 = V.mean(1), np.percentile(V, 10, axis=1), np.percentile(V, 90, axis=1)
    i, j = int(np.argmax(vn)), int(np.argmax(vm))
    print(f'Gap figure: nominal peak {vn[i]:.1f} cm/s at {f[i]:.2f} Hz; reality mean peak '
          f'{vm[j]:.1f} cm/s at {f[j]:.2f} Hz; reality mean at the nominal peak {vm[i]:.1f}; '
          f'nominal at 2.0 Hz {vn[30]:.1f}, reality mean at 2.0 Hz {vm[30]:.1f}')
    fig, ax = new(7.0, 4.0)
    ax.fill_between(f, p10, p90, color=C.series[1], alpha=0.18, lw=0)
    ax.plot(f, vn, color=C.series[0], lw=1.8, ls='-')
    ax.plot(f, vm, color=C.series[1], lw=1.8, ls='--')
    ax.text(f[i] - 0.12, vn[i] + 2, 'nominal simulator', color=C.series[0], fontsize=10,
            ha='right', va='bottom')
    ax.text(0.6, 88, 'mean of 100 "real" robots\n(band: 10th to 90th percentile)',
            color=C.series[1], fontsize=10, ha='left', va='top')
    marks = {'nominal': ('o', C.series[0], 'nominal'), 'noisy': ('s', C.series[1], 'noisy'),
             'noisy+lag': ('^', C.series[2], 'noisy + lag')}
    for k, (cond, (mk, col, lab)) in enumerate(marks.items()):
        fe = rg.decode(results[cond][0])[0]
        y = -12 - 12 * k
        ax.scatter(fe, np.full(len(fe), y), marker=mk, s=22, color=col, alpha=0.7, lw=0)
        ax.text(0.55, y, f'evolved, {lab}', color=C.text, fontsize=9.6, va='center')
    ax.axhline(0, color=C.grid, lw=0.8)
    ax.set_xlim(0.5, 5.0)
    ax.set_ylim(-42, 128)
    ax.set_yticks(range(0, 121, 20))
    ax.set_xlabel('gait frequency f (Hz)')
    ax.set_ylabel('mean velocity, 2 to 10 s (cm/s)')
    fig.tight_layout()
    out(fig, 'reality-gap.svg')


def run_experiment():
    seeds = list(range(30))
    ms, mus, ks, _ = rg.draw_robots(np.random.default_rng(12345), 100, 0.75, 1.25, 0.6, 1.4, 0.75, 1.25)
    real = (ms, mus, ks, np.full(100, rg.TAU_LAG))
    results = {}
    for cond in rg.CONDS:
        G = np.array(rg.run_condition(cond, seeds))
        sim = rg.simulate(G, np.ones((30, 3)), np.ones((30, 3)), np.ones(30), np.zeros(30))
        d = rg.simulate(np.repeat(G, 100, axis=0), np.tile(ms, (30, 1)), np.tile(mus, (30, 1)),
                        np.tile(ks, 30), np.tile(real[3], 30)).reshape(30, 100)
        results[cond] = (G, sim, d.mean(1))
        print(f'  {cond}: sim median (cm/s) {np.median(sim):.2f}, reality median {np.median(d.mean(1)):.2f}')
    return results, real


if __name__ == '__main__':
    fig_sims()
    results, real = run_experiment()
    fig_crawler(results, real)
    fig_gap(results, real)
