"""Figures for /wiki/finite-fields-and-field-extensions: the field with nine elements
L = Z_3[x]/(x^2 + x + 2), with b = [x] written as the Greek letter beta.

1. f9-table.svg: its multiplication table (cells equal to 1 marked), elements listed in the
   order 1, beta, beta^2, ..., beta^7 so that the table shows the cyclic structure.
2. f9-powers.svg: the powers beta^0..beta^7 around a circle, each labelled with its value
   a + c*beta; the subfield Z_3 (beta^0 = 1, beta^4 = 2) and the square roots of 2
   (beta^2, beta^6) are marked.

Values match tools/experiments/abstract-algebra/finite-fields-and-field-extensions.py.

    python tools/figures/finite-fields-and-field-extensions.py [png_dir]
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'abstract-algebra'))

from wikifig import plt, C, new, save  # noqa: E402
from polyarith import P, Zmod, mul, divmod_poly  # noqa: E402

SLUG = 'finite-fields-and-field-extensions'
K3 = Zmod(3)
p = P(K3, [2, 1, 1])


def red(f):
    return divmod_poly(K3, f, p)[1]


def label(f):
    if not f:
        return '0'
    a = f[0]
    c = f[1] if len(f) > 1 else 0
    parts = []
    if c:
        parts.append(('' if c == 1 else str(c)) + 'β')
    if a:
        parts.append(str(a))
    return ' + '.join(parts)


powers = [P(K3, [1])]
for _ in range(7):
    powers.append(red(mul(K3, powers[-1], P(K3, [0, 1]))))
assert len(set(powers)) == 8
ELS = [()] + powers

# --- table
fig, ax = new(7.4, 6.2)
ax.set_aspect('equal')
ax.axis('off')
N = len(ELS)
W, H = 1.25, 0.8
for i, a in enumerate(ELS):
    for j, b in enumerate(ELS):
        v = red(mul(K3, a, b))
        x, y = (j + 1) * W, (N - i - 1) * H
        fc, fw = 'none', 'normal'
        if v == ():
            fc = C.series[1]
        elif v == (1,):
            fc, fw = C.series[0], 'bold'
        ax.add_patch(plt.Rectangle((x, y), W, H, facecolor=fc, alpha=0.38 if fc != 'none' else 1,
                                   edgecolor=C.grid, lw=0.6))
        ax.text(x + W / 2, y + H / 2, label(v), ha='center', va='center', fontsize=9, color=C.text, fontweight=fw)
    ax.text(W / 2, (N - i - 0.5) * H, label(a), ha='center', va='center', fontsize=9, color=C.muted)
    ax.text((i + 1.5) * W, N * H + H / 2, label(a), ha='center', va='center', fontsize=9, color=C.muted)
    if i >= 1:
        ax.text((i + 1.5) * W, (N + 1) * H + 0.05, f'β{"⁰¹²³⁴⁵⁶⁷"[i - 1]}', ha='center', va='bottom', fontsize=9,
                color=C.series[2])
        ax.text(-0.15, (N - i - 0.5) * H, f'β{"⁰¹²³⁴⁵⁶⁷"[i - 1]}', ha='right', va='center', fontsize=9,
                color=C.series[2])
ax.text(W / 2, N * H + H / 2, '×', ha='center', va='center', fontsize=11, color=C.text)
ax.set_xlim(-0.8, (N + 1) * W + 0.1)
ax.set_ylim(-0.75, (N + 1.6) * H)
ax.text((N + 1) * W / 2, -0.15, 'Shaded orange: products equal to 0.   Shaded blue, bold: products equal to 1.',
        ha='center', va='top', fontsize=9.5, color=C.text)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'f9-table.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'f9-table.svg')

# --- power cycle
fig, ax = new(6.0, 5.2)
ax.set_aspect('equal')
ax.axis('off')
R = 2.1
pts = []
for k in range(8):
    ang = math.pi / 2 - 2 * math.pi * k / 8
    pts.append((R * math.cos(ang), R * math.sin(ang)))
for k in range(8):
    x0, y0 = pts[k]
    x1, y1 = pts[(k + 1) % 8]
    ax.annotate('', xy=(x1 * 0.78 + x0 * 0.22, y1 * 0.78 + y0 * 0.22), xytext=(x0 * 0.78 + x1 * 0.22, y0 * 0.78 + y1 * 0.22),
                arrowprops=dict(arrowstyle='->', color=C.muted, lw=1))
for k in range(8):
    x, y = pts[k]
    if k in (0, 4):
        col = C.series[1]
    elif k in (2, 6):
        col = C.series[2]
    else:
        col = C.series[0]
    ax.plot(x, y, 'o', ms=46, color=col, alpha=0.25, mec=col, mew=1.4)
    ax.text(x, y + 0.08, f'β{"⁰¹²³⁴⁵⁶⁷"[k]}', ha='center', va='center', fontsize=12, color=C.text)
    ax.text(x, y - 0.17, label(powers[k]), ha='center', va='center', fontsize=8.5, color=C.text)
ax.text(0, 0.35, 'multiply by β', ha='center', va='center', fontsize=10, color=C.muted)
ax.text(0, 0.0, 'β² = −β − 2 = 2β + 1', ha='center', va='center', fontsize=10, color=C.muted)
ax.text(0, -0.35, 'β⁸ = 1', ha='center', va='center', fontsize=10, color=C.muted)
ax.text(-3.0, -2.75, '●', color=C.series[1], fontsize=10, va='center')
ax.text(-2.75, -2.75, 'the subfield Z₃: 1 and 2', fontsize=9.5, va='center', color=C.text)
ax.text(0.4, -2.75, '●', color=C.series[2], fontsize=10, va='center')
ax.text(0.65, -2.75, 'square roots of 2', fontsize=9.5, va='center', color=C.text)
ax.set_xlim(-3.1, 3.1)
ax.set_ylim(-3.0, 2.6)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'f9-powers.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'f9-powers.svg')
