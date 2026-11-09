"""Figures and worked numbers for the article binary-encoding-and-gray-codes.

1. Prints the reflect-and-prefix construction of the 1-, 2- and 3-bit reflected Gray codes
   and checks it against g = k XOR (k >> 1); prints the bit-by-bit conversion of k = 13
   (5 bits) to Gray and back.
2. adjacent-distance.svg: Hamming distance between the codes of k and k + 1, k = 0..30, for
   5-bit standard binary and reflected Gray codes.
3. one-flip-neighbors.svg: for every 5-bit string (k = 0..31), the integers reachable by
   flipping one bit, under binary (left) and Gray (right); neighbors with |k' - k| = 1 are
   marked separately.
4. A worked 1-D example on 5 bits: minimize f(k) = (k - 15)^2 over k = 0..31. Prints the
   local minima under one-bit-flip moves for each coding, and, for each of the 32 starting
   strings, where steepest descent (move to the best one-flip neighbor while it is strictly
   better) ends, with the path from k = 31 and from k = 24.

Run: python tools/figures/binary-encoding-and-gray-codes.py [png dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'binary-encoding-and-gray-codes'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
NB = 5
N = 2 ** NB


def png(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')


def gray(k):
    return k ^ (k >> 1)


def gray_inv(g):
    k = 0
    while g:
        k ^= g
        g >>= 1
    return k


def bits(v, n=NB):
    return format(v, f'0{n}b')


def ham(a, b):
    return bin(a ^ b).count('1')


# -------------------------------------------------------------- 1. construction

def construction():
    print('1. Reflect and prefix')
    codes = ['0', '1']
    print('   1 bit:', codes)
    for n in (2, 3):
        codes = ['0' + c for c in codes] + ['1' + c for c in reversed(codes)]
        assert codes == [bits(gray(k), n) for k in range(2 ** n)]
        print(f'   {n} bits:', codes)
    k = 13
    b = bits(k)
    g = bits(gray(k))
    print(f'   k = {k}: binary {b}, Gray {g}')
    for i in range(NB):
        if i == 0:
            print(f'     g1 = b1 = {b[0]}')
        else:
            print(f'     g{i + 1} = b{i} xor b{i + 1} = {b[i - 1]} xor {b[i]} = {g[i]}')
    acc = 0
    for i in range(NB):
        acc ^= int(g[i])
        print(f'     b{i + 1} = g1 xor .. xor g{i + 1} = {acc}')
    assert gray_inv(gray(k)) == k
    print(f'   k = 15, 16: binary {bits(15)} {bits(16)} (distance {ham(15, 16)}), '
          f'Gray {bits(gray(15))} {bits(gray(16))} (distance {ham(gray(15), gray(16))})')


# -------------------------------------------------------------- 2. adjacent distance

def adjacent():
    k = np.arange(N - 1)
    hb = [ham(i, i + 1) for i in k]
    hg = [ham(gray(i), gray(i + 1)) for i in k]
    print('\n2. Hamming distance of k, k+1 (5 bits), binary:', hb)
    print('   counts:', {d: hb.count(d) for d in sorted(set(hb))}, ' Gray all 1:', set(hg) == {1})
    fig, ax = new(7, 3.0)
    ax.bar(k, hb, width=0.7, color=C.series[0], label='binary')
    ax.plot(k, hg, color=C.series[1], ls='--', marker='o', markersize=4, lw=1.5)
    ax.text(30.6, 1.0, 'Gray', color=C.series[1], va='center', fontsize=11)
    ax.text(15, 5.08, '15 → 16: 01111 → 10000', color=C.text, ha='center',
            va='bottom', fontsize=11)
    ax.text(7.6, 4.0, '7 → 8', color=C.text, ha='center', va='bottom', fontsize=11)
    ax.text(23, 4.0, '23 → 24', color=C.text, ha='center', va='bottom', fontsize=11)
    ax.text(1.5, 3.3, 'binary (bars)', color=C.series[0], fontsize=11)
    ax.set_xticks(range(0, 31, 5))
    ax.set_xlim(-1, 32.5)
    ax.set_ylim(0, 5.9)
    ax.set_yticks(range(0, 6))
    ax.set_xlabel('k')
    ax.set_ylabel('bits differing, k vs k + 1')
    fig.tight_layout()
    png(fig, 'adjacent-distance.svg')
    save(fig, SLUG, 'adjacent-distance.svg')


# -------------------------------------------------------------- 3. neighbor map

def neighbors(k, coding):
    if coding == 'binary':
        return [k ^ (1 << j) for j in range(NB)]
    g = gray(k)
    return [gray_inv(g ^ (1 << j)) for j in range(NB)]


def neighbor_map():
    print('\n3. One-flip neighbors')
    for k in (15, 16):
        print(f'   k = {k}: binary {sorted(neighbors(k, "binary"))}, '
              f'Gray {sorted(neighbors(k, "gray"))}')
    fig, axes = new(7, 3.9, ncols=2, sharey=True)
    for ax, coding, title in zip(axes, ('binary', 'gray'), ('(a) standard binary', '(b) reflected Gray')):
        far_x, far_y, near_x, near_y = [], [], [], []
        for k in range(N):
            for kk in neighbors(k, coding):
                if abs(kk - k) == 1:
                    near_x.append(k)
                    near_y.append(kk)
                else:
                    far_x.append(k)
                    far_y.append(kk)
        ax.plot([0, 31], [0, 31], color=C.grid, lw=1)
        ax.plot(far_x, far_y, ls='none', marker='o', markersize=3.5, color=C.series[0])
        ax.plot(near_x, near_y, ls='none', marker='s', markersize=5, color=C.series[1],
                markerfacecolor='none', markeredgewidth=1.4)
        ax.set_title(title, loc='left')
        ax.set_xlabel('string k')
        ax.set_xticks(range(0, 32, 8))
        ax.set_yticks(range(0, 32, 8))
        ax.set_xlim(-1, 32)
        ax.set_ylim(-1, 32)
        ax.set_aspect('equal')
        print(f'   {coding}: {len(near_x)} of {N * NB} one-flip moves go to k ± 1')
    axes[0].set_ylabel("neighbor k' (one bit flipped)")
    fig.text(0.5, -0.02, 'squares: neighbors k ± 1;  dots: all other one-flip neighbors',
             ha='center', color=C.muted, fontsize=11)
    fig.tight_layout()
    png(fig, 'one-flip-neighbors.svg')
    save(fig, SLUG, 'one-flip-neighbors.svg')


# -------------------------------------------------------------- 4. 1-D example

def f(k):
    return (k - 15) ** 2


def descend(k, coding):
    path = [k]
    while True:
        nb = min(neighbors(k, coding), key=f)
        if f(nb) < f(k):
            k = nb
            path.append(k)
        else:
            return path


def one_d():
    print('\n4. f(k) = (k - 15)^2 on 5 bits')
    for coding in ('binary', 'gray'):
        minima = [k for k in range(N) if all(f(kk) > f(k) for kk in neighbors(k, coding))]
        ends = [descend(k, coding)[-1] for k in range(N)]
        counts = {e: ends.count(e) for e in sorted(set(ends))}
        print(f'   {coding}: strict local minima {minima}; steepest-descent end points '
              f'over 32 starts {counts}')
        for k in (31, 24, 20):
            p = descend(k, coding)
            code = (lambda v: bits(v)) if coding == 'binary' else (lambda v: bits(gray(v)))
            print(f'     from {k}: ' + ' -> '.join(f'{v} ({code(v)}, f={f(v)})' for v in p))
        if coding == 'binary':
            print('     neighbors of 16:', [(kk, f(kk)) for kk in neighbors(16, coding)])
            starts16 = [k for k in range(N) if descend(k, coding)[-1] == 16]
            print('     starts ending at 16:', starts16)


if __name__ == '__main__':
    construction()
    adjacent()
    neighbor_map()
    one_d()
