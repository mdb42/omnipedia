"""Figures for /wiki/direct-and-indirect-standardization.

Reads tools/experiments/applied-statistics/data/direct-and-indirect-standardization.json
(run tools/experiments/applied-statistics/direct-and-indirect-standardization.py first).
Run:  python tools/figures/direct-and-indirect-standardization.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'direct-and-indirect-standardization'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())
AGES = ['<1', '1-4', '5-14', '15-24', '25-34', '35-44', '45-54', '55-64', '65-74', '75-84', '85+']
AGES10 = ['0-4'] + AGES[2:]


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def reversal():
    y = D['y0713']
    ratio = np.array(y['r2013']) / np.array(y['r2007'])
    cr = y['crude'][1] / y['crude'][0]
    ad = y['adj'][1] / y['adj'][0]
    fig, ax = new(7, 3.8)
    x = np.arange(len(AGES))
    ax.plot(x, ratio, color=C.series[0], marker='o', linestyle='none', label='age-specific rate ratio')
    ax.axhline(1, color=C.muted, linewidth=1)
    ax.axhline(cr, color=C.series[1], linewidth=1.6, linestyle='--')
    ax.text(10.5, cr, f'crude\n{cr:.3f}', color=C.series[1], va='center', fontsize=11)
    ax.axhline(ad, color=C.series[2], linewidth=1.6, linestyle='-.')
    ax.text(10.5, ad, f'adjusted\n{ad:.3f}', color=C.series[2], va='center', fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels(AGES, rotation=45)
    ax.set_xlim(-0.5, 12.3)
    ax.set_ylim(0.8, 1.05)
    ax.set_xlabel('age group (years)')
    ax.set_ylabel('death rate, 2013 / 2007')
    ax.legend(loc='lower right', fontsize=11)
    out(fig, 'reversal-2007-2013.svg')


def standards():
    s = D['standards']
    ratio = np.array(D['y1019']['ratio'])
    fig, (a1, a2) = new(7, 6.6, nrows=2)
    x = np.arange(len(AGES))
    a1.bar(x, ratio - 1, bottom=1, color=[C.series[1] if r > 1 else C.series[0] for r in ratio])
    a1.axhline(1, color=C.muted, linewidth=1)
    a1.set_xticks(x)
    a1.set_xticklabels(AGES, rotation=45)
    a1.set_ylabel('death rate, 2019 / 2010')
    a1.set_title('Change in U.S. age-specific death rates, 2010 to 2019', loc='left')
    a1.text(4, 1.27, 'rose', color=C.series[1], fontsize=11, ha='center')
    a1.text(9, 0.86, 'fell', color=C.series[0], fontsize=11, ha='center')
    a1.set_ylim(0.8, 1.32)
    x10 = np.arange(10)
    marks = ['o', 's', '^', 'D', 'v']
    for k, name in enumerate(['US 2000', 'US 1940', 'WHO World', 'Segi world', 'European']):
        w = np.array(s[name])
        if len(w) == 11:
            w = np.concatenate([[w[0] + w[1]], w[2:]])
        a2.plot(x10, 100 * w, marker=marks[k], color=C.series[k], linewidth=1.4, label=name)
    a2.set_xticks(x10)
    a2.set_xticklabels(AGES10, rotation=45)
    a2.set_ylabel('weight (percent)')
    a2.set_xlabel('age group (years)')
    a2.set_title('Five standard populations', loc='left')
    a2.legend(fontsize=10, ncol=2, loc='upper right')
    fig.tight_layout()
    out(fig, 'standards.svg')


def coverage():
    sim = D['sim']
    Ns = sorted(int(k) for k in sim)
    fig, ax = new(7, 3.6)
    x = np.arange(len(Ns))
    for k, (key, lab, mk) in enumerate([('normal', 'normal interval', 'o'),
                                        ('gamma', 'gamma interval (Fay and Feuer)', 's')]):
        m = [sim[str(n)][key][0] for n in Ns]
        lo = [sim[str(n)][key][0] - sim[str(n)][key][1] for n in Ns]
        hi = [sim[str(n)][key][2] - sim[str(n)][key][0] for n in Ns]
        ax.errorbar(x + (k - 0.5) * 0.15, m, yerr=[lo, hi], marker=mk, color=C.series[k], linestyle='-',
                    linewidth=1.4, capsize=3, label=lab)
    ax.axhline(0.95, color=C.muted, linewidth=1, linestyle='--')
    ax.set_xticks(x)
    ax.set_xticklabels([f'{n:,}\n(about {e} deaths)' for n, e in zip(Ns, ['13', '32', '129'])])
    ax.set_xlim(-0.4, len(Ns) - 0.6)
    ax.set_ylim(0.91, 0.98)
    ax.set_xlabel('population size')
    ax.set_ylabel('coverage of 95% interval')
    ax.legend(loc='lower right', fontsize=11)
    out(fig, 'dsr-coverage.svg')


reversal()
standards()
coverage()
