"""Measurements behind /wiki/building-an-indexing-pipeline, on Reuters-21578.

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python pipeline_checks.py
(needs NLTK's punkt tokenizer models for word_tokenize)

1. Decoding with errors='ignore' versus 'replace' on Latin-1 bytes.
2. HW01's token filter (nltk.word_tokenize, isalpha) applied to the collection.
3. Stemming twice with NLTK's default PorterStemmer: how many terms change.
4. Memory of the index as a dict of sets (measured as HW01 does, recursively with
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
