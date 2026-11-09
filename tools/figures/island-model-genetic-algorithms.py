"""Figures for the article island-model-genetic-algorithms.

Data: tools/experiments/evolution/data/island_takeover.json and island_curves.json, written
by tools/experiments/evolution/island_dynamics.py; and island_model.py's part 1, rerun here
(30 seeds per configuration, all cores, about a minute).

  topologies.svg   five topologies of 8 islands with in-degree and diameter
  takeover.svg     median proportion of the best individual per generation (30 seeds):
                   panmictic, cellular 16 x 16 and 4 x 64, ring with tau = 1, 5, 20
  diversity.svg    Rastrigin: median gene diversity H (with interquartile band) and median
                   best value per generation for five configurations
  punctuated.svg   ring tau = 25: seed 0's best value in each island, and the search
                   improvements of all 30 seeds by generations since the last migration,
                   against isolated islands
  results.svg      island_model.py part 1: runs reaching Rastrigin's optimum and the
                   deceptive function's median best against the migration interval

Run: python tools/figures/island-model-genetic-algorithms.py [png_dir]
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EVO = HERE.parent / 'experiments' / 'evolution'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVO))
from wikifig import plt, C, new, save  # noqa: E402
import island_dynamics as idy  # noqa: E402
import island_model as im  # noqa: E402

SLUG = 'island-model-genetic-algorithms'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def draw_graph(ax, pos, sources, directed, title):
    for i, src in enumerate(sources):
        for j in src:
            (x0, y0), (x1, y1) = pos[j], pos[i]
            if directed:
                ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                            arrowprops=dict(arrowstyle='-|>', color=C.muted, lw=1.2,
                                            shrinkA=9, shrinkB=9, mutation_scale=11))
            elif j < i:
                ax.plot([x0, x1], [y0, y1], color=C.muted, lw=1.1, zorder=1)
    for k, (x, y) in enumerate(pos):
        ax.plot(x, y, 'o', ms=15, color=C.series[0], mec=C.bg, mew=1.5, zorder=3)
        ax.text(x, y, str(k), ha='center', va='center', fontsize=9, color='white', zorder=4)
    d = idy.diameter(sources)
    ax.set_title(f'{title}\ndegree {len(sources[0])}, diameter {d}', fontsize=9.5)
    ax.set_aspect('equal')
    ax.margins(0.14)
    ax.axis('off')


def topologies():
    ang = np.pi / 2 - 2 * np.pi * np.arange(8) / 8
    circle = list(zip(np.cos(ang), np.sin(ang)))
    grid = [(c * 0.75 - 1.1, 0.5 - r * 1.0) for r in range(2) for c in range(4)]
    cube = [(-0.75, -0.75), (0.45, -0.75), (-0.75, 0.45), (0.45, 0.45),
            (-0.3, -0.3), (0.9, -0.3), (-0.3, 0.9), (0.9, 0.9)]
    fig, axes = plt.subplots(1, 5, figsize=(7.6, 2.4))
    T = idy.TOPOLOGIES
    draw_graph(axes[0], circle, T['unidirectional ring'], True, 'one-way ring')
    draw_graph(axes[1], circle, T['bidirectional ring'], False, 'two-way ring')
    draw_graph(axes[2], grid, T['2 x 4 torus'], False, '2 x 4 torus')
    draw_graph(axes[3], cube, T['hypercube'], False, 'hypercube')
    draw_graph(axes[4], circle, T['fully connected'], False, 'complete')
    # torus wraparound edges drawn as stubs: the grid's left and right columns are linked
    ax = axes[2]
    for r in range(2):
        y = 0.5 - r
        ax.plot([-1.1, -1.45], [y, y], color=C.muted, lw=1.1, ls=':')
        ax.plot([1.15, 1.5], [y, y], color=C.muted, lw=1.1, ls=':')
    ax.set_xlim(-1.6, 1.65)
    fig.tight_layout(w_pad=1.5)
    out(fig, 'topologies.svg')


def takeover():
    data = json.loads((EVO / 'data' / 'island_takeover.json').read_text())
    fig, ax = new(7, 3.8)
    cases = [('panmictic', 'panmictic', '-'), ('ring, tau = 1', 'ring, every generation', '--'),
             ('cellular 16 x 16', 'cellular 16 x 16', '-.'), ('ring, tau = 5', 'ring, every 5', ':'),
             ('cellular 4 x 64', 'cellular 4 x 64', '-'), ('ring, tau = 20', 'ring, every 20', '--')]
    for k, (key, lab, ls) in enumerate(cases):
        y = np.array(data[key]['median_curve'])
        x = np.arange(len(y))
        t = np.median(data[key]['times'])
        ax.plot(x, y, color=C.series[k], ls=ls, lw=1.9, drawstyle='steps-post', label=f'{lab} ({t:.0f})')
    ax.legend(loc='lower right', fontsize=9.5, title='median takeover time', title_fontsize=9.5)
    ax.set_xlim(0, 160)
    ax.set_ylim(0, 1.03)
    ax.set_xlabel('generation')
    ax.set_ylabel('share of population that is the best')
    fig.tight_layout()
    out(fig, 'takeover.svg')


def diversity():
    data = json.loads((EVO / 'data' / 'island_curves.json').read_text())
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.7))
    styles = ['-', '--', '-.', ':', '-']
    keys = [c[2] for c in idy.CURVE_CASES]
    names = ['panmictic', 'isolated', 'ring, every 5', 'ring, every 25', 'fully connected,\nevery generation']
    g = np.arange(1, im.GENS + 1)
    for k, (key, nm) in enumerate(zip(keys, names)):
        d = data[key]
        a.fill_between(g, d['H_q1'], d['H_q3'], color=C.series[k], alpha=0.15, lw=0)
        a.plot(g, d['H'], color=C.series[k], ls=styles[k], lw=1.8)
        b.plot(g, np.maximum(d['best'], 1e-3), color=C.series[k], ls=styles[k], lw=1.8, label=nm)
    ypos = {0: 0.19, 1: 0.31, 2: 0.06, 3: 0.11, 4: 0.02}
    for k, nm in enumerate(names):
        a.text(252, ypos[k], nm.replace('\n', ' ') if k != 4 else 'fully connected', color=C.series[k],
               fontsize=9, va='center')
    a.set_xlim(0, 330)
    a.set_ylim(0, 0.5)
    a.set_xticks([0, 50, 100, 150, 200, 250])
    a.set_xlabel('generation')
    a.set_ylabel('gene diversity H')
    a.set_title('diversity')
    b.set_yscale('log')
    b.set_ylim(8e-4, 200)
    b.set_xlabel('generation')
    b.set_ylabel('median best f (0.001 = optimum)')
    b.set_title('best value (same lines)')
    fig.tight_layout()
    out(fig, 'diversity.svg')


def punctuated():
    data = json.loads((EVO / 'data' / 'island_curves.json').read_text())
    best = np.array(data['seed0_island_best_ring25'])        # (251, 8)
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.7), gridspec_kw={'width_ratios': [1.35, 1]})
    g = np.arange(best.shape[0])
    for m in range(25, 251, 25):
        a.axvline(m, color=C.grid, lw=1.0)
    for i in range(8):
        a.plot(g, np.maximum(best[:, i], 1e-3), color=C.series[i % 8], lw=1.3, drawstyle='steps-post')
    a.set_yscale('log')
    a.set_ylim(8e-4, 200)
    a.set_xlim(0, 250)
    a.set_xticks([0, 50, 100, 150, 200, 250])
    a.set_xlabel('generation (grid lines: migrations)')
    a.set_ylabel('best f in island (0.001 = optimum)')
    a.set_title('seed 0, eight islands', fontsize=11)
    ring = np.array(data['phase_counts_ring25'])
    iso = np.array(data['phase_counts_isolated'])
    ph = np.arange(1, 26)
    b.plot(ph, ring, 'o-', color=C.series[1], ms=4, lw=1.6)
    b.plot(ph, iso, 's--', color=C.series[2], ms=4, lw=1.4)
    b.text(13, 320, 'ring, migration every 25', color=C.series[1], fontsize=9.5, ha='center')
    b.text(13, 630, 'isolated islands', color=C.series[2], fontsize=9.5, ha='center')
    b.set_ylim(250, 680)
    b.set_xlabel('generations since last migration')
    b.set_ylabel('improvements, 30 runs')
    b.set_title('when islands improve', fontsize=11)
    fig.tight_layout()
    out(fig, 'punctuated.svg')


def results():
    configs = [('panmictic', 0), ('isolated', 0)]
    configs += [(t, tau) for t in ('ring', 'random', 'complete') for tau in im.TAUS]
    res = {}
    with Pool(os.cpu_count()) as pool:
        for problem in ('rastrigin', 'deceptive'):
            for config, tau in configs:
                r = pool.map(im.run, [(problem, config, tau, s) for s in im.SEEDS])
                res[(problem, config, tau)] = np.array([x[0] for x in r])
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.6))
    taus = np.array(im.TAUS)
    names = {'ring': 'ring', 'random': 'random', 'complete': 'fully connected'}
    for k, t in enumerate(('ring', 'random', 'complete')):
        hits = [int(np.sum(np.abs(res[('rastrigin', t, tau)]) < 1e-9)) for tau in taus]
        med = [np.median(res[('deceptive', t, tau)]) for tau in taus]
        print(f'  {t}: Rastrigin optimum hits {hits}; deceptive medians {med}')
        a.plot(taus, hits, ['o-', 's--', '^-.'][k], color=C.series[k], ms=6, label=names[t])
        b.plot(taus, med, ['o-', 's--', '^-.'][k], color=C.series[k], ms=6, label=names[t])
    for prob, ax in (('rastrigin', a), ('deceptive', b)):
        for k, (cfg, ls) in enumerate((('panmictic', ':'), ('isolated', '--'))):
            v = res[(prob, cfg, 0)]
            y = int(np.sum(np.abs(v) < 1e-9)) if prob == 'rastrigin' else np.median(v)
            print(f'  {prob} {cfg}: {y}')
            ax.axhline(y, color=C.muted, lw=1.2, ls=ls)
            if prob == 'rastrigin' and k == 1:
                continue
            lab = 'panmictic and isolated' if prob == 'rastrigin' else cfg
            ax.text(1.05, y + (0.6 if prob == 'rastrigin' else 0.25), lab, color=C.muted, fontsize=9,
                    va='bottom')
    for ax in (a, b):
        ax.set_xscale('log')
        ax.set_xticks(taus)
        ax.set_xticklabels([str(t) for t in taus])
        ax.set_xlabel('migration interval (generations)')
    a.set_ylim(-1, 31)
    a.set_ylabel('runs reaching the optimum (of 30)')
    a.set_title('Rastrigin', fontsize=11)
    a.legend(fontsize=9, loc='center left')
    b.set_ylabel('median best (optimum 300)')
    b.set_title('deceptive', fontsize=11)
    b.set_ylim(280, 292)
    fig.tight_layout()
    out(fig, 'results.svg')


if __name__ == '__main__':
    topologies()
    takeover()
    diversity()
    punctuated()
    results()
