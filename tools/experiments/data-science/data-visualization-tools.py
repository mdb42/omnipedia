"""Numbers for the Library article data-visualization-tools.

1. The data for the grammar-of-graphics figure: counts of the four blood pressure categories of
   the 2017 ACC/AHA guideline among NHANES 2017-2018 adults aged 40 to 59 (exploredata.adults(),
   descdata.bp_category), the same counts as in data-visualization-best-practices.
2. File sizes of one scatter plot of 5,247 points (systolic pressure against age) saved by
   matplotlib as vector SVG, as SVG with the points rasterized, and as PNG, to show what the
   choice of output format costs. Sizes depend slightly on the matplotlib version; the script
   prints the version it ran with.
Deterministic. Writes data/data-visualization-tools.json.

Run: python tools/experiments/data-science/data-visualization-tools.py
"""
import io
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402
import exploredata as ed  # noqa: E402

out = {}
A = ed.adults().dropna(subset=['sbp', 'dbp'])
m = ((A.age >= 40) & (A.age <= 59)).to_numpy()
cat = ed.descdata.bp_category(A.sbp, A.dbp)[m]
cnt = np.bincount(cat, minlength=4)
print('== 1. Ages 40-59, BP categories:', dict(zip(ed.descdata.BPCAT, cnt.tolist())), 'n', int(cnt.sum()),
      'shares', np.round(cnt / cnt.sum(), 4).tolist())
out['bp'] = dict(names=ed.descdata.BPCAT, counts=cnt)

print('== 2. One scatter plot, three formats')
import matplotlib  # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
P = ed.adults()[['age', 'sbp']].dropna()
sizes = {}
for name, kw in (('svg', dict(format='svg')), ('svg, points rasterized', dict(format='svg', dpi=150)),
                 ('png, 150 dpi', dict(format='png', dpi=150))):
    plt.rcParams['svg.hashsalt'] = 'omnipedia'
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(P.age, P.sbp, s=4, alpha=0.3, rasterized='rasterized' in name)
    buf = io.BytesIO()
    fig.savefig(buf, metadata={'Date': None} if 'svg' in name else None, **kw)
    plt.close(fig)
    sizes[name] = len(buf.getvalue())
    print(f'  {name:24s} {sizes[name] / 1024:8.1f} KB')
print(f'  points {len(P)}; matplotlib {matplotlib.__version__}')
out['sizes'] = sizes
save('data-visualization-tools', jsonable(out))

# ------------------------------------------------------------------ review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rh(x, nd):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


# Numbers on the page, asserted (matplotlib version printed above).
print(f'  matplotlib {matplotlib.__version__}')
assert len(P) == 5247 and int(cnt.sum()) == 1578
if matplotlib.__version__ == '3.10.1':
    assert rh(sizes['svg'] / 1024, 0) == 763 and rh(sizes['png, 150 dpi'] / 1024, 0) == 120
    assert rh(sizes['svg, points rasterized'] / 1024, 0) == 107

# Worked problem 1: how the file size grows with the number of points.
ns = [0, 1000, 2000, 4000, 5247]
grow = {}
for name, kw in (('svg', dict(format='svg')), ('svg, points rasterized', dict(format='svg', dpi=150))):
    row = []
    for k in ns:
        plt.rcParams['svg.hashsalt'] = 'omnipedia'
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.scatter(P.age[:k], P.sbp[:k], s=4, alpha=0.3, rasterized='rasterized' in name)
        ax.set_xlim(15, 82)
        ax.set_ylim(65, 245)
        buf = io.BytesIO()
        fig.savefig(buf, metadata={'Date': None}, **kw)
        plt.close(fig)
        row.append(len(buf.getvalue()))
    grow[name] = row
    print(f'  WP1: {name:24s} bytes at n = {ns}: {row}')
