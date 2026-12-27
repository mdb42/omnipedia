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


print('\n== Silent failures and their checks (Dec 2026)')
import gc  # noqa: E402
import tempfile  # noqa: E402
import weakref  # noqa: E402

import pandas as pd  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

MPL = matplotlib.__version__
print('matplotlib', MPL, '| pandas', pd.__version__)

print('\n-- The title check --')
plt.figure(figsize=(8, 3))
plt.subplot(1, 2, 1)
plt.scatter(age, sbp, s=2)
plt.subplot(1, 2, 2)
plt.hist(sbp, bins=40)
plt.title('Systolic pressure against age')
implicit = [a.get_title() for a in plt.gcf().axes]
plt.close('all')
fig, (left, right) = plt.subplots(1, 2, figsize=(8, 3))
left.scatter(age, sbp, s=2)
left.set_title('Systolic pressure against age')
right.hist(sbp, bins=40)
explicit = [a.get_title() for a in fig.axes]
plt.close(fig)
wanted = ['Systolic pressure against age', '']
print('pyplot order:', implicit, '| check passes:', implicit == wanted)
print('explicit Axes:', explicit, '| check passes:', explicit == wanted)
assert implicit == ['', 'Systolic pressure against age'] and explicit == wanted

print('\n-- pandas plotting into the current Axes --')
print('pandas plotting backend:', pd.get_option('plotting.backend'))
assert pd.get_option('plotting.backend') == 'matplotlib'
fig, (left, right) = plt.subplots(1, 2)
s_ax = pd.Series(sbp[:50]).plot()
print('Series.plot() without ax drew into the right (current) Axes:', s_ax is right,
      '| lines left/right:', len(left.lines), len(right.lines))
assert s_ax is right and len(left.lines) == 0 and len(right.lines) == 1
assert pd.Series(sbp[:50]).plot(ax=left) is left
d_ax = pd.DataFrame({'sbp': sbp[:50]}).plot()
print('DataFrame.plot() without ax made a new figure:', d_ax.figure is not fig)
assert d_ax.figure is not fig
plt.close('all')

print('\n-- plt.show() on Agg --')
fig, ax = plt.subplots()
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    plt.show()
show_msgs = [f'{x.category.__name__}: {x.message}' for x in w]
print('plt.show() on Agg:', show_msgs)
assert show_msgs == ['UserWarning: FigureCanvasAgg is non-interactive, and thus cannot be shown']
plt.close('all')

print('\n-- The open-figure warning --')
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    warned_at = []
    for i in range(45):
        before = len(w)
        plt.figure()
        if len(w) > before:
            warned_at.append(len(plt.get_fignums()))
print('of 45 figures, a warning when the open count reached:', warned_at)
assert warned_at == [21]
plt.close('all')
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    for i in range(20):
        plt.figure()
print('20 figures: open', len(plt.get_fignums()), '| warnings', len(w))
assert len(plt.get_fignums()) == 20 and len(w) == 0
plt.close('all')
assert plt.get_fignums() == []
loose = Figure()
loose.subplots().plot([1, 2])
r_loose = weakref.ref(loose)
tracked = plt.figure()
r_tracked = weakref.ref(tracked)
del loose, tracked
gc.collect()
print('after del: Figure() freed', r_loose() is None, '| plt.figure() freed', r_tracked() is None,
      '| pyplot still holds', len(plt.get_fignums()))
assert r_loose() is None and r_tracked() is not None and len(plt.get_fignums()) == 1
plt.close('all')
gc.collect()
print('after plt.close("all"): plt.figure() freed', r_tracked() is None)
assert r_tracked() is None

print('\n-- Backslashes in mathtext strings --')
cases = [('raw', r'$\nu$'), ('not raw', '$\nu$'), ('raw', r'$\bar{x}$'), ('not raw', '$\bar{x}$')]
math_out = {}
for kind, s in cases:
    fig, ax = plt.subplots()
    t2 = ax.set_title(s)
    try:
        fig.canvas.draw()
        res2 = ('drew', float(round(t2.get_window_extent().height, 1)))
    except ValueError:
        res2 = ('ValueError', None)
    plt.close(fig)
    math_out[(kind, s)] = res2
    print(f'{kind:8} {s!r:14} isprintable={s.isprintable()!s:5} -> {res2[0]}' + (f', {res2[1]} px tall' if res2[1] else ''))
