"""Figures for the article gp-representations-beyond-trees.

The genotypes are those of tools/experiments/evolution/gp_representations.py, imported from it.

  lgp-dataflow.svg    the seven-instruction linear program: each instruction as a row, arrows
                      from the instruction that last wrote a register to each instruction that
                      reads it; effective instructions solid, structural introns hatched
  cgp-graph.svg       the six-node Cartesian genotype as a graph, active nodes highlighted, and
                      the same genotype with the output gene changed from 6 to 7
  ge-derivation.svg   the derivation tree produced by grammatical evolution's mapping of the
                      14-codon genome, each expansion labelled with the codon that chose it

Run: python tools/figures/gp-representations-beyond-trees.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402
import gp_representations as rep  # noqa: E402

SLUG = 'gp-representations-beyond-trees'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
OPN = {'+': '+', '-': '−', '*': '×'}


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def lgp():
    prog = rep.LGP
    marks = rep.lgp_effective(prog)
    print('  effective:', marks)
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.set_axis_off()
    ax.grid(False)
    n = len(prog)
    y = lambda i: -i  # row i; row 0 is the initial register values
    bx, bw, bh = 1.75, 2.75, 0.6
    ax.add_patch(mpatches.FancyBboxPatch((bx, -bh / 2), bw, bh, boxstyle='round,pad=0.02',
                                         facecolor=C.surface, edgecolor=C.muted, lw=1))
    ax.text(bx + bw / 2, 0, 'start: r0 = x; r1, r2, r3 = 1', ha='center', va='center', fontsize=10,
            color=C.muted)
    last = {'r0': 0, 'r1': 0, 'r2': 0, 'r3': 0}
    arcs = []
    for i, ((d, op, a, b), m) in enumerate(zip(prog, marks), 1):
        col = C.series[0] if m else C.series[1]
        ax.add_patch(mpatches.FancyBboxPatch((bx, y(i) - bh / 2), bw, bh, boxstyle='round,pad=0.02',
                                             facecolor=C.surface2, edgecolor=col, lw=1.8 if m else 1.3,
                                             hatch=None if m else '///', ls='-' if m else '--'))
        ax.text(bx + 0.18, y(i), str(i), ha='left', va='center', fontsize=10, color=C.muted)
        ax.text(bx + bw / 2 + 0.1, y(i), f'{d} := {a} {OPN[op]} {b}', ha='center', va='center',
                fontsize=11, color=C.text)
        ax.text(bx - 0.12, y(i), 'effective' if m else 'structural\nintron', ha='right', va='center',
                fontsize=9.5, color=col)
        for r in dict.fromkeys(x for x in (a, b) if x != '1'):
            src = last[r]
            if src == 0 and r != 'r0':
                continue  # reads an initial 1 (not used in this program)
            arcs.append((src, i, r, m))
        last[d] = i
    arcs.append((last['r0'], n + 1, 'r0', True))  # the output
    arcs.sort(key=lambda a: (a[1] - a[0], a[0]))
    lane0, step = bx + bw + 0.25, 0.28
    used = {}
    for k, (src, dst, r, eff) in enumerate(arcs):
        x = lane0 + k * step
        col = C.series[0] if eff else C.muted
        ls = '-' if eff else (0, (3, 2))
        off = used.get(src, 0)
        used[src] = off + 1
        ys, yd = y(src) - 0.2 + 0.1 * off, y(dst) + (0.12 if dst <= n else 0.3)
        ax.plot([bx + bw + 0.03, x, x], [ys, ys, yd], color=col, lw=1.4 if eff else 1.0, ls=ls)
        if dst <= n:
            ax.annotate('', xy=(bx + bw + 0.05, yd), xytext=(x, yd),
                        arrowprops=dict(arrowstyle='->', color=col, lw=1.4 if eff else 1.0, ls=ls,
                                        shrinkA=0, shrinkB=0))
        ax.text(x + 0.04, (ys + yd) / 2, r, ha='left', va='center', fontsize=8.5, color=col)
    ax.text(lane0 + (len(arcs) - 1) * step, y(n + 1) + 0.05, 'output r0', ha='center', va='top',
            fontsize=10, color=C.series[0])
    ax.set_xlim(0.0, lane0 + len(arcs) * step + 0.3)
    ax.set_ylim(-n - 1.5, 0.5)
    out(fig, 'lgp-dataflow.svg')



def cgp_panel(ax, g, title):
    nodes, outg = rep.cgp_nodes(g)
    active = rep.cgp_active(g)
    pos = {0: (0, 0.9), 1: (0, -0.9)}
    for k in range(len(nodes)):
        pos[k + 2] = (1.3 * (k + 1), 0)
    ax.set_axis_off()
    ax.grid(False)
    ax.set_aspect('equal')
    # edges
    for k, (a, b, f) in enumerate(nodes):
        i = k + 2
        on = i in active
        for src in (a, b):
            x0, y0 = pos[src]
            x1, y1 = pos[i]
            dist = x1 - x0
            rad = 0 if dist <= 1.31 and y0 == y1 else (-0.35 if src % 2 == 0 else 0.35)
            if src in (0, 1):
                rad = 0.25 * (1 if src == 0 else -1) if dist > 1.5 else 0
            ax.annotate('', xy=(x1 - 0.33, y1), xytext=(x0 + 0.3, y0),
                        arrowprops=dict(arrowstyle='->', lw=1.6 if on else 0.9,
                                        color=C.series[0] if on else C.muted,
                                        ls='-' if on else (0, (2, 2)),
                                        connectionstyle=f'arc3,rad={rad}'), zorder=1)
    for i, (x, yv) in pos.items():
        if i < 2:
            lab = 'x' if i == 0 else '1.0'
            ax.add_patch(mpatches.FancyBboxPatch((x - 0.3, yv - 0.25), 0.6, 0.5, boxstyle='round,pad=0.02',
                                                 facecolor=C.surface, edgecolor=C.text, lw=1.2, zorder=2))
            ax.text(x, yv, lab, ha='center', va='center', fontsize=11, color=C.text, zorder=3)
            ax.text(x, yv + (0.45 if i == 0 else -0.45), f'input {i}', ha='center', va='center',
                    fontsize=9, color=C.muted)
            continue
        on = i in active
        f = nodes[i - 2][2]
        ax.add_patch(mpatches.Circle((x, yv), 0.33, facecolor=C.surface2,
                                     edgecolor=C.series[0] if on else C.muted, lw=2 if on else 1,
                                     ls='-' if on else (0, (2, 2)), hatch=None if on else '///', zorder=2))
        ax.text(x, yv, OPN[rep.CGP_FUNCS[f]], ha='center', va='center', fontsize=13,
                color=C.text if on else C.muted, zorder=3)
        ax.text(x, yv - 0.55, f'node {i}', ha='center', va='center', fontsize=9, color=C.muted)
    xo, yo = pos[outg]
    ax.annotate('output', xy=(xo, yo + 0.35), xytext=(xo, 1.45), ha='center', fontsize=10,
                color=C.series[1], arrowprops=dict(arrowstyle='->', color=C.series[1], lw=1.6))
    ax.set_xlim(-0.5, 8.4)
    ax.set_ylim(-1.6, 1.8)
    ax.set_title(title, fontsize=11)


def cgp():
    g = list(rep.CGP)
    h = list(g)
    h[-1] = 7
    print('  active', rep.cgp_active(g), rep.cgp_expr(g), '| output 7:', rep.cgp_active(h), rep.cgp_expr(h))
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 5.6))
    cgp_panel(axes[0], g, 'genotype 0 1 0 | 0 0 2 | 2 0 2 | 3 1 1 | 4 1 0 | 5 6 2 | 6')
    cgp_panel(axes[1], h, 'the same genotype with the output gene changed to 7')
    fig.tight_layout(h_pad=1.0)
    out(fig, 'cgp-graph.svg')


def ge():
    expr, used, steps = rep.ge_decode(rep.GE)
    # rebuild the derivation tree: leftmost expansion order
    tree = {'sym': '<e>', 'kids': [], 'codon': None}
    frontier = [tree]
    for n, codon, nt, k, choice, rhs in steps:
        node = next(f for f in frontier if f['sym'] == nt and not f['kids'] and f.get('open', True))
        # leftmost open nonterminal: frontier is kept in order
        idx = frontier.index(node)
        node['codon'] = (n, codon, k, choice)
        kids = [{'sym': s, 'kids': [], 'codon': None} for s in rhs.split()]
        node['kids'] = kids
        node['open'] = False
        frontier[idx:idx + 1] = [c for c in kids if c['sym'] in rep.GRAMMAR]
    # layout
    xs = [0]

    def lay(nd, d):
        nd['d'] = d
        if not nd['kids']:
            nd['x'] = xs[0]
            xs[0] += 1
        else:
            for c in nd['kids']:
                lay(c, d + 1)
            nd['x'] = (nd['kids'][0]['x'] + nd['kids'][-1]['x']) / 2
    lay(tree, 0)
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    ax.set_axis_off()
    ax.grid(False)
    dy = 0.95

    def draw(nd):
        x, yv = nd['x'], -nd['d'] * dy
        for c in nd['kids']:
            ax.plot([x, c['x']], [yv, -c['d'] * dy], color=C.muted, lw=0.9, zorder=1)
            draw(c)
        nt = nd['sym'] in rep.GRAMMAR
        lab = nd['sym'].replace('<', '‹').replace('>', '›') if nt else OPN.get(nd['sym'], nd['sym'])
        ax.text(x, yv, lab, ha='center', va='center', fontsize=10.5 if nt else 12,
                color=C.text if nt else C.series[3], zorder=3,
                bbox=dict(boxstyle='round,pad=0.2', fc=C.surface2 if nt else C.surface,
                          ec=C.series[0] if nt else C.series[3], lw=1))
        if nd['codon']:
            n, codon, k, choice = nd['codon']
            ax.text(x + 0.42, yv + 0.3, f'#{n}', ha='left', va='center', fontsize=8.5, color=C.series[1],
                    zorder=4)
    draw(tree)
    maxd = max(s for s in [0])
    ax.text(xs[0] - 0.5, -6.2, '#n: codon n chose this expansion', ha='right', fontsize=9.5, color=C.series[1])
    ax.text(xs[0] - 0.5, -6.7, f'leaves read left to right: {expr}', ha='right', fontsize=10, color=C.series[3])
    ax.set_xlim(-0.7, xs[0] - 0.3)
    ax.set_ylim(-8 * dy, 0.6)
    print('  GE phenotype', expr, 'codons', used)
    out(fig, 'ge-derivation.svg')


if __name__ == '__main__':
    lgp()
    cgp()
    ge()
