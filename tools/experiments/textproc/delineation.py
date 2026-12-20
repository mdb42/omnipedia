"""Numbers behind the worked examples in the wiki article "From Bytes to Documents"
(/library/document-delineation).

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


def utf8_by_hand(cp):
    """Encode one code point with the bit layout of RFC 3629, section 3 (no library call)."""
    if cp < 0x80:
        return bytes([cp])
    if cp < 0x800:
        return bytes([0b11000000 | cp >> 6, 0b10000000 | cp & 0x3F])
    if cp < 0x10000:
        return bytes([0b11100000 | cp >> 12, 0b10000000 | cp >> 6 & 0x3F, 0b10000000 | cp & 0x3F])
    return bytes([0b11110000 | cp >> 18, 0b10000000 | cp >> 12 & 0x3F, 0b10000000 | cp >> 6 & 0x3F,
                  0b10000000 | cp & 0x3F])


def utf16_by_hand(cp):
    """UTF-16 code units of one code point (The Unicode Standard, section 3.9, definition D91)."""
    if cp < 0x10000:
        return [cp]
    v = cp - 0x10000
    return [0xD800 + (v >> 10), 0xDC00 + (v & 0x3FF)]


def reference_pass():
    import re
    print('\n== Reference pass (Nov 2026)')
    # -- examples on the page, pinned
    assert '中'.encode('utf-8').hex(' ').upper() == 'E4 B8 AD' and ord('中').bit_length() == 15
    assert 'résumé'.encode('utf-8').decode('cp1252') == 'rÃ©sumÃ©'
    assert re.findall(r'[^\W_]+', 'rÃ©sumÃ©'.lower()) == ['rã', 'sumã']
    for cp in list(range(0, 0xD800)) + list(range(0xE000, 0x110000)):
        ch = chr(cp)
        assert utf8_by_hand(cp) == ch.encode('utf-8')
        units = utf16_by_hand(cp)
        assert b''.join(u.to_bytes(2, 'big') for u in units) == ch.encode('utf-16-be')
    print('bit layouts of UTF-8 and UTF-16 agree with the library for every code point')

    # -- UTF-16 surrogate pair for U+1F600 (new example in the body)
    cp = 0x1F600
    v = cp - 0x10000
    print(f'U+1F600 - 0x10000 = {v:05X} = {v:020b}; high ten bits {v >> 10:010b} = {v >> 10:03X}, low ten bits '
          f'{v & 0x3FF:010b} = {v & 0x3FF:03X}; units {[f"{u:04X}" for u in utf16_by_hand(cp)]}')
    assert (f'{v:05X}', f'{v >> 10:010b}', f'{v & 0x3FF:010b}') == ('0F600', '0000111101', '1000000000')
    assert [f'{u:04X}' for u in utf16_by_hand(cp)] == ['D83D', 'DE00'] and len('😀'.encode('utf-16-be')) == 4

    print('\n-- Worked problems')
    # 1. two code points packed by hand
    for ch in 'ñ😀':
        c = ord(ch)
        print(f'  {ch} U+{c:04X} = {c:b} ({c.bit_length()} bits) ->', ' '.join(f'{x:08b}' for x in utf8_by_hand(c)),
              '=', utf8_by_hand(c).hex(' ').upper())
    assert (ord('ñ'), f'{ord("ñ"):011b}', utf8_by_hand(ord('ñ')).hex(' ').upper()) == (0xF1, '00011110001', 'C3 B1')
    assert f'{0x1F600:021b}' == '000011111011000000000' and utf8_by_hand(0x1F600).hex(' ').upper() == 'F0 9F 98 80'
    assert [f'{x:08b}' for x in utf8_by_hand(0x1F600)] == ['11110000', '10011111', '10011000', '10000000']

    # 2. decoding café three ways
    u8, l1 = 'café'.encode('utf-8'), 'café'.encode('latin-1')
    tok = lambda s: re.findall(r'[^\W_]+', s.lower())  # noqa: E731
    rows = [('UTF-8 as UTF-8', u8.decode('utf-8')), ('UTF-8 as Windows-1252', u8.decode('cp1252')),
            ('Latin-1 as UTF-8, replace', l1.decode('utf-8', 'replace')),
            ('Latin-1 as UTF-8, ignore', l1.decode('utf-8', 'ignore'))]
    print('  café: UTF-8', u8.hex(' ').upper(), '| Latin-1', l1.hex(' ').upper())
    for label, s in rows:
        print(f'    {label:28s} {s!r:10s} tokens {tok(s)}')
    assert u8.hex(' ').upper() == '63 61 66 C3 A9' and l1.hex(' ').upper() == '63 61 66 E9'
    assert [(s, tok(s)) for _, s in rows] == [('café', ['café']), ('cafÃ©', ['cafã']), ('caf�', ['caf']),
                                              ('caf', ['caf'])]

    # 3. mojibake twice: byte counts
    s0 = 'résumé'
    s1 = s0.encode('utf-8').decode('cp1252')
    s2 = s1.encode('utf-8').decode('cp1252')
    sizes = [len(x.encode('utf-8')) for x in (s0, s1, s2)]
    e_sizes = [len(x.encode('utf-8')) for x in ('é', 'Ã©', 'ÃƒÂ©')]
    print(f'  résumé in UTF-8 after 0, 1, 2 wrong round trips: {sizes} bytes; one é: {e_sizes} bytes; '
          f'characters {[len(x) for x in (s0, s1, s2)]}; {s2}')
    assert s2 == 'rÃƒÂ©sumÃƒÂ©' and sizes == [8, 12, 20] and e_sizes == [2, 4, 8]
    assert [len(x) for x in (s0, s1, s2)] == [6, 8, 12]
    assert [f'{b:02X}' for b in 'Ã©'.encode('utf-8')] == ['C3', '83', 'C2', 'A9']
    assert bytes([0x83]).decode('cp1252') == 'ƒ' and bytes([0xC2]).decode('cp1252') == 'Â'

    # 4. n-grams of one word, and an out-of-place distance small enough to add by hand
    g = ngrams('sea')
    print(f'  n-grams of "sea": {sum(g.values())} ({len(g)} distinct); of "text": {sum(ngrams("text").values())} '
          f'({len(ngrams("text"))} distinct)')
    assert (sum(g.values()), len(g)) == (19, 19) and (sum(ngrams('text').values()), len(ngrams('text'))) == (24, 23)
    for k in range(1, 12):
        assert sum(ngrams('a' * k).values()) == 5 * k + 4
    doc = {'e': 0, 't': 1, 'a': 2}
    lang_a = {'e': 0, 'a': 1, 't': 2, 'o': 3}
    lang_b = {'a': 0, 'n': 1, 'e': 2}
    print('  out-of-place: to A', out_of_place(doc, lang_a), ' to B', out_of_place(doc, lang_b))
    assert out_of_place(doc, lang_a) == 0 + 1 + 1 == 2 and out_of_place(doc, lang_b) == 2 + 3 + 2 == 7


if __name__ == '__main__':
    reference_pass()
