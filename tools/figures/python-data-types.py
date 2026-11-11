"""Figures for /library/python-data-types.

A diagram of names bound to objects, for the three statements a = [120, 135]; b = a,
b.append(150) and b = b + [160]. The states drawn are the ones printed by
tools/experiments/data-science/python-and-jupyter.py ("Names and objects").
Run:  python tools/figures/python-data-types.py
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'python-data-types'


def names_objects():
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.2))
    steps = [
        ('a = [120, 135]\nb = a', {'a': 0, 'b': 0}, [[120, 135]]),
        ('b.append(150)', {'a': 0, 'b': 0}, [[120, 135, 150]]),
        ('b = b + [160]', {'a': 0, 'b': 1}, [[120, 135, 150], [120, 135, 150, 160]]),
    ]
    for ax, (code, binds, objs) in zip(axs, steps):
        ax.set_xlim(0, 6.6)
        ax.set_ylim(0, 4)
        ax.axis('off')
        ax.text(0.1, 3.75, code, va='top', fontsize=10.5, family='DejaVu Sans Mono', color=C.text)
        oy = {0: 2.0, 1: 0.6}
        for k, vals in enumerate(objs):
            cw = 0.82
            w = cw * len(vals)
            x0 = 1.9
            ax.add_patch(FancyBboxPatch((x0, oy[k]), w, 0.62, boxstyle='round,pad=0.03,rounding_size=0.06',
                                        facecolor=C.surface2, edgecolor=C.series[0 if k == 0 else 1], linewidth=1.5))
            for i, v in enumerate(vals):
                ax.text(x0 + cw * (i + 0.5), oy[k] + 0.31, str(v), ha='center', va='center', fontsize=9.5)
                if i:
                    ax.plot([x0 + cw * i] * 2, [oy[k] + 0.06, oy[k] + 0.56], color=C.muted, linewidth=0.8)
            ax.text(x0 + w + 0.1, oy[k] + 0.31, 'list', va='center', fontsize=9, color=C.muted)
        ny = {'a': 2.55, 'b': 1.55}
        for name, k in binds.items():
            ax.text(0.45, ny[name], name, ha='center', va='center', fontsize=12, family='DejaVu Sans Mono',
                    bbox=dict(boxstyle='round,pad=0.25', facecolor='none', edgecolor=C.muted))
            ax.add_patch(FancyArrowPatch((0.75, ny[name]), (1.85, oy[k] + 0.31), arrowstyle='-|>',
                                         mutation_scale=12, color=C.accent, linewidth=1.3))
        same = len(set(binds.values())) == 1
        ax.text(0.1, 0.15, 'a is b: ' + ('True' if same else 'False'), fontsize=9.5,
                family='DejaVu Sans Mono', color=C.muted)
    save(fig, SLUG, 'names-and-objects.svg')


if __name__ == '__main__':
    names_objects()