v = grow['svg']
slope = (v[-1] - v[0]) / ns[-1]
# linearity: each increment per point within 1% of the overall slope
incs = [(v[i + 1] - v[i]) / (ns[i + 1] - ns[i]) for i in range(len(ns) - 1)]
print(f'    vector SVG: {slope:.1f} bytes per point overall; per-step {[round(x, 1) for x in incs]}')
assert all(abs(x / slope - 1) < 0.01 for x in incs)
r_ = grow['svg, points rasterized']
print(f'    rasterized: from {r_[0]} to {r_[-1]} bytes')
wp1 = dict(slope=rh(slope, 0), empty=rh(v[0] / 1024, 0), r0=rh(r_[0] / 1024, 0), r1=rh(r_[-1] / 1024, 0))
print('    rounded', wp1)

# Worked problem 2: a statistic computed before or after a log transformation.
crp = ed.adults().crp.dropna().to_numpy()
m_raw = crp.mean()
m_log = np.log10(crp).mean()
print(f'  WP2: mean CRP {m_raw:.3f} mg/L, log10 of it {np.log10(m_raw):.3f}; mean of log10 CRP {m_log:.3f}, '
      f'back-transformed {10 ** m_log:.3f} mg/L')
# location-scale invariance of the mean and the median, and its failure for the log
x0 = crp[:50]
for f_, nm in ((np.mean, 'mean'), (np.median, 'median')):
    assert abs(f_(x0 + 3.0) - (f_(x0) + 3.0)) < 1e-9 and abs(f_(2.5 * x0) - 2.5 * f_(x0)) < 1e-9
wp2 = (rh(m_raw, 3), rh(np.log10(m_raw), 3), rh(m_log, 3), rh(10 ** m_log, 2))
print('    rounded', wp2)

# Worked problem 3: what area shows in a pie, a bullseye and a coxcomb (ages 40 to 59).
s = cnt / cnt.sum()
ang = 360 * s
C = np.cumsum(s)
bull = np.diff(np.concatenate([[0], C ** 2]))          # ring areas with radius = cumulative share, normal innermost
cox = s ** 2 / (s ** 2).sum()                           # equal angles, radius proportional to the share
print('  WP3: shares', np.round(s, 4).tolist(), 'pie angles', np.round(ang, 1).tolist())
print('    bullseye area shares', np.round(bull, 4).tolist(), '; coxcomb area shares', np.round(cox, 4).tolist())
assert abs(bull.sum() - 1) < 1e-12 and abs(cox.sum() - 1) < 1e-12
# with the radius proportional to the square root of the share, the coxcomb's areas are the shares again
assert np.allclose(np.sqrt(s) ** 2 / (np.sqrt(s) ** 2).sum(), s)
wp3 = dict(ang=[rh(a_, 1) for a_ in ang], bull=[rh(b_, 3) for b_ in bull], cox=[rh(c_, 3) for c_ in cox])
print('    rounded', wp3)
assert wp1 == {'slope': 146.0, 'empty': 14.0, 'r0': 14.0, 'r1': 109.0}
assert [rh(x, 1) for x in incs] == [146.2, 145.5, 145.5, 145.6]
assert wp2 == (4.17, 0.62, 0.312, 2.05)
assert wp3 == {'ang': [129.6, 52.2, 93.3, 84.9], 'bull': [0.13, 0.126, 0.329, 0.416],
               'cox': [0.474, 0.077, 0.246, 0.203]}
assert rh(cox.max() / cox.min(), 1) == 6.2 and rh(s.max() / s.min(), 1) == 2.5
print('  review-pass asserts passed')

print('== Review corrections (Nov 2026)')
last_step = (r_[-1] - r_[-2]) / (ns[-1] - ns[-2])
print(f'  rasterized file, last step: {last_step:.2f} bytes a point')
assert rh(last_step, 1) == 9.6
print('  correction asserts passed')

