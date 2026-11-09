"""Cranfield loader shared by the vector space model experiments.

Reads the files that ir_datasets caches for "cranfield" (docs.txt, queries.txt, qrels.txt
in IR_DATASETS_HOME/cranfield, default ~/.ir_datasets/cranfield) directly, so ir_datasets
itself is not needed. Queries are numbered 1..225 in file order, which is the numbering
the qrels use. Text analysis matches tools/experiments/cranfield/cranexp.py: lowercase,
alphanumeric tokens, a 33-word stop list, original Porter stemmer.
"""
import collections
import os
import re
from pathlib import Path

from nltk.stem import PorterStemmer

HOME = Path(os.environ.get('IR_DATASETS_HOME', Path.home() / '.ir_datasets')) / 'cranfield'
STOP = set('a an and are as at be but by for if in into is it no not of on or such that the their '
           'then there these they this to was will with'.split())
_stem = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem


def analyze(text):
    return [_stem(w) for w in re.findall(r'[a-z0-9]+', text.lower()) if w not in STOP]


def _records(path):
    """Split a SMART-format file into {id: {field: text}} keyed by the .I value, in order."""
    out, cur, field = [], None, None
    for line in Path(path).read_text(encoding='utf-8', errors='replace').splitlines():
        if line.startswith('.I'):
            cur = {'_id': line[2:].strip()}
            out.append(cur)
            field = None
        elif re.match(r'^\.[TAWB]$', line.strip()):
            field = line.strip()[1]
            cur[field] = ''
        elif cur is not None and field:
            cur[field] += line + '\n'
    return out


def load():
    docs = {}
    for r in _records(HOME / 'docs.txt'):
        docs[str(int(r['_id']))] = analyze(r.get('T', '') + ' ' + r.get('W', ''))
    queries = {}
    for i, r in enumerate(_records(HOME / 'queries.txt'), 1):
        queries[str(i)] = analyze(r.get('W', ''))
    qrels = collections.defaultdict(dict)
    for line in (HOME / 'qrels.txt').read_text().split('\n'):
        p = line.split()
        if len(p) >= 3:
            qrels[p[0]][str(int(p[1]))] = max(int(p[2]), 0)
    return docs, queries, qrels


def average_precision(rank, judged):
    R = sum(1 for g in judged.values() if g > 0)
    h = s = 0
    for k, d in enumerate(rank, 1):
        if judged.get(d, 0) > 0:
            h += 1
            s += h / k
    return s / R if R else 0.0
