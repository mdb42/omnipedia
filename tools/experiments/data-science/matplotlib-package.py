"""Numbers for /library/matplotlib.

Data: the NHANES 2017-2018 adults of exploredata.adults() (public CDC files, pinned by SHA-256).
The pyplot "current Axes", the Artist tree of one figure, coordinate transforms, backends,
deterministic SVG output, raster size against dpi, and figures left open. Uses the Agg backend
(no window). No randomness.

Run: python tools/experiments/data-science/matplotlib-package.py
(Not matplotlib.py: a file of that name here would shadow the real matplotlib.)
"""
import hashlib
import io
import os
import struct
import sys
import warnings
from collections import Counter

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exploredata as ed  # noqa: E402

print('matplotlib', matplotlib.__version__, '| backend', matplotlib.get_backend())
print('default figsize', plt.rcParams['figure.figsize'], 'dpi', plt.rcParams['figure.dpi'],
      '| savefig.dpi', plt.rcParams['savefig.dpi'], '| text.usetex', plt.rcParams['text.usetex'])

bp = ed.adults()[['age', 'sbp']].dropna()
age, sbp = bp.age.to_numpy(), bp.sbp.to_numpy()

print('\n=== The current Axes ===')
plt.figure(figsize=(8, 3))
plt.subplot(1, 2, 1)
plt.scatter(age, sbp, s=2)
plt.subplot(1, 2, 2)
plt.hist(sbp, bins=40)
plt.title('Systolic pressure against age')  # meant for the left panel
fig = plt.gcf()
print('titles by panel:', [ax.get_title() for ax in fig.axes])
print('plt.gca() is the right panel:', plt.gca() is fig.axes[1])
plt.close(fig)

fig, ax = plt.subplots()
line, = plt.plot([0, 1], [0, 1])
print('plt.plot drew into ax:', line.axes is ax, '| plt.gcf() is fig:', plt.gcf() is fig)
plt.close(fig)

print('\n=== The Artist tree ===')
fig, ax = plt.subplots(figsize=(6.4, 4.8))
pts = ax.scatter(age, sbp, s=2, label='adults')
b1, b0 = np.polyfit(age, sbp, 1)
ax.plot([18, 80], [b0 + b1 * 18, b0 + b1 * 80], label='least squares')
ax.set_xlabel('Age (years)')
ax.set_ylabel('Mean systolic pressure (mm Hg)')
ax.set_title(f'{len(age):,} NHANES adults')
ax.legend()
fig.canvas.draw()
objs = fig.findobj()
counts = Counter(type(o).__name__ for o in objs)
print('artists in the figure:', len(objs))
print('by type:', dict(counts.most_common()))
print('fig.axes:', len(fig.axes), '| ax.lines:', len(ax.lines), '| ax.collections:', len(ax.collections),
      '| xaxis ticks:', len(ax.xaxis.get_major_ticks()), '| yaxis ticks:', len(ax.yaxis.get_major_ticks()))
print('fitted line:', f'{b0:.2f} + {b1:.3f} * age')
print('scatter is a', type(pts).__name__, 'with', len(pts.get_offsets()), 'offsets')

print('\n=== Coordinates ===')
fig.canvas.draw()
p_data = ax.transData.transform((50, 120))
p_axes = ax.transAxes.transform((1, 1))
p_fig = fig.transFigure.transform((1, 1))
print('xlim', np.round(ax.get_xlim(), 2), 'ylim', np.round(ax.get_ylim(), 2))
print('data (50, 120) -> display', np.round(p_data, 1), '| axes (1, 1) ->', np.round(p_axes, 1), '| figure (1, 1) ->', np.round(p_fig, 1))
print('back to data:', np.round(ax.transData.inverted().transform(p_data), 6))
ax.set_ylim(60, 250)
print('after set_ylim(60, 250): data (50, 120) -> display', np.round(ax.transData.transform((50, 120)), 1))


def png_size(fig, dpi):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=dpi)
    b = buf.getvalue()
    w, h = struct.unpack('>II', b[16:24])
    return w, h, len(b)


for dpi in (100, 200):
    w, h, n = png_size(fig, dpi)
    print(f'PNG at dpi {dpi}: {w} x {h} pixels, {n:,} bytes')

print('\n=== Repeatable SVG ===')


def svg_hash(fig, **kw):
    buf = io.BytesIO()
    fig.savefig(buf, format='svg', **kw)
    return hashlib.sha256(buf.getvalue()).hexdigest()[:12]


