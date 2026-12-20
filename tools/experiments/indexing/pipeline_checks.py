"""Measurements behind /library/building-an-indexing-pipeline, on Reuters-21578.

The page's counts are from CPython 3.13 with NLTK 3.9.1; NLTK 3.10 tokenizes and stems
slightly differently, and the reference assertions then fail.

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python pipeline_checks.py
(needs NLTK's punkt tokenizer models for word_tokenize)

1. Decoding with errors='ignore' versus 'replace' on Latin-1 bytes.
2. The plain indexer's token filter (nltk.word_tokenize, isalpha) applied to the collection.
3. Stemming twice with NLTK's default PorterStemmer: how many terms change.
4. Memory of the index as a dict of sets (measured as the plain indexer does, recursively with
   sys.getsizeof) against pickle, gzip, sorted arrays, and VB-encoded gaps.
"""
import gzip
import pickle
import sys
from array import array
from collections import Counter, defaultdict

import nltk
from nltk.stem import PorterStemmer

from codes import gaps, vb_encode
from reuters_data import reuters

print(sys.version.split()[0], "nltk", nltk.__version__)

# 1. decoding
raw = "résumé".encode("latin-1")
print("latin-1 bytes", raw, "-> ignore:", raw.decode("utf-8", errors="ignore"),
      "| replace:", raw.decode("utf-8", errors="replace").encode("unicode_escape"))

# 2. token filter
fids = sorted(reuters.fileids(), key=lambda f: int(f.split("/")[1]))
stemmer = PorterStemmer()
kept, dropped, punct = 0, Counter(), 0
docs = []
for f in fids:
    toks = nltk.word_tokenize(reuters.raw(f))
    terms = []
    for w in toks:
        if w.isalpha():
            kept += 1
            terms.append(w.lower())
        elif any(c.isalnum() for c in w):
            dropped[w] += 1
        else:
            punct += 1
    docs.append(terms)
tot = kept + sum(dropped.values()) + punct
print(f"word_tokenize tokens {tot}: alphabetic kept {kept} ({kept / tot:.1%}); pure punctuation {punct} "
      f"({punct / tot:.1%}); other tokens with letters or digits dropped {sum(dropped.values())} "
      f"({sum(dropped.values()) / tot:.1%}), {len(dropped)} distinct")
digits = sum(c for w, c in dropped.items() if all(ch.isdigit() or ch in ".,/-" for ch in w))
print(f"  of the dropped: purely numeric {digits} ({digits / sum(dropped.values()):.1%})")
print("  most common dropped:", dropped.most_common(15))

# 3. stemming twice
vocab = Counter(t for d in docs for t in d)
s1 = {w: stemmer.stem(w) for w in vocab}
changed = {w: (s, stemmer.stem(s)) for w, s in s1.items() if stemmer.stem(s) != s}
tok_changed = sum(vocab[w] for w in changed)
print(f"vocabulary {len(vocab)} words; second stemming changes {len(changed)} ({len(changed) / len(vocab):.1%}) "
      f"of them, covering {tok_changed / sum(vocab.values()):.1%} of tokens")
lost = [w for w, (s, s2) in changed.items() if s2 not in set(s1.values())]
print(f"  of those, {len(lost)} double stems are not an index term at all (query silently matches nothing)")
for w in ("university", "decisively", "increase", "because", "japanese", "financial", "agreed", "house"):
    print(f"  {w} -> {stemmer.stem(w)} -> {stemmer.stem(stemmer.stem(w))}")
print("  most frequent affected:", sorted(changed, key=lambda w: -vocab[w])[:12])

# 4. memory
index = defaultdict(set)
for d, terms in enumerate(docs, 1):
    for t in sorted(set(stemmer.stem(w) for w in terms)):
        index[t].add(d)
index = dict(index)


def deep(o, seen=None):
    seen = set() if seen is None else seen
    if id(o) in seen:
        return 0
    seen.add(id(o))
    size = sys.getsizeof(o)
    if isinstance(o, dict):
        size += sum(deep(k, seen) + deep(v, seen) for k, v in o.items())
    elif isinstance(o, (set, list, tuple)):
        size += sum(deep(x, seen) for x in o)
    return size


P = sum(len(v) for v in index.values())
mem = deep(index)
pk = pickle.dumps(index, protocol=pickle.HIGHEST_PROTOCOL)
gz = gzip.compress(pk, 9)
arrays = {t: array("I", sorted(v)) for t, v in index.items()}
arr_payload = sum(len(a) * a.itemsize for a in arrays.values())
vb = sum(len(vb_encode(gaps(sorted(v)))) for v in index.values())
print(f"\nindex: {len(index)} terms, {P} postings")
print(f"dict of sets, recursive getsizeof: {mem / 1e6:.2f} MB ({mem / P:.0f} bytes per posting)")
print(f"pickle: {len(pk) / 1e6:.2f} MB; gzip -9 of pickle: {len(gz) / 1e6:.2f} MB")
print(f"sorted 32-bit arrays, payload only: {arr_payload / 1e6:.2f} MB; dict of arrays deep size "
      f"{deep(arrays) / 1e6:.2f} MB (getsizeof counts array buffers)")
