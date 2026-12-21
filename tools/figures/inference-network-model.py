"""Figure for the inference-network-model article (/library/inference-network-model): the network for
Cranfield query 185 with document 856 observed, and the beliefs propagated through it.

Run with the system python:  python tools/figures/inference-network-model.py [png_dir]
Reads tools/experiments/cranfield/data/infnet_example.json (made by infnet_example.py).
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'inference-network-model'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
EX = json.load(open(ROOT / 'tools/experiments/cranfield/data/infnet_example.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


row = next(r for r in EX['rows'] if r['doc'] == '856')
names = ['experiment', 'studi', 'panel', 'flutter']
H = 0.66
NL = chr(10)


def node(ax, x, y, title, value, ec=C.accent, fc=C.surface2, w=1.6):
    two = NL in title
    h = H * (1.5 if two else 1)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12',
                                fc=fc, ec=ec, lw=1.6, zorder=2))
    ax.text(x, y + (0.2 if two else 0.12), title, ha='center', va='center', fontsize=11, color=C.text,
            zorder=3, linespacing=1.0)
    ax.text(x, y - (0.33 if two else 0.16), value, ha='center', va='center', fontsize=11.5, color=C.text,
            zorder=3, fontweight='bold')
    return h


def edge(ax, a, b, ha=H, hb=H):
    (x0, y0), (x1, y1) = a, b
    ax.add_patch(FancyArrowPatch((x0, y0 - ha / 2), (x1, y1 + hb / 2), arrowstyle='-|>', mutation_scale=13,
                                 lw=1.3, color=C.muted, shrinkA=1, shrinkB=2, zorder=1))


fig, ax = new(7, 6.2)
ax.set_aspect('equal')
ax.axis('off')
D = (4.6, 6.0)
R = {t: (1.15 + 2.3 * i, 4.1) for i, t in enumerate(names)}
Q1, Q2 = (2.3, 2.2), (6.9, 2.2)
I = (4.6, 0.3)
node(ax, *D, 'document 856', 'observed', ec=C.series[3], w=2.4)
for t, b, tf in zip(names, row['bel'], row['tf']):
    edge(ax, D, R[t])
    node(ax, *R[t], t, f'tf {tf}: {b:.3f}', w=2.05)
hq2 = H * 1.5
for t in names:
    edge(ax, R[t], Q1)
for t in ('experiment', 'panel', 'flutter'):
    edge(ax, R[t], Q2, hb=hq2)
node(ax, *Q1, 'q1 = #sum(all four)', f'{row["q1"]:.3f}', w=3.2)
node(ax, *Q2, 'q2 = #and(experiment' + NL + 'panel flutter)', f'{row["q2"]:.3f}', w=3.2)
edge(ax, Q1, I)
edge(ax, Q2, I, ha=hq2)
node(ax, *I, 'I = #sum(q1 q2)', f'{row["I"]:.3f}', ec=C.series[2], w=3.0)
for y, lab in ((6.0, 'document node'), (5.3, 'representation nodes'),
               (2.95, 'query nodes'), (0.3, 'information need')):
    ax.text(0.05, y, lab, fontsize=11, color=C.muted, va='center')
ax.set_xlim(0, 9.2)
ax.set_ylim(-0.15, 6.45)
finish(fig, 'network-query-185.svg')
