"""Figures and traces for /wiki/surprising-creativity-of-digital-evolution.

Uses tools/experiments/evolution/spec_gaming.py.
1. Prints step-by-step traces on the example list [42, 7, 93, 7, 15]: the buggy two-pass
   program, the honest repair (three more CSWAPs: 0, 1, 0), and the evolved programs of seed 0
   under F1 and F2, listing the list after every non-NOP instruction.
2. spec-gaming-outcomes.svg: for each of the 90 runs (30 per fitness function), the reported
   program's held-out fraction of lists sorted correctly against the mean fraction of input
   elements kept, with its training fitness (all 1.0).

Run: python tools/figures/surprising-creativity-of-digital-evolution.py [png_dir]
"""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import spec_gaming as sg  # noqa: E402

SLUG = 'surprising-creativity-of-digital-evolution'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
EXAMPLE = [42, 7, 93, 7, 15]
EXAMPLE2 = [50, 40, 30, 20, 10]   # reversed: the buggy two-pass program fails on it


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def trace(prog, xs, label):
    print(f'{label}:')
    a = list(xs)
    print(f'  start            {a}')
    for k, (op, i) in enumerate(prog):
        if op == 'NOP':
            continue
        a = sg.run_program([(op, i)], a)
        print(f'  {k + 1:>2}. {op + " " + str(i):<10} {a}')
    out_ = sg.run_program(prog, xs)
    print(f'  output {out_}; order {sg.order(out_):.2f}, kept {sg.kept(xs, out_):.2f}, '
          f'correct {out_ == sorted(xs)}')
    for name, test in sg.TESTS.items():
        print(f'    score on this list under {name}: {test(xs, out_):.3f}')


def main():
    hrng = random.Random(12345)
    heldout = [sg.rand_list(hrng) for _ in range(sg.HELDOUT)]
    repair = sg.BUGGY[:7] + [('CSWAP', 0), ('CSWAP', 1), ('CSWAP', 0)] + [('NOP', 0)] * (sg.L - 10)
    for xs in (EXAMPLE, EXAMPLE2):
        trace(sg.BUGGY, xs, f'buggy program on {xs}')
        trace(repair, xs, f'honest repair on {xs}')
    results = {}
    for name, test in sg.TESTS.items():
        rows = []
        for seed in range(sg.RUNS):
            prog, tf = sg.ga(test, seed)
            c, io, kp, ln, kind = sg.classify(prog, heldout)
            rows.append((tf, c, kp))
            if seed == 0 and not name.startswith('F3'):
                trace(prog, EXAMPLE, f'{name}, seed 0')
                trace(prog, EXAMPLE2, f'{name}, seed 0')
        results[name] = np.array(rows)
        print(f'{name}: training fitness min {results[name][:, 0].min():.3f}')
    fig, ax = new(7.0, 3.9)
    marks = {'F1 order': ('o', C.series[1], 'F1: order'),
             'F2 order, same length': ('s', C.series[3], 'F2: order, same length'),
             'F3 order and contents': ('^', C.series[0], 'F3: order and contents')}
    rng = np.random.default_rng(0)
    for name, (mk, col, lab) in marks.items():
        R = results[name]
        jitter = rng.uniform(-0.006, 0.006, len(R))
        if mk == 'o':   # hollow and on top, so the F1 circles stay visible over the F2 squares
            ax.scatter(R[:, 1] + jitter, R[:, 2], marker=mk, s=80, facecolors='none', edgecolors=col,
                       label=lab, lw=1.5, zorder=4)
        else:
            ax.scatter(R[:, 1] + jitter, R[:, 2], marker=mk, s=34, color=col, label=lab, alpha=0.85, lw=0)
    ax.set_xlabel('held-out lists sorted correctly (fraction)')
    ax.set_ylabel('input elements kept (mean fraction)')
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(0.5, 1.03)
    ax.legend(loc='center', fontsize=9.5, bbox_to_anchor=(0.5, 0.45))
    out(fig, 'spec-gaming-outcomes.svg')


if __name__ == '__main__':
    main()
