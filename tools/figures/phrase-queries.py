"""Figure for the phrase-queries article: the three example documents as numbered word
positions, with "to" and "be" marked and the matches for "to be" (phrase) and to /2 be
(proximity) drawn as arcs. Matches come from tools/experiments/boolean/phrase_queries.py.

Run: python tools/figures/phrase-queries.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'boolean'))
from wikifig import plt, C, new, save  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402
from phrase_queries import DOCS, positions, phrase_merge, window_proximity  # noqa: E402

fig, ax = new(7, 3.9)
ax.axis('off')
GX, ROWGAP = 0.68, 1.45
for r, (d, text) in enumerate(DOCS.items()):
    y = -r * ROWGAP
    words = text.split()
    ax.text(-0.2, y, f'doc {d}', ha='right', va='center', fontsize=11, color=C.muted)
    to, be = positions(text, 'to'), positions(text, 'be')
    for i, w in enumerate(words, start=1):
        x = (i - 1) * GX + 0.35
        ax.text(x, y + 0.36, str(i), ha='center', va='center', fontsize=11, color=C.muted)
        if i in to or i in be:
            col = C.series[0] if i in to else C.series[1]
            ax.add_patch(Rectangle((x - 0.3, y - 0.2), 0.6, 0.4, facecolor=C.surface2, edgecolor=col,
                                   linewidth=1.6, linestyle='-' if i in to else '--'))
            ax.text(x, y, w, ha='center', va='center', fontsize=11, color=C.text, fontweight='bold')
        else:
            ax.text(x, y, w, ha='center', va='center', fontsize=11, color=C.muted)
    phrase = set(phrase_merge(to, be))
    for a, b in window_proximity(to, be, 2):
        xa, xb = (a - 1) * GX + 0.35, (b - 1) * GX + 0.35
        is_phrase = (a, b) in phrase
        ax.add_patch(FancyArrowPatch((xa, y - 0.22), (xb, y - 0.22), connectionstyle=f'arc3,rad={0.6 if b > a else -0.6}',
                                     arrowstyle='-|>', mutation_scale=11,
                                     color=C.series[2] if is_phrase else C.series[3],
                                     linewidth=1.8, linestyle='-' if is_phrase else (0, (3, 2))))
        if not is_phrase:
            ax.text((xa + xb) / 2, y - 0.9, 'to /2 be only', ha='center', va='center',
                    fontsize=11, color=C.series[3])
ax.set_xlim(-1.1, 10 * GX + 0.2)
ax.set_ylim(-2 * ROWGAP - 1.1, 0.6)
fig.tight_layout()
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'phrase-positions.png', dpi=110, facecolor=C.bg)
save(fig, 'phrase-queries', 'positions.svg')
