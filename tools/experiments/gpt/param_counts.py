"""Exact parameter counts of the models in github.com/mdb42/ml-demos gpt_text_model, by formula.

torch is not needed: every layer's size follows from its constructor.
    nn.Embedding(n, d)          n*d
    nn.Linear(a, b)             a*b + b      (bias=False: a*b)
    nn.LayerNorm(d)             2*d          (weight and bias)
The register_buffer mask is not a parameter.

    python param_counts.py [path/to/gpt_text_model]

With a path, the hyperparameters of each step file are read from the file and checked
against the values assumed here (a mismatch raises).
"""
import re
import sys
from pathlib import Path

V = 65  # characters in tiny-shakespeare (dataset_stats.py)


def emb(n, d):
    return n * d


def lin(a, b, bias=True):
    return a * b + (b if bias else 0)


def ln(d):
    return 2 * d


def head(C, hs):                  # query, key, value; no bias
    return 3 * lin(C, hs, bias=False)


def mha(C, H, hs):                # H heads plus the output projection
    return H * head(C, hs) + lin(H * hs, C)


def ffn(C):
    return lin(C, 4 * C) + lin(4 * C, C)


def model(step, V=V):
    """Parameter count and a component breakdown for the model defined in a step file."""
    if step in ('2_3', '2_4', '2_5', '2_6', '2_9', '3_1', '3_2', '3_3'):
        parts = {'token embedding (V x V)': emb(V, V)}
    elif step in ('3_6', '3_7'):
        C = 32
        parts = {'token embedding': emb(V, C), 'linear / LM head': lin(C, V)}
    elif step == '3_8':
        C, T = 32, 8
        parts = {'token embedding': emb(V, C), 'position embedding': emb(T, C), 'LM head': lin(C, V)}
    elif step in ('3_13',):     # head class defined but not used yet
        return model('3_8')
    elif step in ('3_14', '3_15', '3_16', '3_17', '3_18'):
        C, T = 32, 8
        parts = {'token embedding': emb(V, C), 'position embedding': emb(T, C),
                 'one attention head (head_size 32)': head(C, 32), 'LM head': lin(C, V)}
    elif step == '4_1':         # MultiHeadAttention defined, model still uses the single head
        return model('3_18')
    elif step in ('4_2', '4_3'):
        C, T = 32, 8
        parts = {'token embedding': emb(V, C), 'position embedding': emb(T, C),
                 'multi-head attention (4 x 8)': mha(C, 4, 8), 'LM head': lin(C, V)}
    elif step == '4_4':
        C, T = 32, 8
        parts = {'token embedding': emb(V, C), 'position embedding': emb(T, C),
                 'multi-head attention (4 x 8)': mha(C, 4, 8), 'feedforward': ffn(C), 'LM head': lin(C, V)}
    elif step == '4_5':
        return model('4_4')
    elif step in ('4_6', '4_7', '4_8', '4_9', '4_10', '5_3', '5_4', '5_5'):
        C, T, L = 32, 8, 3
        block = mha(C, 4, 8) + ffn(C)
        if step == '4_8':
            block += 2 * lin(C, C)          # the two extra C x C projections
        if step not in ('4_6', '4_7', '4_8'):
            block += 2 * ln(C)
        parts = {'token embedding': emb(V, C), 'position embedding': emb(T, C),
                 f'{L} transformer blocks': L * block, 'LM head': lin(C, V)}
        if step not in ('4_6', '4_7', '4_8', '4_9'):
            parts['final LayerNorm'] = ln(C)
    else:                       # 5_11 onward and train_gpt.py
        C, T, L, H = 384, 256, 6, 6
        block = mha(C, H, C // H) + ffn(C) + 2 * ln(C)
        parts = {'token embedding': emb(V, C), 'position embedding': emb(T, C),
                 f'{L} transformer blocks': L * block, 'final LayerNorm': ln(C), 'LM head': lin(C, V)}
    return sum(parts.values()), parts


def block_breakdown(C=384, H=6):
    hs = C // H
    return {'query, key, value (6 heads)': H * head(C, hs), 'attention output projection': lin(H * hs, C),
            'feedforward expand (C -> 4C)': lin(C, 4 * C), 'feedforward contract (4C -> C)': lin(4 * C, C),
            'two LayerNorms': 2 * ln(C)}


EXPECT = {  # hyperparameters assumed above, checked against the files when a path is given
    '3_6': {'n_embed': '32', 'block_size': '8'},
    '3_8': {'C': '32', 'block_size': '8'},
    '5_3': {'C': '32', 'block_size': '8', 'n_layer': '3', 'num_heads': '4'},
    '5_11': {'C': '384', 'block_size': '256', 'n_layer': '6', 'num_heads': '6'},
}


def check(root):
    for step, want in EXPECT.items():
        f = next(Path(root).glob(f'steps/*/train_gpt_{step}.py'))
        src = f.read_text(encoding='utf-8')
        for k, v in want.items():
            m = re.search(rf'^{k}\s*=\s*([0-9.e-]+)', src, re.M)
            assert m and m.group(1) == v, (f.name, k, m and m.group(1))
    src = (Path(root) / 'train_gpt.py').read_text(encoding='utf-8')
    for k, v in EXPECT['5_11'].items():
        assert re.search(rf'^{k}\s*=\s*{v}\b', src, re.M), ('train_gpt.py', k)
    print('hyperparameters checked against the files')


if __name__ == '__main__':
    if len(sys.argv) > 1:
        check(sys.argv[1])
    steps = ['2_3', '3_6', '3_8', '3_14', '4_2', '4_4', '4_6', '4_8', '4_9', '4_10', '5_11']
    for s in steps:
        total, parts = model(s)
        print(f'{s:5} {total:>12,}  ' + '; '.join(f'{k} {v:,}' for k, v in parts.items()))
    print('\nfinal model, one transformer block:')
    b = block_breakdown()
    for k, v in b.items():
        print(f'  {k:32} {v:>10,}')
    print(f'  {"block total":32} {sum(b.values()):>10,}')
    total, parts = model('5_11')
    print('final model total:', f'{total:,}')
    # BPE version: same architecture with vocab size Vb
    fixed = total - (emb(V, 384) + lin(384, V))
    print('\nBPE version: parameters = 769 * V_bpe +', f'{fixed:,}')
    for Vb in (65, 5000, 12715, 20000, 50257):  # 12,715: reached on tiny-shakespeare (bpe_check.py)
        print(f'  V_bpe = {Vb:>6,}: {fixed + emb(Vb, 384) + lin(384, Vb):>12,}')
