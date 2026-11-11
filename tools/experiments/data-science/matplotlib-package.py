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

import dsdata as ds  # noqa: E402

ds.save('matplotlib', dict(age=age.tolist(), sbp=np.round(sbp, 4).tolist(), fit=[float(b0), float(b1)],
                           artists=dict(counts), n_artists=len(objs)))
