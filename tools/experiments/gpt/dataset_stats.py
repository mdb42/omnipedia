"""Facts about the tiny-shakespeare text that the language-models-from-scratch articles state.

Reproduces, without torch, what the early step files of github.com/mdb42/ml-demos
(gpt_text_model/steps/1_getting_started, 2_the_bigram_model) print, and adds count-based
reference losses. No neural model is trained.

    python dataset_stats.py [path/to/input.txt]

Without a path, the text is downloaded from Karpathy's char-rnn repository (the URL the
step files use) into a temporary directory.
"""
import math
import random
import sys
import tempfile
import urllib.request
from collections import Counter
from pathlib import Path

URL = 'https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt'


def load(path=None):
    if path is None:
        path = Path(tempfile.gettempdir()) / 'tinyshakespeare-input.txt'
        if not path.exists():
            urllib.request.urlretrieve(URL, path)
    # newline='' keeps the file's own line endings (it uses \n only)
    return Path(path).read_text(encoding='utf-8')


def main():
    text = load(sys.argv[1] if len(sys.argv) > 1 else None)
    chars = sorted(set(text))
    V = len(chars)
    stoi = {c: i for i, c in enumerate(chars)}
    data = [stoi[c] for c in text]
    n = int(0.9 * len(data))
    train, val = data[:n], data[n:]
    print('characters in file:', len(text))
    print('vocab size:', V)
    print('vocabulary:', repr(''.join(chars)))
    print('index 0 is', repr(chars[0]), '; index 1 is', repr(chars[1]))
    print('ASCII only:', all(ord(c) < 128 for c in text))
    print('train / val sizes:', len(train), len(val))
    print('encode("hi there") =', [stoi[c] for c in 'hi there'])

    # Step 1_9 / 1_10: the first chunk and the eight examples in it
    block = 8
    x, y = train[:block], train[1:block + 1]
    print('\nx =', x, repr(text[:block]))
    print('y =', y, repr(text[1:block + 1]))
    for t in range(block):
        print(f'  context {repr(text[:t + 1]):14} -> target {repr(text[t + 1])}')

    # Step 1_11: four consecutive chunks
    print('\nconsecutive chunks (1_11):', [text[i:i + block] for i in range(0, 4 * block, block)])

    # Step 1_12: random.seed(42) then get_batch('train') with block 8, batch 4
    random.seed(42)
    ix = [random.randint(0, len(train) - block - 1) for _ in range(4)]
    print('get_batch ix (1_12):', ix)
    for i in ix:
        print('  ', i, repr(text[i:i + block]), '->', repr(text[i + 1:i + block + 1]))

    # Reference losses, in nats (natural log, as F.cross_entropy uses)
    print('\nuniform over V: ln V =', round(math.log(V), 4))
    uni = Counter(train)
    def unigram_loss(seq):
        return -sum(math.log(uni[c] / len(train)) for c in seq) / len(seq)
    print('unigram (train frequencies) on train:', round(unigram_loss(train), 4),
          'on val:', round(-sum(math.log((uni[c] + 1) / (len(train) + V)) for c in val) / len(val), 4), '(val add-one)')

    big = Counter(zip(train[:-1], train[1:]))
    prev = Counter(train[:-1])
    h_train = -sum(cnt * math.log(cnt / prev[a]) for (a, b), cnt in big.items()) / (len(train) - 1)
    print('bigram, train-count estimate, on train (lowest loss any bigram table reaches on train):', round(h_train, 4))
    for alpha in (1.0, 0.1, 0.01):
        val_pairs = list(zip(val[:-1], val[1:]))
        loss = -sum(math.log((big[(a, b)] + alpha) / (prev[a] + alpha * V)) for a, b in val_pairs) / len(val_pairs)
        print(f'bigram, train counts with add-{alpha} smoothing, on val:', round(loss, 4))
    unseen = sum(1 for p in zip(val[:-1], val[1:]) if big[p] == 0)
    print('val bigrams never seen in train:', unseen, 'of', len(val) - 1)
    print('distinct bigrams in train:', len(big), 'of', V * V, 'possible')

    # Most likely successors of a few characters, to show what a bigram table holds
    for a in ['q', 'T', ' ', '\n']:
        succ = Counter({b: c for (p, b), c in big.items() if p == stoi[a]})
        tot = sum(succ.values())
        top = ', '.join(f'{chars[b]!r} {c / tot:.3f}' for b, c in succ.most_common(4))
        print(f'after {a!r} ({tot} times): {top}')


if __name__ == '__main__':
    main()
