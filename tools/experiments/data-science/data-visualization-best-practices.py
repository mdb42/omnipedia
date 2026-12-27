"""Numbers for the Library article data-visualization-best-practices.

1. Blood pressure categories of the 2017 ACC/AHA guideline (descdata.bp_category) by age group
   among the NHANES 2017-2018 adults with both a systolic and a diastolic reading
   (exploredata.adults()), for the pie, stacked-bar and grouped-dot comparison.
2. Lightness along colour maps: CIELAB L* (D65 white) of matplotlib's jet, hsv, viridis and
   cividis at 256 points, the number of reversals in L*, and the range of L*.
3. Colour-vision deficiency: colours simulated for protanopia and deuteranopia with the
   severity-1.0 matrices of Machado, Oliveira and Fernandes (2009), applied to linear RGB;
   CIE76 colour differences (Delta E*ab) between pairs before and after, and WCAG 2 relative
   luminance and contrast ratios.
Deterministic. Writes data/data-visualization-best-practices.json.

Run: python tools/experiments/data-science/data-visualization-best-practices.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402
import exploredata as ed  # noqa: E402

out = {}

# ------------------------------------------------------------------ 1. BP categories by age
print('== 1. Blood pressure category by age group')
A = ed.adults().dropna(subset=['sbp', 'dbp'])
cat = ed.descdata.bp_category(A.sbp, A.dbp)
groups = [(18, 39), (40, 59), (60, 80)]
names = ed.descdata.BPCAT
shares = []
for lo, hi in groups:
    m = ((A.age >= lo) & (A.age <= hi)).to_numpy()
    c = np.bincount(cat[m], minlength=4)
    shares.append(c / c.sum())
    print(f'  ages {lo}-{hi}: n {m.sum()}, counts {c.tolist()}, shares ' +
          ', '.join(f'{nm} {s:.4f}' for nm, s in zip(names, c / c.sum())))
shares = np.array(shares)
d = shares[1, 2] - shares[1, 3]
print(f'  ages 40-59: stage 1 minus stage 2 = {100 * d:.2f} points = {360 * d:.2f} degrees of a pie')
print(f'  adults with both readings {len(A)}')
out['bp'] = dict(groups=[f'{a}-{b}' if b < 80 else f'{a}+' for a, b in groups], names=names, shares=shares)

# ------------------------------------------------------------------ colour helpers


def srgb_to_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


M_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
WHITE = M_XYZ @ np.ones(3)


def lab(rgb):
    """CIELAB (D65) of sRGB colours in [0, 1], shape (..., 3)."""
    xyz = srgb_to_linear(rgb) @ M_XYZ.T / WHITE
    d = 6 / 29
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4 / 29)
    L = 116 * f[..., 1] - 16
    return np.stack([L, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def hex2rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


# ------------------------------------------------------------------ 2. colour maps
print('== 2. Lightness along colour maps')
import matplotlib  # noqa: E402
matplotlib.use('Agg')
from matplotlib import colormaps  # noqa: E402
t = np.linspace(0, 1, 256)
maps = {}
for name in ('jet', 'hsv', 'viridis', 'cividis', 'gray'):
    rgb = colormaps[name](t)[:, :3]
    L = lab(rgb)[:, 0]
    dL = np.sign(np.diff(L))
    dL = dL[dL != 0]
    rev = int((dL[1:] != dL[:-1]).sum())
    maps[name] = dict(L=L, rgb=rgb)
    print(f'  {name:8s} L* from {L[0]:.1f} to {L[-1]:.1f}; min {L.min():.1f} at t={t[L.argmin()]:.2f}, '
          f'max {L.max():.1f} at t={t[L.argmax()]:.2f}; reversals of direction {rev}')
jl = maps['jet']['L']
print(f'  jet: L* at t = 0.35, 0.5, 0.65 = {np.interp(0.35, t, jl):.1f}, {np.interp(0.5, t, jl):.1f}, '
      f'{np.interp(0.65, t, jl):.1f}; largest step in L* between neighbours {np.abs(np.diff(jl)).max():.2f}, '
      f'viridis {np.abs(np.diff(maps["viridis"]["L"])).max():.2f}')
out['maps'] = {k: dict(L=v['L'], rgb=v['rgb'][::8]) for k, v in maps.items()}

# ------------------------------------------------------------------ 3. CVD
print('== 3. Colour-vision deficiency (Machado et al. 2009, severity 1.0)')
MACHADO = {
    'protanopia': np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216],
                            [-0.003882, -0.048116, 1.051998]]),
    'deuteranopia': np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
                              [-0.011820, 0.042940, 0.968881]]),
}


def simulate(rgb, kind):
    return linear_to_srgb(srgb_to_linear(rgb) @ MACHADO[kind].T)


def rel_lum(rgb):
    return float(srgb_to_linear(rgb) @ np.array([0.2126, 0.7152, 0.0722]))


def contrast(a, b):
    la, lb = sorted([rel_lum(a), rel_lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


pairs = {
    'red/green (matplotlib tab:red, tab:green)': ('#d62728', '#2ca02c'),
    'pure red/green': ('#ff0000', '#00ff00'),
    'blue/orange (site palette)': ('#3987e5', '#d95926'),
    'Okabe-Ito blue/vermilion': ('#0072b2', '#d55e00'),
}
cvd = {}
for name, (a, b) in pairs.items():
    ra, rb = hex2rgb(a), hex2rgb(b)
    row = {'normal': float(np.linalg.norm(lab(ra) - lab(rb)))}
    for kind in MACHADO:
        sa, sb = simulate(ra, kind), simulate(rb, kind)
        row[kind] = float(np.linalg.norm(lab(sa) - lab(sb)))
        row[kind + '_hex'] = ['#%02x%02x%02x' % tuple(int(round(255 * v)) for v in s) for s in (sa, sb)]
    row['contrast'] = contrast(ra, rb)
    row['L'] = [float(lab(ra)[0]), float(lab(rb)[0])]
    row['hex'] = [a, b]
    cvd[name] = row
    print(f'  {name}: Delta E normal {row["normal"]:.1f}, protanopia {row["protanopia"]:.1f}, '
          f'deuteranopia {row["deuteranopia"]:.1f}; L* {row["L"][0]:.1f} vs {row["L"][1]:.1f}; '
          f'WCAG contrast {row["contrast"]:.2f}; simulated deuteranopia {row["deuteranopia_hex"]}')
site = ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#008300', '#9085e9', '#e66767']
tab10 = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']
for pname, pal in (('site', site), ('tab10', tab10)):
    for kind in MACHADO:
        P = np.array([lab(simulate(hex2rgb(h), kind)) for h in pal])
        dmin, ij = 1e9, None
        for i in range(len(pal)):
            for j in range(i + 1, len(pal)):
                dd = np.linalg.norm(P[i] - P[j])
                if dd < dmin:
                    dmin, ij = dd, (pal[i], pal[j])
        print(f'  palette {pname} under {kind}: smallest Delta E between two of its 8 colours {dmin:.1f} {ij}')
out['cvd'] = cvd
out['palettes'] = {'site': site, 'tab10': tab10,
                   'site_deut': ['#%02x%02x%02x' % tuple(int(round(255 * v)) for v in simulate(hex2rgb(h), 'deuteranopia')) for h in site],
                   'tab10_deut': ['#%02x%02x%02x' % tuple(int(round(255 * v)) for v in simulate(hex2rgb(h), 'deuteranopia')) for h in tab10]}

save('data-visualization-best-practices', jsonable(out))

# ------------------------------------------------------------------ review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rh(x, nd):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


# Numbers on the page, asserted.
assert len(A) == 5232 and rh(100 * d, 2) == 2.34 and rh(360 * d, 1) == 8.4
rg = cvd['red/green (matplotlib tab:red, tab:green)']
assert rh(rg['normal'], 1) == 119.8 and rh(rg['protanopia'], 1) == 37.6 and rh(rg['deuteranopia'], 1) == 7.3
bo = cvd['blue/orange (site palette)']
assert rh(bo['normal'], 1) == 113.9 and rh(bo['contrast'], 2) == 1.07

# Worked problem 1: Delta E between tab:red and tab:green, step by step.
print('  WP1: tab:red #d62728 and tab:green #2ca02c')
steps = {}
for name, hx in (('red', '#d62728'), ('green', '#2ca02c')):
    c = hex2rgb(hx)
    lin = srgb_to_linear(c)
    xyz = M_XYZ @ lin
    L_ = lab(c)
    steps[name] = (c, lin, xyz, L_)
    print(f'    {name}: sRGB {np.round(c, 4).tolist()}; linear {np.round(lin, 4).tolist()}; '
          f'XYZ {np.round(xyz, 4).tolist()}; Lab {np.round(L_, 2).tolist()}')
dL_, da_, db_ = steps['red'][3] - steps['green'][3]
dE = float(np.sqrt(dL_ ** 2 + da_ ** 2 + db_ ** 2))
print(f'    differences L {dL_:.2f}, a {da_:.2f}, b {db_:.2f}; Delta E {dE:.1f}; share of Delta E^2 from a*: '
      f'{da_ ** 2 / dE ** 2:.3f}')
assert rh(dE, 1) == 119.8
sim = {k: (lab(simulate(hex2rgb('#d62728'), 'deuteranopia')), lab(simulate(hex2rgb('#2ca02c'), 'deuteranopia')))
       for k in ('d',)}
sd_r, sd_g = sim['d']
print(f'    deuteranopia: red -> Lab {np.round(sd_r, 2).tolist()}, green -> Lab {np.round(sd_g, 2).tolist()}; '
      f'Delta E {np.linalg.norm(sd_r - sd_g):.1f}')
wp1 = dict(red_lab=[rh(v, 1) for v in steps['red'][3]], green_lab=[rh(v, 1) for v in steps['green'][3]],
           dL=rh(dL_, 1), da=rh(da_, 1), db=rh(db_, 1), share_a=rh(da_ ** 2 / dE ** 2, 2),
           red_lin=[rh(v, 4) for v in steps['red'][1]], green_lin=[rh(v, 4) for v in steps['green'][1]],
           red_Y=rh(steps['red'][2][1], 4), green_Y=rh(steps['green'][2][1], 4),
           sim_r=[rh(v, 1) for v in sd_r], sim_g=[rh(v, 1) for v in sd_g])
print('    rounded', wp1)

# Worked problem 2: the site's blue and orange: where the Delta E lives, and the WCAG ratio.
lb, lo_ = lab(hex2rgb('#3987e5')), lab(hex2rgb('#d95926'))
dd2 = lb - lo_
Yb, Yo = rel_lum(hex2rgb('#3987e5')), rel_lum(hex2rgb('#d95926'))
print(f'  WP2: blue Lab {np.round(lb, 2).tolist()}, orange Lab {np.round(lo_, 2).tolist()}; '
      f'share of Delta E^2 from L*: {dd2[0] ** 2 / (dd2 ** 2).sum():.5f}; Y {Yb:.4f} and {Yo:.4f}; '
      f'ratio {(max(Yb, Yo) + 0.05) / (min(Yb, Yo) + 0.05):.3f}')
wp2 = dict(dL=rh(dd2[0], 2), share_L=rh(dd2[0] ** 2 / (dd2 ** 2).sum(), 4), Yb=rh(Yb, 4), Yo=rh(Yo, 4),
           ratio=rh((max(Yb, Yo) + 0.05) / (min(Yb, Yo) + 0.05), 2))
print('    rounded', wp2)
# adjacent slots of the site palette under each simulation
adj = {}
for kind in MACHADO:
    P_ = np.array([lab(simulate(hex2rgb(h), kind)) for h in site])
    adj[kind] = min(float(np.linalg.norm(P_[i] - P_[i + 1])) for i in range(len(site) - 1))
P_n = np.array([lab(hex2rgb(h)) for h in site])
adj['normal'] = min(float(np.linalg.norm(P_n[i] - P_n[i + 1])) for i in range(len(site) - 1))
print('    smallest Delta E between adjacent site slots:', {k: round(v, 1) for k, v in adj.items()})

# Worked problem 3: two values that jet prints as the same gray.
L_end = jl[-1]
i_up = int(np.argmax(jl >= L_end))       # first t where jet's L* reaches its end value on the way up
t_up = np.interp(L_end, jl[i_up - 1:i_up + 1], t[i_up - 1:i_up + 1])
print(f'  WP3: jet L* at t=1 is {L_end:.1f}; the rising side reaches it at t = {t_up:.3f}')
# viridis: L* is increasing, so no two values share a gray
vl = maps['viridis']['L']
assert np.all(np.diff(vl) > 0)
# how far apart in L* are jet's t=0.35 and t=0.65 (an interval of the same width as 0 to 0.3)
print(f'    jet L* change over [0, 0.3]: {np.interp(0.3, t, jl) - jl[0]:.1f}; over [0.35, 0.65]: '
      f'{np.interp(0.65, t, jl) - np.interp(0.35, t, jl):.1f}; viridis over the same: '
      f'{np.interp(0.3, t, vl) - vl[0]:.1f} and {np.interp(0.65, t, vl) - np.interp(0.35, t, vl):.1f}')
wp3 = dict(t_up=rh(t_up, 3), j1=rh(np.interp(0.3, t, jl) - jl[0], 1),
           j2=rh(np.interp(0.65, t, jl) - np.interp(0.35, t, jl), 1),
           v1=rh(np.interp(0.3, t, vl) - vl[0], 1), v2=rh(np.interp(0.65, t, vl) - np.interp(0.35, t, vl), 1))
print('    rounded', wp3)
assert wp1 == {'red_lab': [46.8, 65.1, 44.4], 'green_lab': [57.9, -54.1, 48.7], 'dL': -11.1, 'da': 119.2,
               'db': -4.3, 'share_a': 0.99, 'red_lin': [0.6724, 0.0203, 0.0212],
               'green_lin': [0.0252, 0.3515, 0.0252], 'red_Y': 0.159, 'green_Y': 0.2586,
               'sim_r': [52.0, -4.8, 49.6], 'sim_g': [56.4, -4.6, 43.8]}
assert wp2 == {'dL': 1.88, 'share_L': 0.0003, 'Yb': 0.2385, 'Yo': 0.2204, 'ratio': 1.07}
assert rh(adj['protanopia'], 1) == 27.6 and rh(adj['deuteranopia'], 1) == 40.5 and rh(adj['normal'], 1) == 76.5
assert wp3 == {'t_up': 0.069, 'j1': 56.0, 'j2': 10.6, 'v1': 24.5, 'v2': 22.2}
print('  review-pass asserts passed')

print('== Review corrections (Nov 2026)')
pr = cvd['pure red/green']
assert rh(pr['normal'], 1) == 170.6 and rh(pr['deuteranopia'], 1) == 27.8 and rh(pr['protanopia'], 1) == 65.9
print('  correction asserts passed')

# ------------------------------------------------------------------ revision (Dec 2026)
print('\n== Revision (Dec 2026)')
# 1. The shares the page prints, and what the stacked bar hides: the base of the elevated segment
#    moves with the normal share, while the segment's own length changes little.
pct = {g: [rh(100 * v, 1) for v in shares[k]] for k, g in enumerate(['18-39', '40-59', '60+'])}
print('  shares in percent (1 dp):', pct)
base_el, len_el = 100 * shares[:, 0], 100 * shares[:, 1]
print(f'  elevated segment: base {np.round(base_el, 2).tolist()}, length {np.round(len_el, 2).tolist()}; '
      f'base falls {base_el[0] - base_el[2]:.2f} points from 18-39 to 60+, length rises {len_el[2] - len_el[0]:.2f}')

# 2. Lightness profiles: ends, peak, reversals of direction (same rule as section 2).
prof = {}
for name in ('jet', 'hsv', 'viridis', 'cividis', 'gray'):
    L_ = maps[name]['L']
    s_ = np.sign(np.diff(L_))
    s_ = s_[s_ != 0]
    prof[name] = dict(start=rh(L_[0], 1), end=rh(L_[-1], 1), max=rh(L_.max(), 1), t_max=rh(t[L_.argmax()], 2),
                      min=rh(L_.min(), 1), rev=int((s_[1:] != s_[:-1]).sum()))
print('  lightness profiles:', prof)

# 3. A grayscale check and a colour-vision check see different losses: |Delta L*| of each pair.
for name, row in cvd.items():
    print(f'  {name}: |Delta L*| {abs(row["L"][0] - row["L"][1]):.2f}; Delta E normal {row["normal"]:.2f}, '
          f'protanopia {row["protanopia"]:.2f}, deuteranopia {row["deuteranopia"]:.2f}; contrast {row["contrast"]:.3f}')

# 4. Palettes of eight colours: the closest pair with normal vision, under each simulation, and in
#    lightness alone. Okabe and Ito: the RGB values printed in their Fig. 16 (jfly.uni-koeln.de/color/).
#    seaborn 0.13.2: the first eight colours of "deep" (its default) and "colorblind", from
#    seaborn/palettes.py at tag v0.13.2.
okabe_ito = ['#000000', '#e69f00', '#56b4e9', '#009e73', '#f0e442', '#0072b2', '#d55e00', '#cc79a7']
sns_deep8 = ['#4C72B0', '#DD8452', '#55A868', '#C44E52', '#8172B3', '#937860', '#DA8BC3', '#8C8C8C']
sns_cb8 = ['#0173B2', '#DE8F05', '#029E73', '#D55E00', '#CC78BC', '#CA9161', '#FBAFE4', '#949494']
pals = {'site': site, 'tab10': tab10, 'okabe_ito': okabe_ito, 'seaborn_deep': sns_deep8, 'seaborn_colorblind': sns_cb8}


def closest(pal, view):
    if view == 'normal':
        P = np.array([lab(hex2rgb(h)) for h in pal])
    elif view == 'lightness':
        P = np.array([lab(hex2rgb(h))[:1] for h in pal])
    else:
        P = np.array([lab(simulate(hex2rgb(h), view)) for h in pal])
    ds = sorted((float(np.linalg.norm(P[i] - P[j])), pal[i], pal[j])
                for i in range(len(pal)) for j in range(i + 1, len(pal)))
    return ds[0], ds[1][0]


close = {}
for pname, pal in pals.items():
    for view in ('normal', 'protanopia', 'deuteranopia', 'lightness'):
        (dmin, a_, b_), second = closest(pal, view)
        close[(pname, view)] = (dmin, a_, b_)
        print(f'  palette {pname:18s} {view:12s}: closest pair {a_} {b_} at {dmin:.2f} (next {second:.2f})')
deep_gr = cvd_pair = (hex2rgb('#55A868'), hex2rgb('#C44E52'))
deep_gr_d = float(np.linalg.norm(lab(simulate(deep_gr[0], 'deuteranopia')) - lab(simulate(deep_gr[1], 'deuteranopia'))))
deep_gr_n = float(np.linalg.norm(lab(deep_gr[0]) - lab(deep_gr[1])))
print(f'  seaborn deep green #55A868 and red #C44E52: Delta E normal {deep_gr_n:.2f}, deuteranopia {deep_gr_d:.2f}')


# 5. A convention the simulated numbers depend on: the matrices applied to linear RGB (as above) or
#    directly to the gamma-encoded sRGB values.
def simulate_encoded(rgb, kind):
    return np.clip(np.asarray(rgb, float) @ MACHADO[kind].T, 0, 1)


enc = {}
for name, (a, b) in pairs.items():
    ra, rb = hex2rgb(a), hex2rgb(b)
    enc[name] = {k: float(np.linalg.norm(lab(simulate_encoded(ra, k)) - lab(simulate_encoded(rb, k)))) for k in MACHADO}
    print(f'  {name}: matrices on encoded sRGB: protanopia {enc[name]["protanopia"]:.2f}, '
          f'deuteranopia {enc[name]["deuteranopia"]:.2f} (on linear RGB: {cvd[name]["protanopia"]:.2f}, '
          f'{cvd[name]["deuteranopia"]:.2f})')

# Numbers on the revised page, asserted (rounded half up from the unrounded values, as printed).
assert pct == {'18-39': [65.6, 13.4, 15.3, 5.7], '40-59': [36.0, 14.5, 25.9, 23.6], '60+': [20.0, 18.4, 21.9, 39.7]}
assert rh(base_el[0] - base_el[2], 1) == 45.6 and rh(len_el[2] - len_el[0], 1) == 5.0
assert [m.sum() for m in [((A.age >= lo) & (A.age <= hi)).to_numpy() for lo, hi in groups]] == [1742, 1578, 1912]
assert prof['jet'] == {'start': 12.9, 'end': 25.4, 'max': 95.9, 't_max': 0.64, 'min': 12.9, 'rev': 3}
assert prof['hsv']['rev'] == 5 and prof['viridis']['rev'] == 0 and prof['cividis']['rev'] == 0
assert (prof['viridis']['start'], prof['viridis']['end'], prof['cividis']['start'], prof['cividis']['end']) == \
    (14.9, 90.9, 13.9, 91.2)
oi = cvd['Okabe-Ito blue/vermilion']
assert (rh(oi['normal'], 1), rh(oi['protanopia'], 1), rh(oi['deuteranopia'], 1), rh(oi['contrast'], 2)) == \
    (114.6, 91.9, 108.4, 1.34)
assert rh(bo['protanopia'], 1) == 97.3 and rh(bo['deuteranopia'], 1) == 113.8
assert rh(abs(pr['L'][0] - pr['L'][1]), 1) == 34.5 and rh(rg['contrast'], 2) == 1.48
assert [rh(v, 1) for v in bo['L']] == [55.9, 54.1]
got = {k: (rh(v[0], 2), v[1], v[2]) for k, v in close.items() if k[1] != 'normal'}
assert got == {
    ('site', 'protanopia'): (2.50, '#3987e5', '#9085e9'), ('site', 'deuteranopia'): (4.75, '#199e70', '#d55181'),
    ('site', 'lightness'): (0.45, '#d95926', '#d55181'),
    ('tab10', 'protanopia'): (4.64, '#ff7f0e', '#2ca02c'), ('tab10', 'deuteranopia'): (7.31, '#2ca02c', '#d62728'),
    ('tab10', 'lightness'): (1.14, '#1f77b4', '#d62728'),
    ('okabe_ito', 'protanopia'): (20.66, '#56b4e9', '#cc79a7'), ('okabe_ito', 'deuteranopia'): (17.03, '#e69f00', '#f0e442'),
    ('okabe_ito', 'lightness'): (0.78, '#e69f00', '#56b4e9'),
    ('seaborn_deep', 'protanopia'): (2.73, '#4C72B0', '#8172B3'), ('seaborn_deep', 'deuteranopia'): (8.58, '#4C72B0', '#8172B3'),
    ('seaborn_deep', 'lightness'): (0.59, '#8172B3', '#937860'),
    ('seaborn_colorblind', 'protanopia'): (12.78, '#029E73', '#CA9161'),
    ('seaborn_colorblind', 'deuteranopia'): (10.81, '#029E73', '#949494'),
    ('seaborn_colorblind', 'lightness'): (0.25, '#CC78BC', '#949494')}, got
assert rh(deep_gr_n, 1) == 88.1 and rh(deep_gr_d, 1) == 9.6
assert (rh(enc['red/green (matplotlib tab:red, tab:green)']['protanopia'], 1),
        rh(enc['red/green (matplotlib tab:red, tab:green)']['deuteranopia'], 1)) == (51.6, 17.9)
assert (rh(enc['blue/orange (site palette)']['protanopia'], 1),
        rh(enc['blue/orange (site palette)']['deuteranopia'], 1)) == (94.2, 108.8)
# every one of the five palettes has a pair within 1.14 of each other in L*, and the largest of the five
# closest-pair differences under protanopia and deuteranopia belongs to Okabe and Ito's palette
assert max(close[(p, 'lightness')][0] for p in pals) == close[('tab10', 'lightness')][0]
assert max(pals, key=lambda p: close[(p, 'protanopia')][0]) == 'okabe_ito'
assert max(pals, key=lambda p: close[(p, 'deuteranopia')][0]) == 'okabe_ito'
print('  revision asserts passed')

# Worked problems 1 and 2 and the In Python note: the remaining printed values, asserted.
assert [rh(v, 4) for v in steps['red'][0]] == [0.8392, 0.1529, 0.1569]
assert [rh(v, 4) for v in steps['green'][0]] == [0.1725, 0.6275, 0.1725]
assert [rh(v, 2) for v in lb] == [55.94, 8.08, -54.48] and [rh(v, 2) for v in lo_] == [54.07, 47.76, 52.32]
assert rg['deuteranopia_hex'] == ['#8b7c1f', '#968838']
assert rh(abs(da_) ** 2 / dE ** 2, 2) == 0.99 and abs(dd2[2]) > abs(dd2[1]) > abs(dd2[0])   # WP2: mostly in b*
print('  worked-problem asserts passed')

# ------------------------------------------------------------------ fix round (Dec 2026)
print('== Fix round (Dec 2026)')
# The two blue-orange pairs differ in lightness by different amounts (the opening names this site's pair).
assert rh(abs(oi['L'][0] - oi['L'][1]), 2) == 8.21 and rh(abs(bo['L'][0] - bo['L'][1]), 2) == 1.88
# Diverging maps: lightness peaks near the middle and falls toward both ends, so order is carried by
# lightness away from the centre in each direction, and hue tells the two sides apart.
div = {}
for name in ('RdBu', 'coolwarm'):
    L_ = lab(colormaps[name](t)[:, :3])[:, 0]
    s_ = np.sign(np.diff(L_))
    s_ = s_[s_ != 0]
    div[name] = dict(start=rh(L_[0], 1), end=rh(L_[-1], 1), max=rh(L_.max(), 1), t_max=rh(t[L_.argmax()], 2),
                     rev=int((s_[1:] != s_[:-1]).sum()))
print('  diverging lightness profiles:', div)
assert all(v['rev'] == 1 and 0.45 <= v['t_max'] <= 0.55 for v in div.values())
assert div == {'RdBu': {'start': 20.0, 'end': 20.1, 'max': 97.1, 't_max': 0.5, 'rev': 1},
               'coolwarm': {'start': 37.7, 'end': 37.7, 'max': 88.0, 't_max': 0.5, 'rev': 1}}
print('  fix-round asserts passed')
