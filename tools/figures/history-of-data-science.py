"""Figures for /library/history-of-data-science.

Reads tools/experiments/data-science/data/history-of-data-science.json
(run tools/experiments/data-science/history-of-data-science.py first).
Run:  python tools/figures/history-of-data-science.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'history-of-data-science'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def timeline():
    """Vertical timeline in two segments: 1650-1870 compressed, then 1955-2020 to scale."""
    events = D['timeline']
    early = [e for e in events if e[0] < 1900]
    late = [e for e in events if e[0] >= 1900]

    # vertical position (top = 0, downwards): early segment squeezed into 0..3,
    # break, then one unit per 4 years from 1955
    def ypos(year):
        if year < 1900:
            return (year - 1650) / 220 * 3.0
        return 4.4 + (year - 1955) / 4.0

    fig, ax = new(7.0, 7.2)
    ax.axis('off')
    y_end = ypos(2020)
    ax.set_ylim(y_end + 0.4, -0.6)
    ax.set_xlim(0, 10)
    x0 = 1.4
    ax.plot([x0, x0], [ypos(1650), ypos(1870) + 0.35], color=C.muted, lw=1.5)
    ax.plot([x0, x0], [ypos(1955) - 0.35, y_end], color=C.muted, lw=1.5)
    # break marks
    for yb in (ypos(1870) + 0.35, ypos(1955) - 0.35):
        ax.plot([x0 - 0.18, x0 + 0.18], [yb - 0.06, yb + 0.06], color=C.muted, lw=1.2)
    ax.text(x0 - 0.3, (ypos(1870) + ypos(1955)) / 2, '1870 to 1955\nleft out', ha='right', va='center',
            fontsize=9, color=C.muted)

    # label positions: keep labels at least `gap` apart, in order
    gap = 0.62
    placed = []
    for year, label, _ in early + late:
        y = ypos(year)
        if placed and y < placed[-1] + gap:
            y = placed[-1] + gap
        placed.append(y)
    for (year, label, _), yl in zip(early + late, placed):
        y = ypos(year)
        colour = C.series[1] if year < 1900 else C.series[0]
        ax.plot([x0], [y], 'o', color=colour, ms=6, zorder=3)
        ax.plot([x0 + 0.1, 2.3, 2.6], [y, yl, yl], color=C.grid, lw=1)
        ax.text(2.7, yl, f'{year}', ha='left', va='center', fontsize=10, color=C.text, weight='bold')
        ax.text(3.55, yl, label, ha='left', va='center', fontsize=10, color=C.text)
    ax.text(x0 - 0.3, ypos(1730), 'counting\nthe dead', ha='right', va='center', fontsize=9,
            color=C.series[1])
    ax.text(x0 - 0.3, ypos(1985), 'naming the\nfield', ha='right', va='center', fontsize=9,
            color=C.series[0])
    save(fig, SLUG, 'timeline.svg')


timeline()
