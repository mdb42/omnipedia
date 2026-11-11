"""Figure for /library/cleaning-data.

Reads tools/experiments/data-science/data/cleaning-data.json
(run tools/experiments/data-science/cleaning-data.py first).
Run:  python tools/figures/cleaning-data.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'cleaning-data'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())

METHODS = ['complete cases', 'mean imputation', 'regression imputation', 'stochastic regression']
MECH = ['MCAR', 'MAR', 'MNAR']
STATS = [('mean', 'Mean systolic (mm Hg)'), ('sd', 'Standard deviation'), ('r', 'Correlation with age')]
MARK = ['o', 's', '^', 'D']

fig, axes = new(7.4, 3.9, ncols=3, sharey=True)
for ax, (stat, title) in zip(axes, STATS):
    truth = D['truth'][stat]
    ax.axvline(truth, color=C.muted, lw=1.2, ls='--')
    ax.text(truth, -1.3, 'complete data', fontsize=8.5, color=C.muted, ha='center', va='bottom')
    for mi, mech in enumerate(MECH):
        for k, meth in enumerate(METHODS):
            s = D['sim'][mech][meth][stat]
            y = mi * 5 + k
            ax.plot([s['q1'], s['q3']], [y, y], color=C.series[k], lw=2)
            ax.plot(s['med'], y, marker=MARK[k], color=C.series[k], ms=6, lw=0,
                    label=meth if (stat == 'mean' and mi == 0) else None)
    ax.set_title(title, loc='left', fontsize=10, pad=14)
    ax.grid(axis='y', visible=False)
axes[0].set_yticks([1.5, 6.5, 11.5], MECH)
axes[0].set_ylim(14.6, -1.4)
fig.legend(loc='lower center', ncol=4, fontsize=9, bbox_to_anchor=(0.5, -0.06), handlelength=1)
fig.tight_layout()
save(fig, SLUG, 'missing-data-remedies.svg')
