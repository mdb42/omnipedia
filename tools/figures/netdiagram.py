"""Small drawing helpers for network and genome diagrams in the neuroevolution figures.

Used by tools/figures/fixed-topology-neuroevolution.py, neat-augmenting-topologies.py,
speciation-in-neat.py, cppns-and-hyperneat.py, evolutionary-neural-architecture-search.py and
coevolving-soft-robots-with-neat.py. Everything is drawn in data coordinates on an axes with
equal aspect and no frame (call blank(ax) first).
"""
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

from wikifig import C

KIND_COLOR = {
    'input': C.series[0],
    'bias': C.muted,
    'hidden': C.series[2],
    'output': C.series[1],
}


def blank(ax, xlim=None, ylim=None):
    ax.set_aspect('equal')
    ax.axis('off')
    if xlim:
        ax.set_xlim(*xlim)
    if ylim:
        ax.set_ylim(*ylim)


def node(ax, x, y, label, kind='hidden', r=0.32, fs=11, fill=None, ls='-', text_color=None):
    col = KIND_COLOR.get(kind, kind)
    ax.add_patch(Circle((x, y), r, facecolor=fill if fill else C.surface2, edgecolor=col,
                        linewidth=2, linestyle=ls, zorder=3))
    ax.text(x, y, label, ha='center', va='center', fontsize=fs, color=text_color or C.text, zorder=4)


def edge(ax, p, q, color=None, lw=1.6, ls='-', rad=0.0, label=None, label_pos=0.5,
         fs=10, label_offset=(0, 0), shrink=13, label_color=None, alpha=1.0, head=True):
    color = color or C.muted
    arrow = FancyArrowPatch(p, q, arrowstyle='-|>,head_length=6,head_width=3.5' if head else '-',
                            connectionstyle=f'arc3,rad={rad}', color=color, lw=lw, linestyle=ls,
                            shrinkA=shrink, shrinkB=shrink, zorder=2, alpha=alpha,
                            mutation_scale=1)
    ax.add_patch(arrow)
    if label is not None:
        x = p[0] + (q[0] - p[0]) * label_pos + label_offset[0]
        y = p[1] + (q[1] - p[1]) * label_pos + label_offset[1]
        ax.text(x, y, label, ha='center', va='center', fontsize=fs, color=label_color or C.text,
                zorder=5, bbox=dict(boxstyle='round,pad=0.12', facecolor=C.bg, edgecolor='none'))


def box(ax, x, y, w, h, text='', edge_color=None, fill=None, fs=10, text_color=None, ls='-', lw=1.4,
        pad=0.02, weight='normal'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad={pad}',
                                facecolor=fill if fill else C.surface, edgecolor=edge_color or C.grid,
                                linewidth=lw, linestyle=ls, zorder=2))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs,
                color=text_color or C.text, zorder=3, weight=weight)
