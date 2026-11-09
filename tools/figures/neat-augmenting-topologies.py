"""Figures for /wiki/neat-augmenting-topologies.

    genome-and-network.svg   the article's six-gene genome as gene boxes, and the network it expresses
    structural-mutations.svg add connection and add node, each as genome and network before and after
    crossover-alignment.svg  the parents of Stanley and Miikkulainen's Figure 4 lined up by innovation
                             number, each gene classed as matching, disjoint or excess, and the
                             children for equal and for unequal fitness
    growth.svg               hidden nodes per genome over generations on XOR, 30 seeds
    xor-solutions.svg        the solutions found with seeds 1 and 2
    evaluations-100.svg      evaluations to solve XOR over 100 seeds, against the paper's mean

Data: tools/experiments/evolution/neat.py, neat_worked.py (growth, winners) and the 100-seed
experiment of neat_xor.py (Part 2), rerun here.
Run: python tools/figures/neat-augmenting-topologies.py   (a few minutes)
Set WIKIFIG_PREVIEW to a folder to also write PNG previews there.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
from netdiagram import blank, node, edge, box  # noqa: E402
import neat  # noqa: E402
import neat_worked  # noqa: E402

SLUG = 'neat-augmenting-topologies'
PREVIEW = os.environ.get('WIKIFIG_PREVIEW')


def out(fig, name):
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight')
    save(fig, SLUG, name)


def gene(ax, x, y, innov, src, dst, enabled=True, edge_color=None, w=0.9, h=1.0, note=None, fs=10,
         note_fs=None):
    col = edge_color or C.muted
    box(ax, x, y, w, h, '', edge_color=col, ls='-' if enabled else '--', pad=0.0,
        fill=C.surface if enabled else C.bg)
    ax.text(x + w / 2, y + h * 0.78, str(innov), ha='center', va='center', fontsize=fs, color=C.muted)
    ax.text(x + w / 2, y + h * 0.47, f'{src}→{dst}', ha='center', va='center', fontsize=fs + 0.5,
            color=C.text if enabled else C.muted)
    if not enabled or note:
        ax.text(x + w / 2, y + h * 0.17, note or 'off', ha='center', va='center', fontsize=note_fs or fs - 1,
                color=C.series[7] if not enabled else C.muted)


def draw_net(ax, pos, conns, kinds, labels=None, weight_labels=False, fs=10, r=0.3, new_edges=(), new_nodes=()):
    """conns: list of (src, dst, enabled[, weight]); kinds: {id: kind}."""
    for c in conns:
        s, d, en = c[0], c[1], c[2]
        if not en:
            edge(ax, pos[s], pos[d], C.muted, lw=1.0, ls=(0, (2, 3)), alpha=0.7, shrink=11)
            continue
        col = C.series[3] if (s, d) in new_edges else C.text
        edge(ax, pos[s], pos[d], col, lw=2.2 if (s, d) in new_edges else 1.4, shrink=11)
    for n, (x, y) in pos.items():
        lab = labels.get(n, str(n)) if labels else str(n)
        kind = kinds[n]
        node(ax, x, y, lab, kind, r=r, fs=fs,
             fill=C.surface2 if n not in new_nodes else '#3a3010')


# --------------------------------------------------------------------------- figure 1

def genome_and_network():
    fig = plt.figure(figsize=(7.2, 3.4))
    ax = fig.add_axes([0.0, 0.0, 0.62, 1.0])
    blank(ax, (-0.1, 7.0), (-0.9, 2.6))
    genes = [(1, 1, 4, True), (2, 2, 4, False), (3, 3, 4, True), (4, 2, 5, True), (5, 5, 4, True),
             (6, 1, 5, True)]
    ax.text(0.0, 2.25, 'Node genes', fontsize=10.5, color=C.text)
    for i, (n, kind) in enumerate([(1, 'input'), (2, 'input'), (3, 'input'), (4, 'output'), (5, 'hidden')]):
        box(ax, i * 1.15, 1.15, 1.0, 0.85, '', edge_color=neat_kind_color(kind), pad=0.0)
        ax.text(i * 1.15 + 0.5, 1.72, f'node {n}', ha='center', fontsize=9.5)
        ax.text(i * 1.15 + 0.5, 1.38, kind, ha='center', fontsize=9.5, color=neat_kind_color(kind))
    ax.text(0.0, 0.7, 'Connection genes (innovation, in→out)', fontsize=10.5, color=C.text)
    for i, (k, s, d, en) in enumerate(genes):
        gene(ax, i * 1.15, -0.55, k, s, d, en, w=1.0, h=1.05)
    ax2 = fig.add_axes([0.64, 0.02, 0.36, 0.96])
    blank(ax2, (-0.6, 3.0), (-0.6, 3.4))
    pos = {1: (0, 0), 2: (1.2, 0), 3: (2.4, 0), 5: (0.6, 1.4), 4: (1.2, 2.8)}
    kinds = {1: 'input', 2: 'input', 3: 'input', 4: 'output', 5: 'hidden'}
    draw_net(ax2, pos, [(s, d, en) for _, s, d, en in genes], kinds)
    ax2.text(1.95, 1.55, '2→4\ndisabled', fontsize=9, color=C.muted, ha='left')
    out(fig, 'genome-and-network.svg')


def neat_kind_color(kind):
    return {'input': C.series[0], 'output': C.series[1], 'hidden': C.series[2], 'bias': C.muted}[kind]


# --------------------------------------------------------------------------- figure 2

def structural_mutations():
    fig = plt.figure(figsize=(7.2, 6.4))
    base = [(1, 1, 4, True), (2, 2, 4, False), (3, 3, 4, True), (4, 2, 5, True), (5, 5, 4, True),
            (6, 1, 5, True)]
    pos = {1: (0, 0), 2: (1.2, 0), 3: (2.4, 0), 5: (0.6, 1.4), 4: (1.2, 2.8)}
    kinds = {1: 'input', 2: 'input', 3: 'input', 4: 'output', 5: 'hidden', 6: 'hidden'}
    add_conn = base + [(7, 3, 5, True)]
    add_node = [(k, s, d, (False if k == 3 else en)) for k, s, d, en in base] + [(7, 3, 6, True), (8, 6, 4, True)]
    pos_node = dict(pos)
    pos_node[6] = (2.1, 1.4)
    rows = [('Add connection 3→5 (new innovation 7)', add_conn, pos, {(3, 5)}, set()),
            ('Add node 6 on connection 3→4 (gene 3 disabled; new innovations 7 and 8)', add_node,
             pos_node, {(3, 6), (6, 4)}, {6})]
    for r, (title, after, p_after, new_e, new_n) in enumerate(rows):
        y0 = 0.52 - r * 0.5
        fig.text(0.01, y0 + 0.44, title, fontsize=11, color=C.text)
        # genome strip, after the mutation
        axg = fig.add_axes([0.0, y0, 0.6, 0.36])
        blank(axg, (-0.1, 9.4), (-0.3, 3.2))
        axg.text(0, 2.75, 'before', fontsize=10, color=C.muted)
        for i, (k, s, d, en) in enumerate(base):
            gene(axg, i * 1.12, 1.55, k, s, d, en, w=1.0, h=1.05)
        axg.text(0, 1.15, 'after', fontsize=10, color=C.muted)
        for i, (k, s, d, en) in enumerate(after):
            changed = k > 6 or (k == 3 and r == 1)
            gene(axg, i * 1.12, -0.05, k, s, d, en, w=1.0, h=1.05,
                 edge_color=C.series[3] if changed else None)
        axn = fig.add_axes([0.62, y0 - 0.02, 0.38, 0.42])
        blank(axn, (-0.6, 3.0), (-0.6, 3.3))
        draw_net(axn, p_after, [(s, d, en) for _, s, d, en in after], kinds, new_edges=new_e, new_nodes=new_n)
    out(fig, 'structural-mutations.svg')


# --------------------------------------------------------------------------- figure 3

def crossover_alignment():
    p1 = {1: (1, 4, True), 2: (2, 4, False), 3: (3, 4, True), 4: (2, 5, True), 5: (5, 4, True), 8: (1, 5, True)}
    p2 = {1: (1, 4, True), 2: (2, 4, False), 3: (3, 4, True), 4: (2, 5, True), 5: (5, 4, False),
          6: (5, 6, True), 7: (6, 4, True), 9: (3, 5, True), 10: (1, 6, True)}
    kind = {}
    cut = min(max(p1), max(p2))
    for k in range(1, 11):
        if k in p1 and k in p2:
            kind[k] = 'matching'
        elif k > cut:
            kind[k] = 'excess'
        else:
            kind[k] = 'disjoint'
    kcol = {'matching': C.series[0], 'disjoint': C.series[3], 'excess': C.series[4]}
    fig, ax = new(7.4, 5.6)
    blank(ax, (-2.5, 10.1), (-6.8, 2.9))
    w = 0.94
    H = 1.2
    FS = 12
    rows = [('parent 1', p1, 1.1), ('parent 2', p2, -0.3)]
    for lab, p, y in rows:
        ax.text(-0.15, y + 0.6, lab, ha='right', va='center', fontsize=11.5)
        for k in range(1, 11):
            x = k - 1
            if k in p:
                s, d, en = p[k]
                gene(ax, x, y, k, s, d, en, w=w, h=H, fs=FS, edge_color=kcol[kind[k]])
    for name, (a, b) in [('matching', (1, 5)), ('disjoint', (6, 8)), ('excess', (9, 10))]:
        ax.plot([a - 1 + 0.05, b - 1 + w - 0.05], [-0.55, -0.55], color=kcol[name], lw=2)
        ax.text((a - 1 + b - 1 + w) / 2, -0.82, name, ha='center', va='center', fontsize=11.5, color=kcol[name])
    ax.text(-0.15, -0.7, 'kind', ha='right', va='center', fontsize=11.5, color=C.muted)
    ax.plot([cut - 1 + w + 0.04] * 2, [-0.95, 2.4], color=C.muted, lw=1, ls=':')
    ax.text(cut - 1 + w + 0.1, 2.38, "parent 1's largest\ninnovation number", fontsize=10.5, color=C.muted,
            va='top', ha='left')
    # children
    child_rows = [
        ('child, equal\nfitness (paper)', {k: (p1.get(k) or p2.get(k)) for k in range(1, 11)}, -2.55),
        ('child, parent 1\nfitter', {k: (p1.get(k) or p2.get(k)) for k in range(1, 11)
                                     if k in p1}, -4.5),
    ]
    for lab, ch, y in child_rows:
        ax.text(-0.15, y + 0.6, lab, ha='right', va='center', fontsize=11)
        for k, (s, d, en) in sorted(ch.items()):
            x = k - 1
            src = '1 or 2' if kind[k] == 'matching' else ('1' if k in p1 else '2')
            if k == 1:
                ax.text(-0.15, y - 0.27, 'from parent', ha='right', va='center', fontsize=10, color=C.muted)
            off = (k in p1 and not p1[k][2]) or (k in p2 and not p2[k][2])
            gene(ax, x, y, k, s, d, not off, w=w, h=H, fs=FS, edge_color=kcol[kind[k]],
                 note='75%' if off else None, note_fs=10.5)
            ax.text(x + w / 2, y - 0.27, src, ha='center', va='center', fontsize=9.5, color=C.muted)
    ax.text(-2.4, -5.25, "Matching genes come from either parent at random. Disjoint and excess genes come\n"
            "from the fitter parent; with equal fitness the paper's figure keeps all of them.\n"
            "A gene disabled in either parent is disabled in the child with probability 0.75\n"
            "(dashed box marked 75%).", fontsize=10.5, color=C.muted, va='top')
    out(fig, 'crossover-alignment.svg')


# --------------------------------------------------------------------------- figure 4

def growth():
    runs = neat_worked.growth_runs(range(30))
    G = 100
    gens = np.arange(1, G + 1)

    def med(key):
        vals, n = [], []
        for g in gens:
            v = [r[key][g - 1] for r in runs if len(r[key]) >= g]
            vals.append(np.median(v) if len(v) >= 3 else np.nan)
            n.append(len(v))
        return np.array(vals), np.array(n)

    mh, n = med('mean_hidden')
    bh, _ = med('best_hidden')
    me, _ = med('mean_enabled')
    fig, ax = new(7, 3.7)
    ax.plot(gens, mh, color=C.series[0], label='population mean')
    ax.step(gens, bh, where='mid', color=C.series[1], ls='--', label="best genome")
    ax.set_xlabel('generation')
    ax.set_ylabel('hidden nodes per genome\n(median over runs still going)')
    ax.text(12, 3.35, 'population mean', color=C.series[0], fontsize=10)
    ax.text(40, 1.45, 'best genome of the generation', color=C.series[1], fontsize=10)
    for g in (1, 25, 50, 100):
        ax.text(g, -0.95, f'{n[g - 1]} runs', ha='center', fontsize=9, color=C.muted)
    ax.set_ylim(-1.2, 5.5)
    ax.set_xlim(0, G)
    ax.axhline(0, color=C.grid, lw=0.8)
    print('growth: runs left at 1, 25, 50, 100:', n[0], n[24], n[49], n[99])
    print('mean hidden at 10, 25, 50, 100:', mh[9], mh[24], mh[49], mh[99])
    print('mean enabled at 1, 10, 25, 50:', me[0], me[9], me[24], me[49])
    out(fig, 'growth.svg')


# --------------------------------------------------------------------------- figure 5

def depth_layout(w):
    en = [(c.src, c.dst) for c in w.conns.values() if c.enabled]
    nodes = set(w.nodes)
    depth = {n: 0 for n, t in w.nodes.items() if t in ('input', 'bias')}
    changed = True
    while changed:
        changed = False
        for s, d in en:
            if s in depth and w.nodes[d] == 'hidden':
                nd = depth[s] + 1
                if depth.get(d, -1) < nd:
                    depth[d] = nd
                    changed = True
    maxd = max([depth[n] for n in nodes if w.nodes[n] == 'hidden' and n in depth] + [0])
    for n, t in w.nodes.items():
        if t == 'output':
            depth[n] = maxd + 1
    return depth


def draw_solution(ax, w, title, label_weights, colw=1.25):
    """Inputs on the left (x1, x2, bias from top), output on the right, hidden nodes in
    columns by depth, alternating above and below the middle row."""
    depth = depth_layout(w)
    used = {c.src for c in w.conns.values() if c.enabled} | {c.dst for c in w.conns.values() if c.enabled}
    pos = {0: (0, 2), 1: (0, 1), 2: (0, 0)}
    hidden = sorted((n for n, t in w.nodes.items() if t == 'hidden' and n in used), key=lambda n: (depth[n], n))
    for i, n in enumerate(hidden):
        pos[n] = (depth[n] * colw, 2.85 if i % 2 == 0 else -0.85)
    maxd = max([depth[n] for n in hidden] + [0])
    pos[3] = ((maxd + 1) * colw, 1)
    names = {0: 'x1', 1: 'x2', 2: 'bias', 3: 'out'}
    for c in sorted(w.conns.values(), key=lambda c: c.innov):
        if not c.enabled:
            continue
        pos_w = c.weight >= 0
        col = C.series[0] if pos_w else C.series[1]
        edge(ax, pos[c.src], pos[c.dst], col, lw=0.8 + 0.7 * abs(c.weight), ls='-' if pos_w else (0, (4, 2)),
             shrink=12, label=f'{c.weight:.2f}' if label_weights else None,
             label_pos=(0.72 if c.src == 2 else 0.6) if c.dst == 3 else 0.3, fs=9)
    for n, (x, y) in pos.items():
        node(ax, x, y, names.get(n, ''), w.nodes[n], r=0.3, fs=9)
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.set_xlim(min(xs) - 0.6, max(xs) + 0.6)
    ax.set_ylim(min(ys) - 0.6, max(ys) + 0.6)
    ax.set_title(title, fontsize=10.5)


def xor_solutions():
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.6))
    for ax, seed, lw in zip(axes, (1, 2), (True, False)):
        r = neat.run_xor(seed)
        wg = r.winner
        outs = wg.activate(neat.XOR_X)[:, 0]
        blank(ax)
        draw_solution(ax, wg, f'seed {seed}: {wg.hidden_count()} hidden, {wg.enabled_count()} connections,\n'
                              f'generation {r.generations}', lw, colw=2.6 if seed == 1 else 1.4)
        ax.text(0.5, -0.04, 'outputs ' + ', '.join(f'{v:.2f}' for v in outs), transform=ax.transAxes,
                ha='center', fontsize=9.5, color=C.muted)
    out(fig, 'xor-solutions.svg')


# --------------------------------------------------------------------------- figure 6

def _run100(seed):
    r = neat.run_xor(seed)
    return r.solved, r.evaluations


def evaluations_100():
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(_run100, range(100)))
    ok = sorted(e for s, e in res if s)
    print('100 seeds: solved', len(ok), 'median', np.median(ok), 'mean', np.mean(ok), 'max', max(ok),
          'within 4,755:', sum(e <= 4755 for e in ok), 'within 13,459:', sum(e <= 13459 for e in ok))
    fig, ax = new(7, 3.5)
    xs = [100] + ok + [150000]
    ys = [0] + list(range(1, len(ok) + 1)) + [len(ok)]
    ax.step(xs, ys, where='post', color=C.series[0])
    ax.axvline(4755, color=C.series[1], ls='--', lw=1.4)
    ax.text(4755 * 0.93, 88, 'paper: mean 4,755', color=C.series[1], ha='right', fontsize=10)
    ax.axvline(13459, color=C.series[1], ls=':', lw=1.4)
    ax.text(13459 * 1.07, 8, "paper's slowest\nrun: 13,459", color=C.series[1], ha='left', fontsize=10)
    med = float(np.median(ok))
    ax.plot([med], [50], 'o', color=C.series[0])
    ax.text(med * 1.08, 47, f'median {med:,.0f}', color=C.series[0], fontsize=10, va='top')
    ax.set_xscale('log')
    ax.set_xlim(700, 150000)
    ax.set_ylim(0, 102)
    ax.set_xlabel('evaluations to solve XOR (log scale)')
    ax.set_ylabel('runs solved (of 100)')
    out(fig, 'evaluations-100.svg')


if __name__ == '__main__':
    genome_and_network()
    structural_mutations()
    crossover_alignment()
    growth()
    xor_solutions()
    evaluations_100()
