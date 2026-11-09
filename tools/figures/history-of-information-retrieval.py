"""Timeline for /wiki/history-of-information-retrieval. Every event and date is one the article
states and cites; nothing is added here that the text does not support.

Run:  python tools/figures/history-of-information-retrieval.py [png_dir]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'history-of-information-retrieval'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None

# (year, label, theme). Themes: 0 machines and statistics, 1 evaluation, 2 operational systems,
# 3 ranking models, 4 web, 5 learned and neural.
EARLY = [
    (1931, "Goldberg's statistical machine", 0),
    (1945, 'Bush: the memex', 0),
    (1950, 'Mooers names the field (c. 1950)', 0),
    (1957, 'Luhn: word frequency', 0),
    (1958, 'Luhn: SDI, auto-abstracts', 0),
    (1960, 'Maron and Kuhns: probability of relevance', 3),
    (1964, 'MEDLARS batch search', 2),
    (1965, 'SMART moves to Cornell', 3),
    (1967, 'Cleverdon: Cranfield II', 1),
    (1971, 'MEDLINE online; Rocchio feedback', 2),
    (1972, 'Spärck Jones: IDF; Dialog', 3),
    (1973, 'LEXIS', 2),
    (1975, 'vector space model; Westlaw', 3),
    (1976, 'Robertson and Spärck Jones: BIM', 3),
    (1977, 'Probability Ranking Principle', 3),
    (1979, 'van Rijsbergen: textbook', 3),
]
LATE = [
    (1989, 'Fuhr: learned ranking functions', 5),
    (1992, 'TREC begins', 1),
    (1994, 'Lycos, Excite, AltaVista (1994-95)', 4),
    (1995, 'Okapi BM25 (TREC-3 report)', 3),
    (1998, 'PageRank', 4),
    (1998, 'language models (Ponte and Croft)', 3),
    (1999, 'HITS', 4),
    (2005, 'RankNet', 5),
    (2013, 'word2vec', 5),
    (2016, 'BM25 default in Lucene', 3),
    (2019, 'BERT re-ranking', 5),
    (2020, 'dense retrieval; RAG', 5),
    (2021, 'BEIR benchmark', 1),
]
THEMES = ['machines, statistics', 'evaluation', 'operational systems', 'ranking models', 'web',
          'learned and neural']
MARKERS = ['o', 's', 'D', '^', 'v', 'P']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def panel(ax, events, x0, x1, ylim, levels=(1, -1, 2, -2, 3, -3, 4, -4, 5, -5)):
    fig = ax.figure
    ax.set_xlim(x0, x1)
    ax.set_ylim(*ylim)
    ax.axhline(0, color=C.muted, lw=1.2, zorder=1)
    ax.grid(False)
    for s in ('left', 'right', 'top'):
        ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(axis='x', colors=C.muted, labelsize=10, length=0, pad=-12)
    ax.set_xticks([])
    for yr in range(int(x0 // 10 * 10 + 10), int(x1) + 1, 10):
        ax.text(yr, -0.35, str(yr), ha='center', va='top', fontsize=10, color=C.muted)
        ax.plot([yr, yr], [-0.15, 0.15], color=C.muted, lw=1)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    last_end = {}
    for yr, text, th in events:
        t = ax.text(yr, 0, text, fontsize=9.5, color=C.text, ha='left', va='center')
        bb = t.get_window_extent(renderer=r)
        w = inv.transform((bb.x1, 0))[0] - inv.transform((bb.x0, 0))[0]
        t.remove()
        x = yr - 0.25
        for lv in levels:
            if last_end.get(lv, -1e9) < x - 0.3:
                break
        last_end[lv] = x + w
        col = C.series[th]
        ax.plot([yr, yr], [0, lv * 1.05 - 0.35 * (1 if lv > 0 else -1)], color=C.grid, lw=1, zorder=1)
        ax.plot(yr, 0, MARKERS[th], color=col, ms=6.5, zorder=3, mec=C.bg, mew=0.6)
        ax.text(x, lv * 1.05, text, fontsize=9.5, color=C.text, ha='left', va='center', zorder=4)
        ax.plot(x - 0.15, lv * 1.05, MARKERS[th], color=col, ms=4.5, zorder=4)


def timeline():
    fig, axes = plt.subplots(2, 1, figsize=(7, 6.7), gridspec_kw={'height_ratios': [11.2, 8.0]})
    panel(axes[0], EARLY, 1928, 1988, (-5.6, 5.6))
    panel(axes[1], LATE, 1987, 2030, (-3.8, 4.2))
    handles = [plt.Line2D([], [], marker=m, color=C.series[i], ls='', ms=6.5, label=t)
               for i, (m, t) in enumerate(zip(MARKERS, THEMES))]
    fig.legend(handles=handles, loc='lower center', ncol=3, fontsize=10, frameon=False,
               bbox_to_anchor=(0.5, -0.05), handletextpad=0.3, columnspacing=1.2)
    fig.subplots_adjust(hspace=0.12, bottom=0.06, top=0.99, left=0.01, right=0.99)
    return fig


if __name__ == '__main__':
    out(timeline(), 'timeline.svg')
