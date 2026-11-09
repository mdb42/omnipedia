"""Figure for /wiki/no-free-lunch-theorems.

Data come from tools/experiments/evolution/nfl_check.py (all 6,561 functions on three bits
with values 0, 1, 2, and the 743 smooth ones).

    python tools/figures/no-free-lunch-theorems.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import nfl_check as nc  # noqa: E402

SLUG = 'no-free-lunch-theorems'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


ALGS = [('fixed order', nc.run_fixed, '-', 'o'), ('hill climber', nc.run_hill, '--', 's'),
        ('hill descender', lambda f: nc.run_hill(f, -1), ':', '^')]


def curves(functions):
    res = {}
    for name, run, _, _ in ALGS:
        seqs = [run(f) for f in functions]
        res[name] = [sum(nc.best_after(s, m) for s in seqs) / len(functions) for m in range(1, 9)]
    return res


def fig_mean_best():
    sets = [('all 6,561 functions', nc.ALL),
            ('743 smooth functions', [f for f in nc.ALL if nc.smooth(f)])]
    fig, axes = new(7, 3.6, ncols=2)
    for ax, (title, fs) in zip(axes, sets):
        res = curves(fs)
        for k, (name, _, ls_, mk) in enumerate(ALGS):
            ax.plot(range(1, 9), res[name], color=C.series[k], ls=ls_, marker=mk, ms=6 - k,
                    label=name)
            print(title, name, ' '.join(f'{v:.3f}' for v in res[name]))
        ax.set_title(title)
        ax.set_xlabel('evaluations m')
        ax.set_xticks(range(1, 9))
    axes[0].set_ylabel('mean best value after m')
    axes[0].legend(loc='lower right', fontsize=9.5)
    fig.tight_layout()
    out(fig, 'mean-best.svg')


if __name__ == '__main__':
    fig_mean_best()
