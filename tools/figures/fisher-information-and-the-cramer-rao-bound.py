"""Figure for the library article fisher-information-and-the-cramer-rao-bound.

curvature.svg: left, the binomial log-likelihood (from its maximum) for 10 cases in 40 and 100
cases in 400, each with the parabola whose curvature is the observed information; right, the
likelihood of the upper limit of a uniform distribution for five observations with maximum 0.9.

Run with the system Python (matplotlib): python tools/figures/fisher-information-and-the-cramer-rao-bound.py
"""
import numpy as np

from wikifig import C, new, save

SLUG = 'fisher-information-and-the-cramer-rao-bound'

fig, (ax, bx) = new(width=7.6, height=3.6, ncols=2, gridspec_kw={'width_ratios': [1.25, 1]})
p = np.linspace(0.08, 0.48, 801)
for (x, n), color, style, label, at in (((10, 40), C.series[0], '-', '10 of 40', (0.40, -1.25)),
                                        ((100, 400), C.series[1], '--', '100 of 400', (0.305, -5.2))):
    ll = x * np.log(p) + (n - x) * np.log(1 - p)
    ph = x / n
    top = x * np.log(ph) + (n - x) * np.log(1 - ph)
    ax.plot(p, ll - top, color=color, linestyle=style)
    J = x / ph ** 2 + (n - x) / (1 - ph) ** 2
    ax.plot(p, -0.5 * J * (p - ph) ** 2, color=color, linestyle=':', linewidth=1.3)
    ax.annotate(label, at, color=color, fontsize=11, ha='left')
ax.axvline(0.25, color=C.muted, linewidth=0.8)
ax.set_ylim(-6, 0.3)
ax.set_xlim(0.08, 0.48)
ax.set_xlabel('p')
ax.set_ylabel('log-likelihood minus its maximum')
ax.set_title('A proportion: curvature at the peak')

n, m = 5, 0.9
th = np.linspace(0.9, 1.8, 400)
bx.plot(th, th ** (-n), color=C.series[0])
bx.plot([0.5, 0.9], [0, 0], color=C.series[0])
bx.plot([0.9, 0.9], [0, m ** (-n)], color=C.series[0], linestyle=':', linewidth=1.3)
bx.plot([0.9], [m ** (-n)], 'o', color=C.series[0])
bx.annotate('largest\nobservation', (0.9, 0.02), xytext=(0.52, 0.55), color=C.text, fontsize=11,
            arrowprops={'arrowstyle': '-', 'color': C.muted})
bx.set_xlim(0.5, 1.8)
bx.set_ylim(-0.05, 1.85)
bx.set_xlabel('upper limit θ')
bx.set_ylabel('likelihood')
bx.set_title('A uniform limit: a cliff')
fig.tight_layout()
save(fig, SLUG, 'curvature.svg')