# ------------------------------------------------------------------ review pass (Dec 2026)
# Added in the Data Science part 4 revision. Section A runs everywhere; section B runs only where
# seaborn and plotly are installed (not in the system Python): the revision ran it on 27 December
# 2026 in a scratch environment with Python 3.13.5, seaborn 0.13.2, plotly 7.3.0, pandas 2.2.3,
# matplotlib 3.10.1, NumPy 2.2.5, SciPy 1.15.2 and Pillow 11.2.1, and asserts its numbers only
# under seaborn 0.13.2 and plotly 7.3.0.
print('\n== Review pass (Dec 2026)')
import inspect  # noqa: E402
import re  # noqa: E402
import tempfile  # noqa: E402
import pandas as pd  # noqa: E402
from pathlib import Path  # noqa: E402

# A1. What the vector file holds: one <use> element per point.
plt.rcParams['svg.hashsalt'] = 'omnipedia'
fig, ax = plt.subplots(figsize=(6, 4))
ax.scatter(P.age, P.sbp, s=4, alpha=0.3)
buf = io.BytesIO()
fig.savefig(buf, format='svg', metadata={'Date': None})
plt.close(fig)
svg = buf.getvalue().decode('utf-8')
grp = svg[svg.index('<g id="PathCollection_1">'):]
grp = grp[:grp.index('</g>')]
uses = re.findall(r'<use [^>]*/>', grp)
print(f'  A1: <use> elements in the scatter group of the vector SVG: {len(uses)} (points {len(P)}); '
      f'mean length {np.mean([len(u) for u in uses]):.1f} characters; file {len(svg.encode())} bytes')
assert len(uses) == len(P) == 5247
use_len = float(np.mean([len(u) for u in uses]))
assert rh(use_len, 0) == 140 and rh(len(svg.encode()) / 1024, 1) == 763.1

# A2. Worked problem 1, rasterized file: bytes added per point at each step.
r_incs = [(r_[i + 1] - r_[i]) / (ns[i + 1] - ns[i]) for i in range(len(ns) - 1)]
print('  A2: rasterized SVG, bytes per added point by step:', [round(x, 1) for x in r_incs])
assert [rh(x, 1) for x in r_incs] == [32.7, 21.4, 15.8, 9.6]
assert all(r_incs[i + 1] < r_incs[i] for i in range(len(r_incs) - 1))

# A3. matplotlib's own statistic on a log axis is computed on the raw values (a coordinate change).
fig, ax = plt.subplots()
bp = ax.boxplot(crp, showmeans=True)
ax.set_yscale('log')
mpl_mean = float(bp['means'][0].get_ydata()[0])
plt.close(fig)
print(f'  A3: matplotlib boxplot mean marker on a log axis: {mpl_mean:.3f} mg/L (arithmetic mean {m_raw:.3f})')
assert abs(mpl_mean - m_raw) < 1e-9

# A4. The values filled below the CRP detection limit (0.15 mg/L, filled as 0.15/sqrt(2)) and the
# geometric mean under other fills.
A_ = ed.adults()
crp_s, below = A_.crp, A_.crp_below == 1
n_below = int((below & crp_s.notna()).sum())
gms = {}
for name, fill in (('0.15/sqrt(2)', ed.CRP_LOD / np.sqrt(2)), ('0.15', ed.CRP_LOD), ('0.075', ed.CRP_LOD / 2)):
    v = crp_s.where(~below, fill).dropna().to_numpy()
    gms[name] = 10 ** np.log10(v).mean()
print(f'  A4: CRP values filled below the detection limit: {n_below}; geometric mean by fill',
      {k: round(g, 4) for k, g in gms.items()})
assert n_below == 12 and rh(gms['0.15/sqrt(2)'], 2) == 2.05
assert max(abs(g - gms['0.15/sqrt(2)']) for g in gms.values()) < 0.005

