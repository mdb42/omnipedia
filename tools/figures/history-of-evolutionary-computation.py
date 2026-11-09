"""Figure for /wiki/history-of-evolutionary-computation: a timeline of the schools.

Every event and year is one stated in the article and taken from its references.

    python tools/figures/history-of-evolutionary-computation.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'history-of-evolutionary-computation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# lane name, colour, marker, events (year, label, row); row > 0 above the lane, < 0 below,
# |row| = 2 puts the label one step further out
LANES = [
    ('Early\nproposals', C.muted, 'o', [
        (1948, 'Turing', 1), (1955, 'Box', -1), (1957, 'Fraser', 1),
        (1958, 'Friedberg', -2), (1962, 'Bremermann', 2)]),
    ('Evolution\nstrategies', C.series[0], 's', [
        (1964, '(1+1) rule', 1), (1973, 'Rechenberg book', -1),
        (1975, 'Schwefel: (μ+λ), (μ,λ)', 2)]),
    ('Evolutionary\nprogramming', C.series[1], '^', [
        (1962, 'L. Fogel', 1), (1966, 'Fogel, Owens, Walsh', -1)]),
    ('Genetic\nalgorithms', C.series[2], 'D', [
        (1962, 'Holland: theory', 1), (1975, 'Holland book; De Jong', -1),
        (1989, 'Goldberg', 1)]),
    ('Genetic\nprogramming', C.series[3], 'v', [
        (1985, 'Cramer', 1), (1992, 'Koza', -1)]),
    ('One field', C.accent, 'o', [
        (1985, 'ICGA', 1), (1990, 'PPSN', -1), (1993, 'EC journal', 2),
        (1997, 'IEEE TEVC', -2), (1999, 'GECCO, CEC', 1)]),
    ('Since the\nmerger', C.series[4], 'P', [
        (2001, 'CMA-ES', 1), (2002, 'NSGA-II', -1), (2017, 'ES for RL', 1),
        (2025, 'AlphaEvolve', -1)]),
]
OFF = {1: 0.15, 2: 0.37, -1: -0.15, -2: -0.37}


def fig_timeline():
    fig, ax = new(7.4, 7.8)
    n = len(LANES)
    ax.axvspan(1985, 1999, color=C.accent, alpha=0.08, lw=0)
    ax.text(1992, n - 0.45, 'schools merge\n1985 to 1999', ha='center', va='top', fontsize=9.5,
            color=C.accent)
    for k, (name, col, mk, events) in enumerate(LANES):
        y = n - 1 - k
        years = [e[0] for e in events]
        ax.plot([min(years), max(years)], [y, y], color=col, lw=2.2, alpha=0.7, zorder=1)
        for yr, lab, row in events:
            ax.plot(yr, y, marker=mk, color=col, ms=8, mec=C.bg, mew=0.8, zorder=3, ls='none')
            ax.text(yr, y + OFF[row], lab, ha='center',
                    va='bottom' if row > 0 else 'top', fontsize=9, color=C.text)
            if abs(row) == 2:
                ax.plot([yr, yr], [y, y + OFF[row] * 0.9], color=C.muted, lw=0.7, zorder=0)
        ax.text(1939, y, name, ha='right', va='center', fontsize=10, color=col)
    ax.set_xlim(1940, 2032)
    ax.set_ylim(-0.75, n - 0.3)
    ax.set_yticks([])
    ax.spines['left'].set_visible(False)
    ax.grid(axis='y', visible=False)
    ax.set_xticks(range(1950, 2031, 10))
    ax.set_xlabel('year')
    out(fig, 'timeline.svg')


if __name__ == '__main__':
    fig_timeline()
