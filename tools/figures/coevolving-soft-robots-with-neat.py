"""Figures for /wiki/coevolving-soft-robots-with-neat. Explanatory diagrams only, drawn from the
design the article describes; the body is illustrative, not one the project evolved.

    genome-to-body.svg   an individual: a 5 x 5 voxel body and the controller interface it implies
                         (two sensor inputs per non-empty voxel plus a bias, one output per muscle)
    body-mutation.svg    one body mutation accepted by the connectivity check and one rejected
    pipeline.svg         one generation of the project's loop, as the article lists its parts

Run: python tools/figures/coevolving-soft-robots-with-neat.py
Set WIKIFIG_PREVIEW to a folder to also write PNG previews there.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402
from netdiagram import blank, box, edge  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

SLUG = 'coevolving-soft-robots-with-neat'
PREVIEW = os.environ.get('WIKIFIG_PREVIEW')

# EvoGym voxel types: 0 empty, 1 rigid, 2 soft, 3 horizontal actuator, 4 vertical actuator
TYPES = {1: ('R', 'rigid', C.series[6]), 2: ('S', 'soft', C.series[2]),
         3: ('H', 'horizontal muscle', C.series[1]), 4: ('V', 'vertical muscle', C.series[0])}
BODY = [[1, 1, 0, 1, 1],
        [2, 3, 3, 3, 2],
        [2, 4, 0, 4, 2],
        [4, 2, 0, 2, 4],
        [3, 0, 0, 0, 3]]


def out(fig, name):
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight')
    save(fig, SLUG, name)


def connected(body):
    """4-neighbour flood fill from the first non-empty voxel."""
    cells = [(r, c) for r in range(5) for c in range(5) if body[r][c]]
    if not cells:
        return False
    seen, stack = {cells[0]}, [cells[0]]
    while stack:
        r, c = stack.pop()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (r + dr, c + dc)
            if 0 <= n[0] < 5 and 0 <= n[1] < 5 and body[n[0]][n[1]] and n not in seen:
                seen.add(n)
                stack.append(n)
    return len(seen) == len(cells)


def counts(body):
    voxels = sum(1 for row in body for v in row if v)
    muscles = sum(1 for row in body for v in row if v in (3, 4))
    return voxels, muscles


def draw_body(ax, body, x0=0, y0=0, s=1.0, highlight=None, cross=None, fs=11):
    for r in range(5):
        for c in range(5):
            x, y = x0 + c * s, y0 + (4 - r) * s
            v = body[r][c]
            if v:
                lab, _, col = TYPES[v]
                ax.add_patch(Rectangle((x, y), s, s, facecolor=col, edgecolor=C.bg, lw=1.5, alpha=0.85))
                ax.text(x + s / 2, y + s / 2, lab, ha='center', va='center', fontsize=fs, color='#0f0f13',
                        weight='bold')
            else:
                ax.add_patch(Rectangle((x, y), s, s, facecolor='none', edgecolor=C.grid, lw=1))
            if highlight == (r, c):
                ax.add_patch(Rectangle((x + 0.04, y + 0.04), s - 0.08, s - 0.08, facecolor='none',
                                       edgecolor=C.series[3], lw=3))
            if cross == (r, c):
                ax.add_patch(Rectangle((x + 0.04, y + 0.04), s - 0.08, s - 0.08, facecolor='none',
                                       edgecolor=C.series[7], lw=3, ls='--'))


def legend(ax, x, y, fs=9.5):
    xs = x
    items = [(lab, name, col) for lab, name, col in TYPES.values()] + [('', 'empty', None)]
    for lab, name, col in items:
        if col:
            ax.add_patch(Rectangle((xs, y), 0.4, 0.4, facecolor=col, alpha=0.85))
            ax.text(xs + 0.2, y + 0.2, lab, ha='center', va='center', fontsize=8.5, color='#0f0f13', weight='bold')
        else:
            ax.add_patch(Rectangle((xs, y), 0.4, 0.4, facecolor='none', edgecolor=C.grid))
        ax.text(xs + 0.5, y + 0.2, name, va='center', fontsize=fs)
        xs += 0.8 + 0.2 * len(name) * fs / 9.5


def genome_to_body():
    vox, mus = counts(BODY)
    assert connected(BODY)
    print('body: voxels', vox, 'muscles', mus, 'inputs', 2 * vox, '+ bias; outputs', mus)
    fig, ax = new(7.2, 4.4)
    blank(ax, (-0.2, 14.4), (-1.9, 5.6))
    ax.text(0, 5.25, 'body: a 5 × 5 grid of voxel types', fontsize=10.5)
    draw_body(ax, BODY)
    legend(ax, 0, -0.75)
    # controller interface
    bx = 8.4
    ax.text(bx, 5.25, 'controller: a NEAT genome', fontsize=10.5)
    box(ax, bx, 3.4, 5.8, 1.4, f'{vox} non-empty voxels × 2 sensors\n= {2 * vox} inputs, plus a bias',
        edge_color=C.series[0], fs=9.3)
    box(ax, bx + 0.9, 1.75, 4.0, 1.0, 'hidden nodes and\nconnections (evolved)', edge_color=C.series[2], fs=9.3,
        ls='--')
    box(ax, bx, 0.0, 5.8, 1.1, f'{mus} outputs, one per muscle:\neach sets a target length',
        edge_color=C.series[1], fs=9.3)
    edge(ax, (bx + 2.9, 3.38), (bx + 2.9, 2.8), C.text, shrink=1)
    edge(ax, (bx + 2.9, 1.73), (bx + 2.9, 1.15), C.text, shrink=1)
    edge(ax, (5.15, 3.0), (8.3, 4.1), C.muted, shrink=2, ls='--')
    edge(ax, (8.3, 0.55), (5.15, 1.8), C.muted, shrink=2, ls='--')
    ax.text(6.7, 3.95, 'sensed', fontsize=9.5, color=C.muted, ha='center', rotation=19)
    ax.text(6.7, 0.75, 'actuated', fontsize=9.5, color=C.muted, ha='center', rotation=-20)
    ax.text(0, -1.6, 'Illustrative body. The individual is the pair (body, genome): evaluated, '
            'selected and inherited together.', fontsize=9.5, color=C.muted)
    out(fig, 'genome-to-body.svg')


def body_mutation():
    grown = [row[:] for row in BODY]
    grown[2][2] = 4
    broken = [row[:] for row in BODY]
    broken[3][0] = 0
    assert connected(grown) and not connected(broken)
    v1, m1 = counts(grown)
    v2, m2 = counts(broken)
    print('grown: voxels', v1, 'muscles', m1, '; broken: voxels', v2, 'muscles', m2, 'connected', connected(broken))
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.5))
    titles = ['parent', 'add a vertical muscle:\nconnected, accepted', 'remove a muscle:\nfoot cut off, rejected']
    for ax, b, t, hl, cr in zip(axes, (BODY, grown, broken), titles, (None, (2, 2), None), (None, None, (3, 0))):
        blank(ax, (-0.2, 5.2), (-1.6, 5.4))
        draw_body(ax, b, highlight=hl, cross=cr, fs=10)
        ax.set_title(t, fontsize=10.5)
    vox, mus = counts(BODY)
    axes[0].text(2.5, -0.55, f'{2 * vox} sensor inputs, {mus} outputs', ha='center', fontsize=9.5, color=C.muted)
    axes[1].text(2.5, -0.55, f'+2 inputs, +1 output\n(linked to the bias)', ha='center', fontsize=9.5,
                 color=C.muted, va='top')
    axes[2].text(2.5, -0.55, 'flood fill finds two pieces;\nretry (up to 10 attempts)', ha='center',
                 fontsize=9.5, color=C.muted, va='top')
    out(fig, 'body-mutation.svg')


def pipeline():
    fig, ax = new(7.2, 5.0)
    blank(ax, (0, 14), (0, 10))
    steps = [
        (0.3, 8.0, 'Population of 500 individuals\n(body + NEAT genome)'),
        (7.4, 8.0, 'Evaluate each robot on Walker-v0\nfitness: reward for moving right'),
        (7.4, 5.4, 'Speciate by compatibility distance\nthreshold steered toward 6 species'),
        (7.4, 2.8, 'Select parents: tournaments of 5\namong the top 30% of a species'),
        (0.3, 2.8, 'Crossover: genes by innovation\nnumber; bodies voxel by voxel'),
        (0.3, 5.4, 'Mutate body (1-2 voxels) and\ncontroller; reject broken bodies'),
    ]
    w, h = 6.4, 1.6
    for x, y, t in steps:
        box(ax, x, y, w, h, t, edge_color=C.accent, fs=9.2)
    arrows = [((0.3 + w, 8.8), (7.4, 8.8)), ((7.4 + w / 2, 8.0), (7.4 + w / 2, 5.4 + h)),
              ((7.4 + w / 2, 5.4), (7.4 + w / 2, 2.8 + h)), ((7.4, 3.6), (0.3 + w, 3.6)),
              ((0.3 + w / 2, 2.8 + h), (0.3 + w / 2, 5.4)), ((0.3 + w / 2, 5.4 + h), (0.3 + w / 2, 8.0))]
    for a, b in arrows:
        edge(ax, a, b, C.text, shrink=3)
    ax.text(10.6, 2.4, '3 global elites copied unchanged;\nspecies under 5 generations\nold are protected',
            ha='center', va='top', fontsize=9, color=C.muted)
    ax.text(3.5, 2.4, 'final stage: a scheduler adjusts\nmutation rates and the threshold\nevery generation',
            ha='center', va='top', fontsize=9, color=C.muted)
    ax.text(7.0, 7.4, 'one\ngeneration', ha='center', va='center', fontsize=10, color=C.muted)
    out(fig, 'pipeline.svg')


if __name__ == '__main__':
    genome_to_body()
    body_mutation()
    pipeline()
