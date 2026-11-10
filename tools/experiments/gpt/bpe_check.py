"""Facts about the BPE tokenizer of train_gpt_tokenized.py, for bpe-tokenized-shakespeare-gpt.

Trains the tokenizer exactly as the program does (ByteLevelBPETokenizer, vocab_size=50257,
min_frequency=2, the four special tokens), saves it with save_model, and reloads it the way
later runs of the program do, with and without the add_special_tokens fix.

    python bpe_check.py [input.txt] [OUT_DIR]

Needs the `tokenizers` package (not in requirements-dev.txt; the numbers in the article were computed with 0.23.3).
Without input.txt the script downloads tiny-shakespeare. OUT_DIR (default: a temporary
directory) receives vocab.json, merges.txt and tokenizer.json.
"""
import os
import sys
import tempfile
import urllib.request

from tokenizers import ByteLevelBPETokenizer, Tokenizer, __version__

URL = 'https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt'
SPECIAL = ["<|pad|>", "<|unk|>", "<|bos|>", "<|eos|>"]


def main():
    sys.stdout.reconfigure(encoding='utf-8')  # token pieces such as 'Ġ' are not in cp1252
    out = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp()
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = os.path.join(out, 'input.txt')
        urllib.request.urlretrieve(URL, path)
    with open(path, encoding='utf-8') as f:
        text = f.read()
    print('tokenizers', __version__)

    fresh = ByteLevelBPETokenizer()
    fresh.train(files=[path], vocab_size=50257, min_frequency=2, special_tokens=SPECIAL)
    fresh.save_model(out)
    fresh.save(os.path.join(out, 'tokenizer.json'))
    V = fresh.get_vocab_size()
    print('vocabulary size reached:', V, f'({V / 50257:.3f} of the 50,257 requested)')

    vocab, merges = os.path.join(out, 'vocab.json'), os.path.join(out, 'merges.txt')
    reloaded = ByteLevelBPETokenizer(vocab, merges)            # first version of the program
    fixed = ByteLevelBPETokenizer(vocab, merges)
    fixed.add_special_tokens(SPECIAL)                          # the fix
    from_json = Tokenizer.from_file(os.path.join(out, 'tokenizer.json'))
    for name, tok in [('fresh', fresh), ('reloaded', reloaded), ('reloaded + add_special_tokens', fixed),
                      ('tokenizer.json', from_json)]:
        ids = tok.encode('<|bos|>').ids
        print(f'  {name:30} vocab {tok.get_vocab_size():6}  "<|bos|>" -> {ids} {[tok.id_to_token(i) for i in ids]}')
    print('  special token IDs kept:', [fixed.token_to_id(s) for s in SPECIAL])

    ids = fixed.encode(text).ids
    print('tokens in the text:', f'{len(ids):,}', 'characters:', f'{len(text):,}',
          f'tokens per character: {len(ids) / len(text):.4f}')
    print('decode(encode(text)) == text:', fixed.decode(ids) == text)
    print('parameters of the model with this vocabulary:', f'{769 * V + 10_738_944:,}',
          f'(share in embedding and LM head {769 * V / (769 * V + 10_738_944):.1%})')
    print('decoding a lone UTF-8 lead byte gives U+FFFD:', fixed.decode([fixed.token_to_id('Ã')]) == '�')


if __name__ == '__main__':
    main()