assert math_out[('not raw', '$\nu$')][0] == 'drew' and math_out[('not raw', '$\bar{x}$')][0] == 'ValueError'
assert math_out[('raw', r'$\nu$')][0] == 'drew' and math_out[('raw', r'$\bar{x}$')][0] == 'drew'
assert math_out[('not raw', '$\nu$')][1] > 1.5 * math_out[('raw', r'$\nu$')][1]
assert not '$\nu$'.isprintable() and not '$\bar{x}$'.isprintable() and r'$\nu$'.isprintable()

print('\n-- The same code on the 5,232 adults with both pressures --')
fig, ax = plt.subplots(figsize=(6.4, 4.8))
ax.scatter(both.age, both.sbp, s=2)
fig.canvas.draw()
p5232 = ax.transData.transform((50, 120))
print('5,232 adults: ylim', np.round(ax.get_ylim(), 2), '| data (50, 120) ->', np.round(p5232, 1),
      '| highest sbp', both.sbp.max(), 'against', only_sbp.sbp.max())
assert f'{p5232[0]:.1f} {p5232[1]:.1f}' == '335.3 168.2' and both.sbp.max() == 234.0
plt.close(fig)

print('\n-- Worked problem 3: one adult --')
top = dropped.sbp.idxmax()
fit = {k: np.polyfit(v.age, v.sbp, 1)[0] for k, v in [
    ('5,247', only_sbp), ('5,232', both), ('5,247 less the top reading', only_sbp.drop(top)),
    ('5,247 less the other 14', only_sbp.drop(dropped.index.drop(top)))]}
print('top excluded reading: age', dropped.age[top], 'sbp', dropped.sbp[top],
      '| readings of 238.0 among the 5,247:', int((only_sbp.sbp == 238.0).sum()))
for k, v in fit.items():
    print(f'slope, {k}: {half_up(Fraction(v), 4)}')
assert dropped.sbp[top] == only_sbp.sbp.max() == 238.0 and dropped.age[top] == 80 and (only_sbp.sbp == 238.0).sum() == 1
assert [half_up(Fraction(v), 4) for v in fit.values()] == ['0.5269', '0.5246', '0.5253', '0.5262']

print('\n-- Version-dependent output --')
fig, ax = plt.subplots(figsize=(6.4, 4.8))
ax.scatter(age, sbp, s=2, label='adults')
ax.plot([18, 80], [b0 + b1 * 18, b0 + b1 * 80], label='least squares')
ax.set_xlabel('Age (years)')
ax.set_ylabel('Mean systolic pressure (mm Hg)')
ax.set_title(f'{len(age):,} NHANES adults')
ax.legend()
fig.canvas.draw()
ax.set_ylim(60, 250)
png = [png_size(fig, d)[2] for d in (100, 200)]
plt.close(fig)
small, sax = plt.subplots(figsize=(3, 2))
sax.plot([1, 2, 3], [2, 1, 3])
fixed = svg_hash(small, metadata={'Date': None})
plt.close(small)
fig, ax = plt.subplots()
t3 = ax.set_title(r'$\bar{x} = \frac{1}{n}\sum_i x_i$')
fig.canvas.draw()
ext = tuple(float(v) for v in np.round(t3.get_window_extent().size, 1))
plt.close(fig)
print(f'matplotlib {MPL}: PNG bytes {png}, fixed SVG hash {fixed}, mathtext title {ext} px')
expected = {'3.10.1': ([58648, 117315], 'a16b1cb97559', (70.3, 39.9)),
            '3.11.2': ([60023, 118735], '71aec11fd610', (69.0, 34.0))}
if MPL in expected:
    assert (png, fixed, ext) == expected[MPL]

print('\n-- Rerunning the figure script --')
fig_script = os.path.abspath(os.path.join(fig_dir, 'matplotlib-package.py'))
committed = os.path.abspath(os.path.join(fig_dir, '..', '..', 'app', 'static', 'wiki', 'matplotlib'))
with tempfile.TemporaryDirectory() as tmp:
    code = ('import sys, importlib.util, pathlib; sys.path.insert(0, sys.argv[1]); import wikifig; '
            'wikifig.OUT = pathlib.Path(sys.argv[3]); '
            'spec = importlib.util.spec_from_file_location("figs", sys.argv[2]); m = importlib.util.module_from_spec(spec); '
            'spec.loader.exec_module(m); m.anatomy(); m.layers()')
    res = subprocess.run([sys.executable, '-c', code, os.path.abspath(fig_dir), fig_script, tmp],
                         capture_output=True, text=True)
    same = {}
    for name in ('anatomy.svg', 'layers.svg'):
        new = open(os.path.join(tmp, 'matplotlib', name), 'rb').read()
        old = open(os.path.join(committed, name), 'rb').read()
        same[name] = hashlib.sha256(new).digest() == hashlib.sha256(old).digest()
