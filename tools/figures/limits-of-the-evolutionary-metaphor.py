"""Figure for /wiki/limits-of-the-evolutionary-metaphor.

Data come from tools/experiments/evolution/selection_not_optimizer.py (cooperators and
defectors, b = 0.5, c = 0.1, p0 = 0.99) and selection_dynamics.py (constant fitness,
s = 0.1, p0 = 0.01).

    python tools/figures/limits-of-the-evolutionary-metaphor.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import selection_not_optimizer as sno  # noqa: E402
import selection_dynamics as sd  # noqa: E402

SLUG = 'limits-of-the-evolutionary-metaphor'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def fig_mean_fitness():
    rows = sno.run(0.99, 160)
    t = [r[0] for r in rows]
    fig, (a1, a2) = new(7, 3.4, ncols=2)
    a1.plot(t, [r[1] for r in rows], color=C.series[0], label='cooperators')
    a1.plot(t, [1 - r[1] for r in rows], color=C.series[1], ls='--', label='defectors')
    a1.text(8, 0.86, 'cooperators', color=C.series[0], fontsize=10)
    a1.text(8, 0.1, 'defectors', color=C.series[1], fontsize=10)
    a1.set_xlabel('generation')
    a1.set_ylabel('frequency')
    a1.set_title('who spreads')
    a2.plot(t, [r[4] for r in rows], color=C.series[2], label='frequency-dependent')
    p, w = 0.01, []
    for _ in t:
        w.append(1 + 0.1 * p)
        p = sd.haploid_step(p, 0.1)
    a2.plot(t, w, color=C.series[3], ls='--')
    a2.text(70, 1.29, 'cooperation game:\nmean fitness falls', color=C.series[2], fontsize=10)
    a2.text(98, 1.115, 'constant fitness,\ns = 0.1: w̄ rises', color=C.series[3], fontsize=10)
    a2.set_xlabel('generation')
    a2.set_ylabel('mean fitness w̄')
    a2.set_title('what happens to w̄')
    fig.tight_layout()
    out(fig, 'mean-fitness.svg')


if __name__ == '__main__':
    fig_mean_fitness()