# A5. Defaults read from the installed code: pandas DataFrame.hist bins; the site's raster threshold.
hist_bins = inspect.signature(pd.DataFrame.hist).parameters['bins'].default
wf = (Path(__file__).resolve().parents[2] / 'figures' / 'wikifig.py').read_text(encoding='utf-8')
raster_pts = int(re.search(r'^RASTER_POINTS = (\d+)', wf, flags=re.M).group(1))
print(f'  A5: pandas {pd.__version__} DataFrame.hist bins default {hist_bins}; wikifig RASTER_POINTS {raster_pts}')
assert raster_pts == 500
if pd.__version__ == '2.2.3':
    assert hist_bins == 10
# A6. Which statistics care about the order: the quartiles of CRP are the same computed on either
# scale (NumPy's default linear interpolation lands on tied values here), the mean is not, and the
# geometric mean is below the arithmetic mean (the inequality of arithmetic and geometric means).
srt = np.sort(crp)
q_raw = np.percentile(crp, [25, 50, 75])
q_log = 10 ** np.percentile(np.log10(crp), [25, 50, 75])
print(f'  A6: n {len(crp)} (even); middle values {srt[len(crp) // 2 - 1]}, {srt[len(crp) // 2]}; '
      f'quartiles raw {np.round(q_raw, 3).tolist()}, via log {np.round(q_log, 3).tolist()}')
