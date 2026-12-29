"""Shared style for wiki figures.

Figures are made by scripts in this directory, one per article (tools/figures/<slug>.py),
and saved as SVG to app/static/wiki/<slug>/, which is committed and deployed. The scripts
are never deployed. Rerunning a script reproduces its files byte for byte.

Usage:
    from wikifig import plt, C, new, save
    fig, ax = new()
    ax.plot(x, y, color=C.series[0], label='...')
    save(fig, 'pagerank', 'power-iteration.svg')

The site has one dark theme, so figures have a transparent background, light text and
the categorical palette below, which was validated for colour-vision deficiency against
the page background (#0f0f13): adjacent slots stay distinguishable. Use the slots in order,
label lines directly where there are few, and never use colour as the only identifier.

Histograms that drop values (pipeline redesign, change 7; docs/design/pipeline.md): every `ax.hist` call (and
`plt.hist`) is counted. A histogram whose bins leave out any finite value refuses to draw unless the call declares the
count, `ax.hist(x, bins=..., dropped=7)`, and `save` refuses unless the figure's caption on its page states that count
(as digits or a word: "Seven of the 10,000 simulated values ... lie beyond the plotted range"). A declared count that
is not the real one refuses too. A density histogram renormalizes over what it drew, so its bars never show a loss;
part 4 of the Data Science pass found a figure whose computed edge hid 357 values its own caption described, and an
audit of all 47 histograms (2026-12-27) found three more unstated drops.
"""
import re
from pathlib import Path
from types import SimpleNamespace

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.collections import QuadMesh  # noqa: E402
from matplotlib.contour import ContourSet  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'app' / 'static' / 'wiki'

C = SimpleNamespace(
    # categorical, in this order: blue, orange, aqua, yellow, magenta, green, violet, red
    series=['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#008300', '#9085e9', '#e66767'],
    text='#c9d1d9',       # matches --text
    muted='#8b949e',      # matches --text-muted
    grid='#2a2a3a',       # matches --border
    surface='#16161e',    # matches --surface, for boxes drawn inside a figure
    surface2='#1e1e2a',   # matches --surface-2
    accent='#7c8cf8',     # matches --accent
    bg='#0f0f13',         # page background (figures themselves are transparent)
    # one-hue sequential ramp (blue), dark to light on the dark page: near-zero recedes
    seq=['#104281', '#184f95', '#1c5cab', '#256abf', '#2a78d6', '#3987e5', '#5598e7', '#6da7ec', '#86b6ef', '#9ec5f4'],
)

plt.rcParams.update({
    'figure.facecolor': 'none',
    'axes.facecolor': 'none',
    'savefig.facecolor': 'none',
    'savefig.transparent': True,
    'svg.hashsalt': 'omnipedia',      # stable element ids
    'svg.fonttype': 'path',           # text as paths: looks the same in every browser
    'font.family': 'DejaVu Sans',
    'font.size': 11,
    'mathtext.fontset': 'dejavusans',
    'text.color': C.text,
    'axes.labelcolor': C.text,
    'axes.edgecolor': C.muted,
    'axes.linewidth': 0.8,
    'axes.titlesize': 12,
    'axes.titleweight': 'normal',
    'axes.titlecolor': C.text,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.grid': True,
    'axes.axisbelow': True,
    'axes.prop_cycle': matplotlib.cycler(color=C.series),
    'grid.color': C.grid,
    'grid.linewidth': 0.8,
    'xtick.color': C.muted,
    'ytick.color': C.muted,
    'xtick.labelcolor': C.text,
    'ytick.labelcolor': C.text,
    'lines.linewidth': 2,
    'lines.markersize': 6,
    'legend.frameon': False,
    'legend.labelcolor': C.text,
    'patch.edgecolor': 'none',
    'image.cmap': 'Blues_r',
})


_hist = Axes.hist


def _datasets(x):
    """The datasets of a hist call as 1-D float arrays (one array, a list of arrays, or a 2-D array by columns)."""
    if isinstance(x, (list, tuple)) and x and np.ndim(x[0]) > 0:
        return [np.asarray(d, dtype=float).ravel() for d in x]
    a = np.asarray(x, dtype=float)
    return [a[:, i] for i in range(a.shape[1])] if a.ndim == 2 else [a.ravel()]