small, sax = plt.subplots(figsize=(3, 2))
sax.plot([1, 2, 3], [2, 1, 3])
a, b = svg_hash(small), svg_hash(small)
print('two saves, defaults:', a, b, 'identical' if a == b else 'different')
plt.rcParams['svg.hashsalt'] = 'fixed'
a, b = svg_hash(small, metadata={'Date': None}), svg_hash(small, metadata={'Date': None})
print('with svg.hashsalt and no Date:', a, b, 'identical' if a == b else 'different')
plt.close('all')

print('\n=== Figures left open ===')
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    for i in range(25):
        plt.figure()
print('open figures:', len(plt.get_fignums()), '| warnings:', len(w), '| first:', str(w[0].message)[:80] if w else None)
plt.close('all')
print('after plt.close("all"):', len(plt.get_fignums()))
print('max_open_warning:', plt.rcParams['figure.max_open_warning'])

print('\n=== Mathtext without LaTeX ===')
fig, ax = plt.subplots()
t = ax.set_title(r'$\bar{x} = \frac{1}{n}\sum_i x_i$')
fig.canvas.draw()
print('rendered with usetex =', plt.rcParams['text.usetex'], '| title extent (px):', np.round(t.get_window_extent().size, 1))
plt.close(fig)

print('\n== Review pass (Nov 2026)')
import matplotlib.text as mtext  # noqa: E402
import matplotlib.lines as mlines  # noqa: E402
from fractions import Fraction  # noqa: E402


def half_up(value, places):
    """Exact Fraction rounded half up to the given decimal places, as a string."""
    k = math.floor(value * 10 ** places + Fraction(1, 2))
    whole, part = divmod(abs(k), 10 ** places)
    return ('-' if k < 0 else '') + (f'{whole}.{part:0{places}d}' if places else f'{whole}')


import math  # noqa: E402

print('\n-- Worked problem 1: a data point to pixels by hand --')
fig, ax = plt.subplots(figsize=(6.4, 4.8))
ax.scatter(age, sbp, s=2)
fig.canvas.draw()
sp = plt.rcParams
m = sp['axes.xmargin']
print('subplot params: left', sp['figure.subplot.left'], 'right', sp['figure.subplot.right'],
      'bottom', sp['figure.subplot.bottom'], 'top', sp['figure.subplot.top'], '| margins', m, sp['axes.ymargin'])
x0, x1 = float(age.min()), float(age.max())
y0, y1 = float(sbp.min()), float(sbp.max())
xl = (x0 - m * (x1 - x0), x1 + m * (x1 - x0))
yl = (y0 - m * (y1 - y0), y1 + m * (y1 - y0))
print('data ranges', (x0, x1), (round(y0, 2), y1), '-> limits', np.round(xl, 2), np.round(yl, 2))
assert np.allclose(ax.get_xlim(), xl) and np.allclose(ax.get_ylim(), yl)
W, H = 6.4 * 100, 4.8 * 100
L, R, B, T = sp['figure.subplot.left'], sp['figure.subplot.right'], sp['figure.subplot.bottom'], sp['figure.subplot.top']
px = W * (L + (R - L) * (50 - xl[0]) / (xl[1] - xl[0]))
py = H * (B + (T - B) * (120 - yl[0]) / (yl[1] - yl[0]))
print(f'by hand: ({px:.1f}, {py:.1f}) | matplotlib: {np.round(ax.transData.transform((50, 120)), 1)}')
assert np.allclose((px, py), ax.transData.transform((50, 120)))
assert (round(px, 1), round(py, 1)) == (335.3, 165.8)
py2 = H * (B + (T - B) * (120 - 60) / (250 - 60))
print(f'after set_ylim(60, 250), by hand: y = {py2:.1f}')
assert round(py2, 1) == 169.5
plt.close(fig)