assert len(crp) % 2 == 0 and srt[len(crp) // 2 - 1] == srt[len(crp) // 2] == 1.94
assert np.allclose(q_raw, q_log, rtol=0, atol=1e-9) and np.round(q_raw, 2).tolist() == [0.88, 1.94, 4.48]
assert 10 ** m_log < m_raw
print('  section A asserts passed')

# B. seaborn and plotly, where installed.
try:
    import seaborn as sns
    import plotly
    import plotly.express as px
except ImportError as e:
    print(f'  section B skipped ({e.name} not installed); run it in an environment with seaborn and plotly')
else:
    pin = sns.__version__ == '0.13.2' and plotly.__version__ == '7.3.0'
    print(f'  B: seaborn {sns.__version__}, plotly {plotly.__version__}, pandas {pd.__version__}, '
          f'matplotlib {matplotlib.__version__}; asserts {"on" if pin else "off (other versions)"}')
    # B1. One call, two statistics: seaborn's log_scale against a log axis set afterwards.
    tops = {}
    for label, kw in (('log_scale=True', dict(log_scale=True)), ('set_yscale("log") afterwards', {})):
        fig, ax = plt.subplots()
        sns.barplot(y=crp, ax=ax, errorbar=None, **kw)
        if not kw:
            ax.set_yscale('log')
        p_ = ax.patches[0]
        tops[label] = p_.get_y() + p_.get_height()
        assert ax.get_yscale() == 'log'
        plt.close(fig)
    print('  B1: barplot of CRP on a log axis, bar top (mg/L):', {k: round(v, 3) for k, v in tops.items()})
    if pin:
        assert abs(tops['log_scale=True'] - 10 ** m_log) < 1e-9
        assert abs(tops['set_yscale("log") afterwards'] - m_raw) < 1e-9
    # B2. Bootstrap error bars: unseeded runs differ, a seed repeats, and the spread over 30 seeds.
    S = A_[['sex', 'crp']].dropna().assign(sex_label=lambda d: d.sex.map({1: 'men', 2: 'women'}))

    def bars(seed):
        fig, ax = plt.subplots()
        sns.barplot(data=S, x='sex_label', y='crp', order=['men', 'women'], ax=ax, seed=seed)
        ends = [tuple(ln.get_ydata()) for ln in ax.lines]
        heights = [pt.get_height() for pt in ax.patches]
        plt.close(fig)
        return np.array(ends), heights

    sig = inspect.signature(sns.barplot).parameters
    e0, h0 = bars(0)
    e0b, _ = bars(0)
    u1, _ = bars(None)
    u2, _ = bars(None)
    ends30 = np.array([bars(s_)[0] for s_ in range(30)])     # seeds 0..29: (30, 2 groups, 2 ends)
    nsex = S.sex_label.value_counts()
    print(f'  B2: defaults errorbar={sig["errorbar"].default}, n_boot={sig["n_boot"].default}, '
          f'seed={sig["seed"].default}; n men {nsex["men"]}, women {nsex["women"]}')
    print('    means (bar heights):', [round(h, 3) for h in h0])
    print('    seed 0 intervals:', np.round(e0, 3).tolist(), '; repeated with seed 0 identical:', bool((e0 == e0b).all()))
    print('    two unseeded runs identical:', bool((u1 == u2).all()))
    rng_ = {g: {end: (ends30[:, i, j].min(), ends30[:, i, j].max()) for j, end in enumerate(('lower', 'upper'))}
            for i, g in enumerate(('men', 'women'))}
    print('    over seeds 0-29, range of each end:',
          {g: {k: (round(a, 3), round(b, 3)) for k, (a, b) in d.items()} for g, d in rng_.items()})
    if pin:
        assert sig['errorbar'].default == ('ci', 95) and sig['n_boot'].default == 1000 and sig['seed'].default is None
        pp = inspect.signature(sns.pointplot).parameters
        assert (pp['errorbar'].default, pp['n_boot'].default, pp['seed'].default) == (('ci', 95), 1000, None)
        assert (e0 == e0b).all() and not (u1 == u2).all()
        assert [rh(h, 2) for h in h0] == [3.62, 4.68] and (nsex['men'], nsex['women']) == (2478, 2668)
        assert [[rh(x, 3) for x in row] for row in e0] == [[3.306, 3.938], [4.362, 5.008]]
        assert {g: {k: (rh(a, 3), rh(b, 3)) for k, (a, b) in d.items()} for g, d in rng_.items()} == {
            'men': {'lower': (3.305, 3.346), 'upper': (3.911, 3.970)},
            'women': {'lower': (4.354, 4.387), 'upper': (4.968, 5.038)}}
    # B3. Density defaults and where an axes-level function draws without ax=.
    kd, vi = inspect.signature(sns.kdeplot).parameters, inspect.signature(sns.violinplot).parameters
    print(f'  B3: kdeplot bw_method={kd["bw_method"].default} cut={kd["cut"].default} '
          f'common_norm={kd["common_norm"].default}; violinplot cut={vi["cut"].default} '
          f'common_norm={vi["common_norm"].default} density_norm={vi["density_norm"].default}')
    fig, (left, right) = plt.subplots(1, 2)
    sns.histplot(x=P.sbp.to_numpy())
    n_left, n_right = len(left.patches), len(right.patches)
    plt.close(fig)
    print(f'    histplot without ax after a two-panel figure: left panel {n_left} bars, right panel {n_right}')
    kinds = {}
    for name, call in (('relplot', lambda: sns.relplot(data=P, x='age', y='sbp')),
                       ('pairplot', lambda: sns.pairplot(P[['age', 'sbp']].iloc[:200])),
                       ('scatterplot', lambda: sns.scatterplot(data=P, x='age', y='sbp'))):
        obj = call()
        kinds[name] = type(obj).__name__
        plt.close('all')
    print('    return types:', kinds)
    if pin:
        assert (kd['bw_method'].default, kd['cut'].default, kd['common_norm'].default) == ('scott', 3, True)
        assert (vi['cut'].default, vi['common_norm'].default, vi['density_norm'].default) == (2, False, 'area')
        assert n_left == 0 and n_right > 0
        assert kinds == {'relplot': 'FacetGrid', 'pairplot': 'PairGrid', 'scatterplot': 'Axes'}
    # B4. plotly: what the HTML file holds.
    import base64
    import json
    import os
    Q = P.join(A_[['seqn']]).assign(sex_label=lambda d: ed.adults().loc[d.index, 'sex'].map({1: 'men', 2: 'women'}))
    figp = px.scatter(Q, x='age', y='sbp', color='sex_label', opacity=0.3, hover_data=['seqn'])
    types = [t.type for t in figp.data]
    bundle = Path(plotly.__file__).parent / 'package_data' / 'plotly.min.js'
    pjs = re.search(r'plotly\.js v([0-9.]+)', bundle.read_text(encoding='utf-8')).group(1)
    hsz = {}
    with tempfile.TemporaryDirectory() as td:
        for label, f_, inc in (('5,247 points, plotly.js embedded', figp, True), ('5,247 points, plotly.js from CDN', figp, 'cdn'),
                               ('empty, plotly.js embedded', px.scatter(Q.iloc[:0], x='age', y='sbp'), True),
                               ('empty, plotly.js from CDN', px.scatter(Q.iloc[:0], x='age', y='sbp'), 'cdn')):
            fn = os.path.join(td, 'chart.html')
            f_.write_html(fn, include_plotlyjs=inc)
            hsz[label] = os.path.getsize(fn)
            if label == '5,247 points, plotly.js from CDN':
                h = open(fn, encoding='utf-8').read()
    traces, _ = json.JSONDecoder().raw_decode(h[h.find('[', h.find('Plotly.newPlot(')):])
    seqn_in_file = np.concatenate([np.frombuffer(base64.b64decode(t['customdata']['bdata']), dtype=t['customdata']['dtype'])
                                   for t in traces])
    t1000 = px.scatter(Q.iloc[:1000], x='age', y='sbp').data[0].type
    t1001 = px.scatter(Q.iloc[:1001], x='age', y='sbp').data[0].type
    try:
        px.scatter(x=[1], y=[1]).write_image(os.path.join(tempfile.gettempdir(), 'never.png'))
        static = 'written'
    except Exception as e:  # noqa: BLE001
        static = type(e).__name__
    same_default = figp.to_html(include_plotlyjs='cdn') == figp.to_html(include_plotlyjs='cdn')
    same_div_id = (figp.to_html(include_plotlyjs='cdn', div_id='sbp-age')
                   == figp.to_html(include_plotlyjs='cdn', div_id='sbp-age'))
    print(f'    two HTML exports identical: {same_default} by default, {same_div_id} with a fixed div_id')
    pd.options.plotting.backend = 'plotly'
    via_pandas = type(Q.plot.scatter(x='age', y='sbp')).__module__
    pd.options.plotting.backend = 'matplotlib'
    print(f'  B4: trace types {types}; bundled plotly.js {pjs}, {bundle.stat().st_size} bytes')
    print('    HTML sizes (bytes):', hsz)
    print(f'    respondent numbers in the CDN file: {len(seqn_in_file)} ({len(set(seqn_in_file.tolist()))} distinct)')
    print(f'    render_mode auto: 1,000 points -> {t1000}, 1,001 -> {t1001}; write_image without Kaleido: {static}; '
          f'pandas backend "plotly" returns {via_pandas}')
    if pin:
        assert types == ['scattergl', 'scattergl'] and (t1000, t1001) == ('scatter', 'scattergl')
        assert pjs == '4.4.0'
        assert hsz == {'5,247 points, plotly.js embedded': 4819509, '5,247 points, plotly.js from CDN': 100496,
                       'empty, plotly.js embedded': 4727206, 'empty, plotly.js from CDN': 8193}
        assert len(seqn_in_file) == len(set(seqn_in_file.tolist())) == 5247
        assert set(seqn_in_file.tolist()) == set(Q.seqn.astype(int).tolist())
        assert via_pandas.startswith('plotly.graph_objs')
        assert not same_default and same_div_id
    print('  section B asserts passed' if pin else '  section B printed (asserts need seaborn 0.13.2 and plotly 7.3.0)')

# ------------------------------------------------------------------ fix round (Dec 2026)
print('== Fix round (Dec 2026)')
# Counts and shares on the page that were printed but not asserted.
print(f'  CRP values {len(crp)}; shares at ages 40-59 {[rh(x, 4) for x in s]}')
assert len(crp) == 5146
assert [rh(x, 4) for x in s] == [0.3599, 0.1451, 0.2592, 0.2357]
assert cnt.tolist() == [568, 229, 409, 372]
try:
    import seaborn as sns
    import plotly
except ImportError as e:
    print(f'  seaborn/plotly part skipped ({e.name} not installed)')
else:
    pin = sns.__version__ == '0.13.2' and plotly.__version__ == '7.3.0'
    # The order of the calls decides the statistic: a log axis set before the seaborn call is
    # used as a scale (computed on the logarithms), one set afterwards only moves the drawing.
    res = {}
    for label in ('log_scale=True', 'set_yscale before', 'set_yscale after'):
        bar_ax, box_ax = plt.subplots()[1], plt.subplots()[1]
        kw = dict(log_scale=True) if label == 'log_scale=True' else {}
        if label == 'set_yscale before':
            bar_ax.set_yscale('log')
            box_ax.set_yscale('log')
        sns.barplot(y=crp, ax=bar_ax, errorbar=None, **kw)
        sns.boxplot(y=crp, ax=box_ax, **kw)
        if label == 'set_yscale after':
            bar_ax.set_yscale('log')
            box_ax.set_yscale('log')
        p_ = bar_ax.patches[0]
        # boxplot lines in seaborn 0.13.2: lower whisker, upper whisker, two caps, median, fliers
        ln = box_ax.lines
        res[label] = dict(bar=p_.get_y() + p_.get_height(),
                          box=[float(v) for v in ln[0].get_ydata()] + [float(v) for v in ln[1].get_ydata()],
                          median=float(ln[4].get_ydata()[0]), fliers=len(ln[5].get_ydata()))
        plt.close('all')
    for k, v in res.items():
        print(f'  {k:18s} bar top {v["bar"]:.3f}; box q1 {v["box"][0]:.2f} q3 {v["box"][2]:.2f}, '
              f'whiskers {v["box"][1]:.2f} to {v["box"][3]:.2f}, median {v["median"]:.2f}, points beyond {v["fliers"]}')
    # the fences computed directly, for comparison
    q1, q3 = np.percentile(crp, [25, 75])
    lq1, lq3 = np.percentile(np.log10(crp), [25, 75])
    up_raw, up_log = q3 + 1.5 * (q3 - q1), 10 ** (lq3 + 1.5 * (lq3 - lq1))
    lo_log = 10 ** (lq1 - 1.5 * (lq3 - lq1))
    n_raw = int((crp > up_raw).sum() + (crp < q1 - 1.5 * (q3 - q1)).sum())
    n_log = int((crp > up_log).sum() + (crp < lo_log).sum())
    print(f'  fences: raw upper {up_raw:.2f} ({n_raw} outside); log {lo_log:.3f} to {up_log:.2f} ({n_log} outside)')
    bundle = Path(plotly.__file__).parent / 'package_data' / 'plotly.min.js'
    print(f'  plotly.js bundle {bundle.stat().st_size} bytes')
    if pin:
        assert abs(res['set_yscale before']['bar'] - 10 ** m_log) < 1e-9
        assert abs(res['log_scale=True']['bar'] - 10 ** m_log) < 1e-9 and abs(res['set_yscale after']['bar'] - m_raw) < 1e-9
        for k in res:
            assert [rh(v, 2) for v in (res[k]['box'][0], res[k]['box'][2], res[k]['median'])] == [0.88, 4.48, 1.94]
        assert rh(res['log_scale=True']['box'][3], 2) == 51.23 and res['log_scale=True']['fliers'] == 32
        assert res['set_yscale before']['box'][3] == res['log_scale=True']['box'][3]
        assert res['set_yscale before']['fliers'] == 32
        assert rh(res['set_yscale after']['box'][3], 2) == 9.85 and res['set_yscale after']['fliers'] == 422
        assert (n_raw, n_log) == (422, 32)
        assert bundle.stat().st_size == 4715471
    print('  fix-round asserts passed')