print(f'figure script rerun under matplotlib {MPL} (into a temporary folder), byte-identical to the committed files:', same)
if MPL == '3.10.1':
    assert all(same.values())

print('\n-- Asserts for values printed above --')
assert list(plt.rcParamsDefault['figure.figsize']) == [6.4, 4.8] and plt.rcParamsDefault['figure.dpi'] == 100
assert plt.rcParamsDefault['text.usetex'] is False and plt.rcParamsDefault['figure.max_open_warning'] == 20
assert dict(counts) == {'Line2D': 56, 'Text': 46, 'XTick': 9, 'YTick': 9, 'Spine': 4, 'TextArea': 3, 'HPacker': 3,
                        'Rectangle': 2, 'PathCollection': 2, 'DrawingArea': 2, 'VPacker': 2, 'XAxis': 1, 'YAxis': 1,
                        'FancyBboxPatch': 1, 'Legend': 1, 'Axes': 1, 'Figure': 1} and len(objs) == 144
assert len(pts.get_offsets()) == 5247 and f'{b0:.2f} {b1:.3f}' == '100.09 0.527'
assert [f'{v:.1f}' for v in (*p_data, *p_axes, *p_fig)] == ['335.3', '165.8', '576.0', '422.4', '640.0', '480.0']
assert [f'{v:.2f}' for v in (*xl, *yl)] == ['14.90', '83.10', '64.40', '246.27']
fig, ax = plt.subplots()
line2, = plt.plot([0, 1], [0, 1])
assert line2.axes is ax and plt.gcf() is fig
plt.close(fig)
fig, ax = plt.subplots(figsize=(6.4, 4.8))
ax.scatter(age, sbp, s=2)
fig.canvas.draw()
q = ax.transData.transform((50, 120))
assert np.allclose(ax.transData.inverted().transform(q), (50, 120))
ax.set_ylim(60, 250)
assert f'{ax.transData.transform((50, 120))[1]:.1f}' == '169.5'
assert png_size(fig, 100)[:2] == (640, 480) and png_size(fig, 200)[:2] == (1280, 960)
plt.close(fig)
plt.rcParams['svg.hashsalt'] = None
small, sax = plt.subplots(figsize=(3, 2))
sax.plot([1, 2, 3], [2, 1, 3])
assert svg_hash(small) != svg_hash(small)
plt.rcParams['svg.hashsalt'] = 'fixed'
assert svg_hash(small, metadata={'Date': None}) == svg_hash(small, metadata={'Date': None})
plt.close('all')
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    for i in range(25):
        plt.figure()
assert len(plt.get_fignums()) == 25 and len(w) == 1 and 'More than 20 figures' in str(w[0].message)
plt.close('all')
assert plt.get_fignums() == []
print('all asserted')

print('\n-- Fix-round asserts (Dec 2026) --')
fig, ax = plt.subplots(figsize=(6.4, 4.8))
ax.scatter(both.age, both.sbp, s=2)
fig.canvas.draw()
lim5232 = ax.get_ylim()
plt.close(fig)
print('5,232 adults, vertical limits:', [f'{v:.2f}' for v in lim5232])
assert [f'{v:.2f}' for v in lim5232] == ['64.60', '242.07']
assert np.allclose(lim5232, (both.sbp.min() - 0.05 * (both.sbp.max() - both.sbp.min()),
                             both.sbp.max() + 0.05 * (both.sbp.max() - both.sbp.min())))
heights = {'3.10.1': (18.0, 38.8), '3.11.2': (16.7, 40.7)}
got = (math_out[('raw', r'$\nu$')][1], math_out[('not raw', '$\nu$')][1])
print(f'mathtext heights under {MPL}: raw {got[0]}, not raw {got[1]}')
if MPL in heights:
    assert got == heights[MPL]
print('fix-round asserts passed')