print('\n-- Worked problem 2: accounting for the 144 Artists --')
fig, ax = plt.subplots(figsize=(6.4, 4.8))
ax.scatter(age, sbp, s=2, label='adults')
ax.plot([18, 80], [b0 + b1 * 18, b0 + b1 * 80], label='least squares')
ax.set_xlabel('Age (years)')
ax.set_ylabel('Mean systolic pressure (mm Hg)')
ax.set_title(f'{len(age):,} NHANES adults')
leg = ax.legend()
fig.canvas.draw()
objs2 = fig.findobj()
assert len(objs2) == 144
ticks = ax.xaxis.get_major_ticks() + ax.yaxis.get_major_ticks()
tick_lines = sum(isinstance(o, mlines.Line2D) for t in ticks for o in (t.tick1line, t.tick2line, t.gridline))
tick_texts = sum(isinstance(o, mtext.Text) for t in ticks for o in (t.label1, t.label2))
axis_texts = 2 * 2                      # each Axis: its label and its offset text
title_texts = 3                         # the Axes' center, left and right titles
legend_texts = len(leg.get_texts()) + 1  # one per entry, plus the legend's (empty) title
legend_lines = len(leg.get_lines())
n_lines = sum(isinstance(o, mlines.Line2D) for o in objs2)
n_texts = sum(type(o) is mtext.Text for o in objs2)
print(f'{len(ticks)} ticks x 3 lines = {tick_lines}; + {len(ax.lines)} data line + {legend_lines} legend line = {tick_lines + len(ax.lines) + legend_lines} (Line2D found: {n_lines})')
print(f'{len(ticks)} ticks x 2 labels = {tick_texts}; + {axis_texts} axis texts + {title_texts} titles + {legend_texts} legend texts = {tick_texts + axis_texts + title_texts + legend_texts} (Text found: {n_texts})')
assert tick_lines + len(ax.lines) + legend_lines == n_lines == 56
assert tick_texts + axis_texts + title_texts + legend_texts == n_texts == 46
rects = [o for o in objs2 if type(o).__name__ == 'Rectangle']
assert sorted(id(o) for o in rects) == sorted([id(fig.patch), id(ax.patch)])
assert type(leg.legendPatch).__name__ == 'FancyBboxPatch'
assert len(ticks) + 4 + 2 + 10 + 3 + 5 == len(objs2) - 56 - 46 == 42
plt.close(fig)

print('\n-- Worked problem 3: the matplotlib line against the NumPy article\'s line --')
full = ed.adults()[['age', 'sbp', 'dbp']]
both = full.dropna()
only_sbp = full.dropna(subset=['age', 'sbp'])
c_np = np.polyfit(both.age, both.sbp, 1)
c_mpl = np.polyfit(only_sbp.age, only_sbp.sbp, 1)
dropped = only_sbp[only_sbp.dbp.isna()]
print(f'with sbp: n = {len(only_sbp)}, line {c_mpl[1]:.2f} + {c_mpl[0]:.3f} age | with sbp and dbp: n = {len(both)}, '
      f'line {c_np[1]:.2f} + {c_np[0]:.3f} age | excluded: {len(dropped)}, mean age {dropped.age.mean():.1f}, mean sbp {dropped.sbp.mean():.1f}')
assert len(only_sbp) == 5247 and len(both) == 5232 and len(dropped) == 15
assert f'{c_mpl[1]:.2f} {c_mpl[0]:.3f}' == '100.09 0.527' and f'{c_np[1]:.2f} {c_np[0]:.3f}' == '100.17 0.525'
print(f'dropped: mean age {dropped.age.mean():.1f}, mean sbp {dropped.sbp.mean():.1f}')
assert f'{dropped.age.mean():.1f} {dropped.sbp.mean():.1f}' == '64.3 143.4'
assert dropped.age.mean() > only_sbp.age.mean() and dropped.sbp.mean() > only_sbp.sbp.mean()
pred = c_mpl[1] + c_mpl[0] * dropped.age.mean()
print(f'mean age of the 5,247: {only_sbp.age.mean():.2f}; first line at age {dropped.age.mean():.1f}: {pred:.2f}')
assert f'{only_sbp.age.mean():.2f}' == '49.87' and f'{pred:.2f}' == '133.95' and dropped.sbp.mean() > pred + 5
import subprocess  # noqa: E402
fig_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'figures')
code = ('import sys, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; '
        'd = dict(plt.rcParams); sys.path.insert(0, sys.argv[1]); import wikifig, inspect, re; '
        'src = inspect.getsource(wikifig); block = src[src.index("plt.rcParams.update({"):]; block = block[:block.index("})")]; '
        'keys = [ln for ln in block.splitlines()[1:] if ln.strip().startswith(chr(39))]; '
        'print(len(keys), sum(plt.rcParams[k] != d[k] for k in plt.rcParams))')
res = subprocess.run([sys.executable, '-c', code, os.path.abspath(fig_dir)], capture_output=True, text=True)
print('wikifig rcParams set, changed from defaults:', res.stdout.strip(), res.stderr.strip()[-200:])
if matplotlib.__version__ == '3.10.1':
    assert res.stdout.split() == ['33', '27']


import dsdata as ds  # noqa: E402

ds.save('matplotlib', dict(age=age.tolist(), sbp=np.round(sbp, 4).tolist(), fit=[float(b0), float(b1)],
                           artists=dict(counts), n_artists=len(objs)))
