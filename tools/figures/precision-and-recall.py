"""Figures for /library/precision-and-recall.

Run with the system python:  python tools/figures/precision-and-recall.py
The Cranfield sweep reads tools/experiments/eval_measures/cranfield_measures.json
(run cranfield_measures.py there first). A PNG copy goes to $WIKIFIG_PNG if set.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'precision-and-recall'
PNG = os.environ.get('WIKIFIG_PNG')
EXP = HERE.parents[0] / 'experiments' / 'eval_measures'


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def fbeta(P, R, beta):
    b2 = beta * beta
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.where(b2 * P + R > 0, (1 + b2) * P * R / (b2 * P + R), 0.0)


POINTS = [((0.4, 0.8), 'example\n(0.4, 0.8)', (0.06, -0.10)),
          ((0.002, 1.0), 'retrieve\neverything', (0.05, -0.17)),
          ((0.9, 0.1), 'lopsided\n(0.9, 0.1)', (-0.30, 0.07))]
LEVELS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


BOX = dict(boxstyle='round,pad=0.2', fc=C.bg, ec='none', alpha=0.85)


def label_right(ax, cs, rfun):
    # contour labels near the right edge, at P = 0.93, where they do not meet the annotations;
    # contours that end before the right edge are labelled near the bottom (arithmetic mean)
    pos = [(0.93, rfun(v)) if 0.03 < rfun(v) < 0.98 else (2 * v - 0.07, 0.07) for v in LEVELS]
    ax.clabel(cs, fmt='%.1f', fontsize=10, colors=C.text, inline_spacing=2, manual=pos)


def contour_panel(ax, Z, title, show_values, rfun):
    g = np.linspace(0.0005, 1, 401)
    P, R = np.meshgrid(g, g)
    cs = ax.contour(P, R, Z(P, R), levels=LEVELS, colors=[C.series[0]], linewidths=1.2)
    label_right(ax, cs, rfun)
    markers = ['o', 's', '^']
    for ((p, r), lab, (dx, dy)), mk, v in zip(POINTS, markers, show_values):
        ax.plot([p], [r], marker=mk, color=C.series[1], ms=8, zorder=5)
        ax.annotate(f'{lab}\n= {v:.3f}', (p, r), (p + dx, r + dy), fontsize=10, color=C.text,
                    va='center', bbox=BOX)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1.02)
    ax.set_aspect('equal')
    ax.set_xlabel('precision P'); ax.set_ylabel('recall R')
    ax.set_title(title)
    ax.grid(False)


def contours():
    fig, axes = new(width=7.4, height=4.0, ncols=2)
    am = lambda P, R: (P + R) / 2
    f1 = lambda P, R: fbeta(P, R, 1.0)
    contour_panel(axes[0], am, 'arithmetic mean (P + R) / 2',
                  [(p + r) / 2 for (p, r), _, _ in POINTS], lambda v: 2 * v - 0.93)
    contour_panel(axes[1], f1, 'harmonic mean $F_1$',
                  [float(fbeta(np.array(p), np.array(r), 1)) for (p, r), _, _ in POINTS],
                  lambda v: v * 0.93 / (2 * 0.93 - v))
    fig.tight_layout(w_pad=2.5)
    out(fig, 'mean-contours.svg')


def beta_contours():
    fig, axes = new(width=7.4, height=4.0, ncols=2)
    g = np.linspace(0.0005, 1, 401)
    P, R = np.meshgrid(g, g)
    for ax, beta in zip(axes, (0.5, 2.0)):
        cs = ax.contour(P, R, fbeta(P, R, beta), levels=LEVELS, colors=[C.series[0]], linewidths=1.2)
        b2 = beta * beta
        label_right(ax, cs, lambda v: v * b2 * 0.93 / ((1 + b2) * 0.93 - v))
        xs = np.linspace(0, min(1, 1 / beta), 50)
        ax.plot(xs, beta * xs, ls='--', color=C.series[2], lw=1.5)
        lx = 0.55 if beta < 1 else 0.36
        ax.text(lx, beta * lx + (0.02 if beta < 1 else 0.0), f'R = {beta:g} P', color=C.series[2], fontsize=10,
                rotation=0, ha='left' if beta < 1 else 'right', va='bottom', bbox=BOX)
        ax.plot([0.4], [0.8], marker='o', color=C.series[1], ms=8, zorder=5)
        v = float(fbeta(np.array(0.4), np.array(0.8), beta))
        ax.annotate(f'example: {v:.3f}', (0.4, 0.8), (0.08, 0.93), fontsize=10, color=C.text, bbox=BOX,
                    arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
        ax.set_xlim(0, 1); ax.set_ylim(0, 1.02); ax.set_aspect('equal'); ax.grid(False)
        ax.set_xlabel('precision P'); ax.set_ylabel('recall R')
        ax.set_title(f'$F_{{{beta:g}}}$' + (' (precision weighted)' if beta < 1 else ' (recall weighted)'))
    fig.tight_layout(w_pad=2.5)
    out(fig, 'f-beta-contours.svg')


def sweep():
    data = json.loads((EXP / 'cranfield_measures.json').read_text())['sweep']
    rels, R = data['rels'], data['R']
    ks = np.arange(1, len(rels) + 1)
    hits = np.cumsum(rels)
    P = hits / ks; Rc = hits / R
    F = np.where(hits > 0, 2 * P * Rc / np.maximum(P + Rc, 1e-12), 0)
    fig, ax = new(width=7, height=3.8)
    ax.plot(ks, P, color=C.series[0], lw=1.8)
    ax.plot(ks, Rc, color=C.series[1], lw=1.8, ls='--')
    ax.plot(ks, F, color=C.series[2], lw=1.8, ls=':')
    ax.set_xscale('log')
    kb = int(np.argmax(F)) + 1
    ax.plot([kb], [F[kb - 1]], 'o', color=C.series[2], ms=7)
    ax.annotate(f'best $F_1$ = {F[kb-1]:.3f}\nat {kb} documents', (kb, F[kb - 1]), (kb * 2.2, 0.62),
                fontsize=10, color=C.text, arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    ax.text(1.15, 0.90, 'precision', color=C.series[0], fontsize=11)
    ax.text(150, 0.66, 'recall', color=C.series[1], fontsize=11)
    ax.text(300, 0.13, '$F_1$', color=C.series[2], fontsize=11)
    ax.set_xlim(1, 1400); ax.set_ylim(0, 1.05)
    ax.set_xlabel('number of documents retrieved (log scale)')
    ax.set_ylabel('value')
    ax.set_title(f'BM25 on Cranfield query {data["qid"]} ({R} relevant documents of {data["N"]})')
    out(fig, 'cranfield-sweep.svg')


if __name__ == '__main__':
    contours()
    beta_contours()
    sweep()