print(f"VB-coded gaps, postings only: {vb / 1e6:.2f} MB")
sizes = Counter(len(v) for v in index.values())
print(f"terms in one document: {sizes[1]} ({sizes[1] / len(index):.1%}); in at most two: "
      f"{(sizes[1] + sizes[2]) / len(index):.1%}")
import pickletools
print("pickle opcodes for {7: {5, 300}}:", [op.name for op, _, _ in pickletools.genops(pickle.dumps({7: {5, 300}}, protocol=pickle.HIGHEST_PROTOCOL))])
print("getsizeof examples:", sys.getsizeof(10 ** 5), sys.getsizeof({}), sys.getsizeof({1}), sys.getsizeof(set()))
stems = set(s1.values())
for w in ("increase", "because", "house", "financial", "japanese"):
    s2 = stemmer.stem(stemmer.stem(w))
    print(f"  {w}: double stem {s2} is an index term: {s2 in stems}; words with that stem: "
          f"{sorted(x for x, s in s1.items() if s == s2)[:6]}")
print(f"characters in the {len(index)} index terms: {sum(len(t) for t in index)}")

print('\n== Reference pass (Nov 2026)')
# answers stated in the labelled examples
assert raw.decode("utf-8", errors="ignore") == "rsum" and raw.decode("utf-8", errors="replace") == "r�sum�"
sent = "O'Neill's state-of-the-art C++ library wasn't released until 3/20/91 (see www.example.com)."
stoks = nltk.word_tokenize(sent)
assert len(stoks) == 15 and [w for w in stoks if w.isalpha()] == ["library", "was", "released", "until", "see"]
assert stemmer.stem("university") == "univers" and stemmer.stem("univers") == "univ"
assert stemmer.stem("decisively") == "decis" and stemmer.stem("decis") == "deci"
assert (len(vocab), len(changed), len(lost), len(changed) - len(lost)) == (27959, 1060, 792, 268)
# object sizes quoted in the article, on this interpreter
print("CPython", sys.version.split()[0], "sizes:", sys.getsizeof(10788), sys.getsizeof({}), sys.getsizeof({7}))
assert (sys.getsizeof(10788), sys.getsizeof({}), sys.getsizeof({7})) == (28, 64, 216)
assert (len(index), P) == (20540, 666541) and round(mem / 1e6, 2) == 44.50

print('\n== Worked problems')
# 1. one word, four decodings
zb = "Zürich".encode("latin-1")
assert zb.hex(" ") == "5a fc 72 69 63 68"
assert zb.decode("utf-8", errors="ignore") == "Zrich" and zb.decode("utf-8", errors="replace") == "Z�rich"
assert zb.decode("utf-8", errors="replace").count("�") == 1 and zb.decode("latin-1") == "Zürich"
zu = "Zürich".encode("utf-8")
assert zu.hex(" ") == "5a c3 bc 72 69 63 68" and zu.decode("latin-1") == "ZÃ¼rich"
assert f"{zb[1]:08b}" == "11111100"                    # the byte of the u-umlaut starts with five 1 bits
for bad in range(0xF8, 0x100):                         # no byte 11111xxx can start a UTF-8 sequence
    try:
        bytes([bad, 0x80, 0x80, 0x80, 0x80, 0x80]).decode("utf-8")
        raise AssertionError(bad)
    except UnicodeDecodeError:
        pass
# 2. the filter on a newswire sentence
s2 = "U.S. oil prices rose 3.5 pct to $18.20 a barrel on Friday, OPEC's highest since mid-1986."
t2 = nltk.word_tokenize(s2)
alpha = [w for w in t2 if w.isalpha()]
other = [w for w in t2 if not w.isalpha() and any(c.isalnum() for c in w)]
punc = [w for w in t2 if not any(c.isalnum() for c in w)]
print(len(t2), alpha, other, punc)
assert len(t2) == 20 and len(alpha) == 12 and other == ["U.S.", "3.5", "18.20", "'s", "mid-1986"] and punc == ["$", ",", "."]
assert [stemmer.stem(w.lower()) for w in alpha] == ["oil", "price", "rose", "pct", "to", "a", "barrel", "on", "friday",
                                                    "opec", "highest", "sinc"]
# 3. what the single-story terms cost
assert sizes[1] == 9401 and round(sizes[1] / len(index), 3) == 0.458
single = [next(iter(v)) for v in index.values() if len(v) == 1]
set_bytes = sum(sys.getsizeof(v) for v in index.values() if len(v) == 1)
vb_single = sum(len(vb_encode([d])) for d in single)
print(f"single-story terms: {len(single)}; their sets {set_bytes} bytes; as VB gaps {vb_single} bytes")
assert len(single) == 9401 and set_bytes == 2030616 and round(set_bytes / 1e6, 2) == 2.03
assert vb_single <= 2 * len(single) == 18802 and round(set_bytes / (2 * len(single))) == 108
assert round(mem / P, 1) == 66.8 and round(100 * set_bytes / mem, 1) == 4.6
print("reference-pass checks ok")
