"""Numbers behind the worked examples in the wiki article "From Bytes to Documents"
(/wiki/document-delineation).

1. How UTF-8 packs a code point into bytes (the bit layout for é, €, 中, 😀).
2. The three decoding failures, computed by actually decoding the bytes.
3. Cavnar-Trenkle language identification on the Universal Declaration of Human
   Rights (NLTK's udhr corpus), with accuracy as a function of text length.

Run:  NLTK_DATA_DIR=<dir with udhr> python delineation.py
(once: python -c "import nltk; nltk.download('udhr', download_dir='<dir>')")
"""
import collections
import os
import random
import statistics
import sys

import nltk

nltk.data.path.insert(0, os.environ.get('NLTK_DATA_DIR', 'nltk_data'))


def utf8_layout():
    print('== UTF-8 bit layout ==')
    for ch in ['A', 'é', '€', '中', '😀']:
        cp = ord(ch)
        b = ch.encode('utf-8')
        print(f'{ch} U+{cp:04X} = {cp:b} ({cp.bit_length()} bits) ->',
              ' '.join(f'{x:08b}' for x in b), '=', b.hex(' ').upper())


def failures():
    print('\n== decoding failures ==')
    word = 'résumé'
    utf8 = word.encode('utf-8')
    latin1 = word.encode('latin-1')
    print('utf-8 bytes', list(utf8))
    print('latin-1 bytes', list(latin1))
    print('mojibake (utf-8 bytes read as cp1252):', utf8.decode('cp1252'))
    for b in (0xC3, 0xA9):
        print(f'  byte {b:02X} in cp1252 =', bytes([b]).decode('cp1252'), f'U+{ord(bytes([b]).decode("cp1252")):04X}')
    print('replacement (latin-1 bytes read as utf-8, errors=replace):', latin1.decode('utf-8', 'replace'))
    print('deletion   (latin-1 bytes read as utf-8, errors=ignore):', latin1.decode('utf-8', 'ignore'))
    # Why the latin-1 bytes are invalid UTF-8
    print('  0xE9 =', f'{0xE9:08b}', 'starts a 3-byte sequence; next byte 0x73 =', f'{0x73:08b}', 'is not 10xxxxxx')
    # Mojibake compounds: decoding twice
    twice = utf8.decode('cp1252').encode('utf-8').decode('cp1252')
    print('double mojibake:', twice)
    # Tokens an indexer would see, with the site's own tokenizer rule [a-z0-9]+ after lowercasing
    import re
    for label, s in [('correct', word), ('mojibake', utf8.decode('cp1252')),
                     ('replacement', latin1.decode('utf-8', 'replace')),
                     ('deletion', latin1.decode('utf-8', 'ignore'))]:
        print(f'  {label:12s} {s!r:14s} lower+\\w+ tokens:', re.findall(r'\w+', s.lower()))


# ---------------------------------------------------------------- language ID

LANGS = {
    'English': 'English-Latin1', 'German': 'German_Deutsch-Latin1', 'Dutch': 'Dutch_Nederlands-Latin1',
    'French': 'French_Francais-Latin1', 'Spanish': 'Spanish-Latin1', 'Portuguese': 'Portuguese_Portugues-Latin1',
    'Italian': 'Italian-Latin1', 'Indonesian': 'Indonesian-Latin1', 'Malay': 'Malay_BahasaMelayu-Latin1',
}
PROFILE = 300   # Cavnar and Trenkle kept the 300 most frequent n-grams per language


def ngrams(text, nmax=5):
    """Character n-grams, n = 1..5, as in Cavnar and Trenkle (1994, section 3.1):
    tokens are runs of letters and apostrophes, padded with one blank in front and
    enough blanks behind, so that a k-letter token has k+1 n-grams of each length
    n >= 2 (for TEXT: _T TE EX XT T_, then _TE TEX EXT XT_ T__, ...). Unigrams are
    the letters themselves."""
    c = collections.Counter()
    cleaned = ''.join(ch.lower() if (ch.isalpha() or ch == "'") else ' ' for ch in text)
    for w in cleaned.split():
        k = len(w)
        for ch in w:
            c[ch] += 1
        p = '_' + w + '_' * nmax
        for n in range(2, nmax + 1):
            for i in range(k + 1):
                c[p[i:i + n]] += 1
    return c


def profile(text, size=PROFILE):
    """n-grams ranked by frequency (ties broken alphabetically, for determinism)."""
    ranked = sorted(ngrams(text).items(), key=lambda kv: (-kv[1], kv[0]))[:size]
    return {g: r for r, (g, _) in enumerate(ranked)}