def dropped_values(x, edges):
    """How many finite values of a hist call's data fall outside the bin edges it drew with."""
    lost = 0
    for d in _datasets(x):
        d = d[np.isfinite(d)]
        lost += len(d) - int(np.histogram(d, bins=edges)[0].sum())
    return lost


def _counted_hist(self, x, *args, dropped=0, **kwargs):
    out = _hist(self, x, *args, **kwargs)
    lost = dropped_values(x, out[1])
    if lost != dropped:
        where = f'drops {lost} values outside its bins ({out[1][0]:g} to {out[1][-1]:g})'
        if dropped:
            raise ValueError(f'this histogram declares dropped={dropped} but {where}')
        raise ValueError(f'this histogram {where}: widen the bins (range= covering the data), or declare '
                         f'dropped={lost} and state the count in the figure\'s caption')
    if dropped:
        self.figure._wikifig_dropped = getattr(self.figure, '_wikifig_dropped', []) + [dropped]
    return out


Axes.hist = _counted_hist

_WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
          'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty']


def caption_states(caption, n):
    """Whether a caption states the number n on its own (digits, with or without thousands commas, or a word)."""
    forms = [re.escape(str(n)), re.escape(f'{n:,}')]
    if re.search(r'(?<![\d.,])(?:' + '|'.join(forms) + r')(?![\d]|[.,]\d)', caption):
        return True
    return n < len(_WORDS) and re.search(rf'\b{_WORDS[n]}\b', caption, re.IGNORECASE) is not None


def figure_caption(slug, name, root=None):
    """The caption of {{figure: name | ...}} on the page app/content/library/<slug>.md, or None."""
    page = Path(root or ROOT) / 'app' / 'content' / 'library' / f'{slug}.md'
    try:
        text = page.read_text(encoding='utf-8')
    except OSError:
        return None
    m = re.search(r'^\{\{figure:[ \t]*' + re.escape(name) + r'[ \t]*\|([^\n]*?)\}\}[ \t\r]*$', text, re.MULTILINE)
    return m.group(1) if m else None


def check_declared_drops(fig, slug, name, root=None):
    """Refuse a figure whose declared histogram drops its caption does not state."""
    for n in getattr(fig, '_wikifig_dropped', []):
        caption = figure_caption(slug, name, root)
        if caption is None:
            raise ValueError(f'{name} declares a histogram drop of {n} values, but no caption for it was found on '
                             f'app/content/library/{slug}.md')
        if not caption_states(caption, n):
            raise ValueError(f'{name} drops {n} values from a histogram, but its caption on {slug} does not state '
                             f'that count: add a sentence such as "{n} of the N values lie beyond the plotted range"')


def new(width=7.0, height=3.8, **kw):
    """A figure sized for the article column (about 860 px wide at width 7)."""
    return plt.subplots(figsize=(width, height), **kw)


def save(fig, slug, name):
    """Write app/static/wiki/<slug>/<name> (SVG) deterministically and close the figure."""
    if not name.endswith('.svg'):
        raise ValueError('wiki figures are SVG')
    check_declared_drops(fig, slug, name)
    path = OUT / slug / name
    path.parent.mkdir(parents=True, exist_ok=True)
    # Dense artists become an embedded image (axes and text stay vector):
    # 10,000 vector dots made one figure 1.6 MB, and a pcolormesh/contourf
    # surface made another 94 MB.
    for ax in fig.axes:
        for coll in ax.collections:
            if (isinstance(coll, (QuadMesh, ContourSet))
                    or len(coll.get_offsets()) > RASTER_POINTS
                    or len(coll.get_paths()) > RASTER_POINTS):
                coll.set_rasterized(True)
        for line in ax.lines:
            n = len(line.get_xdata())
            if n > 5000 or (n > RASTER_POINTS and line.get_marker() not in (None, '', 'None', ' ')):
                line.set_rasterized(True)
    fig.savefig(path, format='svg', bbox_inches='tight', pad_inches=0.08, dpi=150, metadata={'Date': None})
    plt.close(fig)
    size = path.stat().st_size
    print('wrote', path, f'({size // 1024} KB)')
    if size > MAX_BYTES:
        print(f'WARNING: {name} is over {MAX_BYTES // 1024} KB; thin the data or rasterize heavy artists')
    return path


RASTER_POINTS = 500
MAX_BYTES = 300 * 1024
