"""Figures for the article master-slave-parallel-evaluation.

  cantu-paz-model.svg  Cantu-Paz's T_p = P T_c + n T_f / P for n = 64, T_c = 0.04 ms:
                       left, the two terms and their sum for T_f = 20 ms (log-log), with the
                       optimum P* = 179; right, speedup T_s / T_p against P for T_f = 20, 2
                       and 0.2 ms, each optimum marked, and the ideal line speedup = P
  amdahl.svg           Amdahl's speedup 1 / (s + (1 - s) / P) for s = 0.01, 0.05, 0.10, 0.25,
                       with the limits 1 / s
  measured.svg         the measured speedups of master_slave.py (table in the article, run of
                       November 2026 on an i9-9900K; the values below are copied from that
                       run's output) against the model's predictions, T_f = 20.2 ms
  timeline.svg         the virtual-time schedule of master_slave_model.py part 4: 4 workers,
                       3 generations of 8 evaluations, synchronous against asynchronous

Run: python tools/figures/master-slave-parallel-evaluation.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import master_slave_model as msm  # noqa: E402

SLUG = 'master-slave-parallel-evaluation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def cantu_paz():
    n, tc = msm.N, msm.TC
    P = np.logspace(0, np.log10(3000), 400)
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.8))
    tf = 20.0
    a.plot(P, P * tc, color=C.series[1], ls='--', lw=1.6)
    a.plot(P, n * tf / P, color=C.series[2], ls=':', lw=1.8)
    a.plot(P, msm.tp(P, n, tf, tc), color=C.series[0])
    ps = np.sqrt(n * tf / tc)
    a.plot([ps], [msm.tp(ps, n, tf, tc)], 'o', color=C.text, ms=6)
    a.annotate(f'P* = {ps:.0f}\n$T_p$ = {msm.tp(ps, n, tf, tc):.1f} ms', (ps, msm.tp(ps, n, tf, tc)),
               xytext=(12, 0.25), ha='center', fontsize=10, color=C.text,
               arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    a.text(1.1, 0.06, 'communication $P\\,T_c$', color=C.series[1], fontsize=10)
    a.text(1.2, 25, 'evaluation\n$nT_f/P$', color=C.series[2], fontsize=10)
    a.text(400, 60, 'total $T_p$', color=C.series[0], fontsize=10)
    a.set_xscale('log')
    a.set_yscale('log')
    a.set_ylim(0.03, 3000)
    a.set_xlabel('processors P')
    a.set_ylabel('time per generation (ms)')
    a.set_title('$T_f$ = 20 ms: the two terms')
    for k, tf in enumerate((20.0, 2.0, 0.2)):
        sp = n * tf / msm.tp(P, n, tf, tc)
        ps = np.sqrt(n * tf / tc)
        b.plot(P, sp, color=C.series[k], ls=['-', '--', '-.'][k],
               label=f'$T_f$ = {tf:g} ms: best {ps / 2:.0f}x at P = {ps:.0f}')
        b.plot([ps], [ps / 2], 'o', color=C.series[k], ms=6)
    b.legend(loc='lower right', fontsize=9, handlelength=2.2, borderaxespad=0.2)
    b.plot(P[P < 200], P[P < 200], color=C.muted, lw=1, ls=':')
    b.text(2.2, 7, 'speedup = P', color=C.muted, fontsize=9.5, rotation=38)
    b.set_xscale('log')
    b.set_yscale('log')
    b.set_ylim(0.15, 400)
    b.set_xlabel('processors P')
    b.set_ylabel('speedup $T_s/T_p$')
    b.set_title('speedup for three evaluation costs')
    fig.tight_layout()
    out(fig, 'cantu-paz-model.svg')


def amdahl():
    P = np.logspace(0, 3.2, 300)
    fig, ax = new(7, 3.6)
    for k, s in enumerate((0.01, 0.05, 0.10, 0.25)):
        sp = 1 / (s + (1 - s) / P)
        ax.plot(P, sp, color=C.series[k], ls=['-', '--', '-.', ':'][k])
        ax.axhline(1 / s, color=C.series[k], lw=0.8, ls=':', alpha=0.7)
        ax.text(1700, sp[-1] * 1.04, f's = {s:.2f}\nlimit {1 / s:.0f}', color=C.series[k],
                fontsize=9.5, va='bottom', ha='right')
    ax.plot(P[P < 120], P[P < 120], color=C.muted, lw=1, ls=':')
    ax.text(40, 70, 'speedup = P', color=C.muted, fontsize=9.5, rotation=36)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_ylim(0.9, 150)
    ax.set_xlabel('processors P')
    ax.set_ylabel('speedup')
    fig.tight_layout()
    out(fig, 'amdahl.svg')


# master_slave.py, Part 2, T_f = 20.2 ms (the article's table)
S = np.array([1, 2, 4, 8, 12, 16])
MEASURED = np.array([0.96, 1.88, 3.35, 4.61, 5.14, 5.41])
MODEL = np.array([1.00, 2.00, 3.99, 7.93, 11.82, 15.65])
TF_WORKER = np.array([21.1, 21.3, 22.8, 29.7, 36.5, 50.8])


def measured():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.5))
    a.plot(S, S, color=C.muted, lw=1, ls=':')
    a.plot(S, MODEL, 's--', color=C.series[0], ms=5)
    a.plot(S, MEASURED, 'o-', color=C.series[1], ms=6)
    a.text(16.6, MODEL[-1] - 1.3, 'model', color=C.series[0], fontsize=10, va='center')
    a.text(16.6, MEASURED[-1], 'measured', color=C.series[1], fontsize=10, va='center')
    a.text(3.2, 7.2, 'speedup = S', color=C.muted, fontsize=9.5, rotation=38)
    a.axvline(8, color=C.grid, lw=1)
    a.text(8.2, 0.5, '8 physical\ncores', color=C.muted, fontsize=9.5)
    a.set_xlim(0, 20)
    a.set_ylim(0, 17)
    a.set_xticks(S)
    a.set_xlabel('workers S')
    a.set_ylabel('speedup')
    a.set_title('$T_f$ = 20.2 ms')
    b.plot(S, TF_WORKER, 'o-', color=C.series[2], ms=6)
    b.axhline(20.2, color=C.muted, lw=1, ls=':')
    b.text(9, 15.5, 'serial $T_f$ = 20.2 ms', color=C.muted, fontsize=9.5)
    b.axvline(8, color=C.grid, lw=1)
    b.set_xticks(S)
    b.set_ylim(0, 56)
    b.set_xlabel('workers S')
    b.set_ylabel('ms per evaluation in a worker')
    b.set_title('one evaluation slows down')
    fig.tight_layout()
    out(fig, 'measured.svg')


def timeline():
    c, (ms, ls), (ma, la) = msm.timeline()
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True)
    shades = [C.series[0], C.series[2], C.series[3]]
    hatch = ['', '//', '..']
    for ax, (name, mk, log) in zip(axes, (('synchronous', ms, ls), ('asynchronous', ma, la))):
        for i, w, s, e in log:
            g = i // msm.TL_N
            ax.barh(w, e - s, left=s, height=0.72, color=shades[g], alpha=0.9,
                    edgecolor=C.bg, linewidth=1.2, hatch=hatch[g])
        if name == 'synchronous':
            ends = sorted({max(e for i, w, s, e in log if i // msm.TL_N == g) for g in range(msm.TL_G)})
            for t in ends[:-1]:
                ax.axvline(t, color=C.text, lw=1.2, ls='--')
            ax.text(ends[0] + 0.3, 3.62, 'barrier', color=C.text, fontsize=9.5, va='bottom')
        util = c.sum() / (msm.TL_S * mk)
        ax.set_title(f'{name}: finishes at {mk:.1f} ms, utilization {util:.2f}', fontsize=11, loc='left')
        ax.set_yticks(range(msm.TL_S))
        ax.set_yticklabels([f'worker {w + 1}' for w in range(msm.TL_S)])
        ax.set_ylim(-0.6, 3.9)
        ax.invert_yaxis()
        ax.grid(axis='y', visible=False)
    axes[1].set_xlabel('time (ms)')
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=shades[g], hatch=hatch[g], edgecolor=C.bg,
                     label=f'individuals {g * 8 + 1} to {g * 8 + 8}') for g in range(msm.TL_G)]
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.legend(handles=handles, loc='lower center', ncol=3, fontsize=9.5)
    out(fig, 'timeline.svg')


if __name__ == '__main__':
    cantu_paz()
    amdahl()
    measured()
    timeline()