def out_of_place(doc_prof, lang_prof):
    """Sum over the document's n-grams of |rank in doc - rank in language|;
    an n-gram missing from the language profile costs the maximum, len(lang_prof)."""
    maxd = len(lang_prof)
    return sum(abs(r - lang_prof[g]) if g in lang_prof else maxd for g, r in doc_prof.items())


def classify(text, profiles):
    d = profile(text)
    scores = {lang: out_of_place(d, p) for lang, p in profiles.items()}
    return min(scores, key=lambda k: (scores[k], k)), scores


def langid():
    from nltk.corpus import udhr
    texts = {lang: udhr.raw(fid) for lang, fid in LANGS.items()}
    # Train on the first half of each translation, test on the second.
    train = {lang: t[:len(t) // 2] for lang, t in texts.items()}
    test = {lang: t[len(t) // 2:] for lang, t in texts.items()}
    profiles = {lang: profile(t) for lang, t in train.items()}
    print('\n== language ID (Cavnar-Trenkle, profiles of', PROFILE, 'n-grams, 1-5 chars) ==')
    print('training characters per language:', {k: len(v) for k, v in train.items()})
    print('English profile, top 25:', list(profiles['English'])[:25])

    # Worked example: one short English sentence against all profiles.
    s = 'Everyone has the right to education.'
    lang, scores = classify(s, profiles)
    print('\nexample:', repr(s), '->', lang)
    for k, v in sorted(scores.items(), key=lambda kv: kv[1]):
        print(f'  {k:11s} {v}')
    dp = profile(s)
    print('  document profile size', len(dp), 'top 12', list(dp)[:12])
    # contribution detail for the first 8 n-grams of the document against English and German
    for L in ('English', 'German'):
        rows = []
        for g, r in list(dp.items())[:8]:
            lr = profiles[L].get(g)
            rows.append((g, r, lr, abs(r - lr) if lr is not None else PROFILE))
        print(' ', L, rows)
    for s in ['Todos têm direito à educação.', 'Setiap orang berhak mendapat pendidikan.',
              'Jeder hat das Recht auf Bildung.', 'education']:
        lang, scores = classify(s, profiles)
        best = sorted(scores.items(), key=lambda kv: kv[1])[:3]
        print('example:', repr(s), '->', lang, best)

    # Accuracy against length: 30 seeded runs, each with 50 random word-aligned
    # snippets per language and length; report median and IQR over the runs.
    lengths = [5, 10, 15, 20, 30, 50, 100, 200, 400]
    print('\naccuracy by snippet length (characters): median [IQR] over 30 runs')
    words = {lang: t.split() for lang, t in test.items()}
    results = {}
    confusion = collections.Counter()
    for L in lengths:
        accs = []
        for seed in range(30):
            rng = random.Random(1000 * L + seed)
            ok = n = 0
            for lang, ws in words.items():
                for _ in range(50):
                    i = rng.randrange(len(ws))
                    snip = ws[i]
                    j = i + 1
                    while len(snip) < L and j < len(ws):
                        snip += ' ' + ws[j]
                        j += 1
                    guess, _ = classify(snip, profiles)
                    ok += guess == lang
                    n += 1
                    if L == 20 and guess != lang:
                        confusion[(lang, guess)] += 1
            accs.append(ok / n)
        q = statistics.quantiles(accs, n=4)
        results[L] = (statistics.median(accs), q[0], q[2])
        print(f'  {L:4d}  {statistics.median(accs):.3f}  [{q[0]:.3f}, {q[2]:.3f}]')
    print('most common confusions at 20 characters (true -> guess):', confusion.most_common(8))
    return results


def reuters_entities():
    """Reuters-21578 as distributed by NLTK still contains the SGML entity &lt; for '<'.
    A tokenizer that keeps runs of letters turns every one into the term 'lt'."""
    import re
    from nltk.corpus import reuters
    ids = reuters.fileids()
    raws = [reuters.raw(f) for f in ids]
    ent = sum(r.count('&lt;') for r in raws)
    docs = sum(1 for r in raws if '&lt;' in r)
    lt = sum(re.findall(r'[a-z]+', r.lower()).count('lt') for r in raws)
    lt_docs = sum(1 for r in raws if 'lt' in re.findall(r'[a-z]+', r.lower()))
    print('\n== Reuters entities ==')
    print(f'&lt; occurrences {ent:,} in {docs:,} of {len(ids):,} documents; other entities: '
          f'&amp; {sum(r.count("&amp;") for r in raws)}, &gt; {sum(r.count("&gt;") for r in raws)}')
    print(f'term "lt" under [a-z]+ tokenization: {lt:,} occurrences in {lt_docs:,} documents')
    print('example:', raws[ids.index('training/1000')][:160].replace('\n', ' / '))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    utf8_layout()
    failures()
    reuters_entities()
    langid()
