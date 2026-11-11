"""Figure for /library/introduction-to-data-wrangling.

Reads tools/experiments/data-science/data/introduction-to-data-wrangling.json
(run tools/experiments/data-science/introduction-to-data-wrangling.py first).
Run:  python tools/figures/introduction-to-data-wrangling.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'introduction-to-data-wrangling'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())

f = D['funnel']
steps = [
    ('DEMO_J: everyone interviewed', f['all'], 'explore'),
    ('joined to BPX_J on SEQN', f['all'], 'enrich'),
    ('aged 18 or over', f['adults'], 'clean'),
    ('examined (exam record present)', f['examined'], 'clean'),
    ('at least one systolic reading', f['kept'], 'clean'),
    ('usable diastolic (zeros set missing)', f['kept'] - D['zeros']['dbp_missing'], 'validate'),
]
fig, ax = new(7.0, 3.6)
ax.grid(False)
for i, (label, n, step) in enumerate(steps):
    y = len(steps) - 1 - i
    ax.barh(y, n, color=C.series[0], height=0.62)
    ax.text(n + 120, y, f'{n:,}', va='center', fontsize=10, color=C.text)
    ax.text(-150, y, label, va='center', ha='right', fontsize=10, color=C.text)
    ax.text(11200, y, step, va='center', ha='left', fontsize=10, color=C.muted)
ax.set_xlim(0, 12300)
ax.set_yticks([])
ax.set_xticks([])
for s in ax.spines.values():
    s.set_visible(False)
ax.set_title('Rows remaining after each step, NHANES 2017-2018', loc='left', fontsize=11, color=C.text)
save(fig, SLUG, 'pipeline-rows.svg')
