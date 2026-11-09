"""Figures for /wiki/speciation-in-neat.

    species-stacked.svg   sizes of the species over one XOR run (seed 0, delta_t = 3.0), and the
                          same seed with speciation switched off
    species-count.svg     median number of species per generation for each threshold condition
    hidden-share.svg      median share of genomes with a hidden node, with and without speciation

Data: tools/experiments/evolution/speciation_worked.py (Part 2 trajectories, seeds 0..29, cap
150 generations) on the NEAT implementation in neat.py.
Run: python tools/figures/speciation-in-neat.py   (a few minutes)
Set WIKIFIG_PREVIEW to a folder to also write PNG previews there.
"""
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import speciation_worked as sw  # noqa: E402

SLUG = 'speciation-in-neat'
PREVIEW = os.environ.get('WIKIFIG_PREVIEW')


def out(fig, name):
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight')
    save(fig, SLUG, name)


def medians(rows, key, G):
    vals = []
    for g in range(1, G + 1):
        live = [r[key][g - 1] for r in rows if len(r[key]) >= g]
        vals.append(np.median(live) if len(live) >= 5 else np.nan)
    return np.array(vals, dtype=float)


def stacked(data):
    run = data['delta_t = 3.0'][0]
    sizes = run['sizes']
    G = len(sizes)
    ids = sorted({k for s in sizes for k in s})
    mat = np.array([[s.get(i, 0) for s in sizes] for i in ids], dtype=float)
    # colour the species that live longest; the rest share muted tones
    life = (mat > 0).sum(axis=1)
    order = np.argsort(-life)
    top = set(order[:6].tolist())
    cols, k = [], 0
    for j in range(len(ids)):
        if j in top:
            cols.append(C.series[sorted(top).index(j) % 8])
        else:
            cols.append(['#3a3a4e', '#4a4a60'][j % 2])
    gens = np.arange(1, G + 1)
    fig, axes = plt.subplots(2, 1, figsize=(7, 5.2), sharex=True, gridspec_kw={'height_ratios': [3, 1]})
    ax = axes[0]
    polys = ax.stackplot(gens, mat, colors=cols, linewidth=0)
    for pc in polys:
        pc.set_rasterized(True)
    ax.set_ylim(0, 150)
    ax.set_xlim(1, G)
    ax.set_ylabel('genomes per species')
    ax.set_title(f'seed 0, $\\delta_t$ = 3.0: {len(ids)} species over {G} generations', fontsize=11)
    ax.grid(False)
    ax2 = axes[1]
    ax2.plot(gens, run['species'], color=C.text, lw=1.5)
    ax2.set_ylabel('species')
    ax2.set_xlabel('generation')
    ax2.set_ylim(0, max(run['species']) * 1.6)
    # events verified for seed 0 (see the article): the first species' representative reaching 20
    # genes (N = 20 shrinks every distance to it), and the population-stagnation rule
    for g, lab in [(46, 'a'), (55, 'b'), (100, 'c')]:
        for a in axes:
            a.axvline(g, color=C.text, lw=0.9, ls=':')
        ax2.text(g + 0.8, max(run['species']) * 1.35, lab, fontsize=10.5, color=C.text)
    print('stacked: seed 0 generations', G, 'species ever', len(ids), 'max at once', max(run['species']),
          'solved', run['solved'])
    out(fig, 'species-stacked.svg')


def species_count(data):
    G = 150
    gens = np.arange(1, G + 1)
    fig, ax = new(7, 3.9)
    styles = [('delta_t = 1.0', '1.0', C.series[0], '-'), ('delta_t = 2.0', '2.0', C.series[1], '--'),
              ('delta_t = 3.0', '3.0 (paper)', C.series[2], '-'), ('delta_t = 4.0', '4.0', C.series[3], '-.'),
              ('delta_t = 6.0', '6.0', C.series[4], ':'), ('dynamic, target 10', 'dynamic, target 10', C.series[6], '-')]
    for key, lab, col, ls in styles:
        m = medians(data[key], 'species', G)
        ax.plot(gens, m, color=col, ls=ls, lw=1.8,
                label='$\\delta_t$ = ' + lab if not key.startswith('dynamic') else lab)
        print('species', key, [m[g - 1] for g in (5, 10, 20, 50)])
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=10, handlelength=2.6)
    ax.set_yscale('log')
    ax.set_ylim(0.8, 200)
    ax.set_xlim(0, 100)
    ax.set_yticks([1, 2, 5, 10, 20, 50, 100])
    ax.set_yticklabels(['1', '2', '5', '10', '20', '50', '100'])
    ax.set_xlabel('generation')
    ax.set_ylabel('species (median over runs still going)')
    out(fig, 'species-count.svg')


def hidden_share(data):
    G = 150
    gens = np.arange(1, G + 1)
    fig, ax = new(7, 3.6)
    for key, lab, col, ls, at in [('delta_t = 3.0', 'speciation, $\\delta_t$ = 3.0', C.series[2], '-', 15),
                                  ('delta_t = 6.0', 'speciation, $\\delta_t$ = 6.0', C.series[4], ':', 48),
                                  ('no speciation', 'no speciation', C.series[1], '--', 70)]:
        m = medians(data[key], 'hidden_share', G)
        ax.plot(gens, m, color=col, ls=ls)
        ax.text(at, m[at - 1] + (0.05 if at != 15 else -0.12), lab, color=col, fontsize=10)
        print('hidden share', key, [round(m[g - 1], 2) for g in (5, 10, 20, 50, 100)])
    ax.set_ylim(0, 1.05)
    ax.set_xlim(0, 100)
    ax.set_xlabel('generation')
    ax.set_ylabel('share of genomes with\na hidden node (median)')
    out(fig, 'hidden-share.svg')


if __name__ == '__main__':
    data = sw.trajectories()
    stacked(data)
    species_count(data)
    hidden_share(data)
