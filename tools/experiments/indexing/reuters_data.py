"""Shared loader for the indexing experiments: Reuters-21578 (NLTK's ApteMod copy).

Documents are ordered by their numeric Reuters ID (roughly chronological) and given
docIDs 1..N in that order. Tokens are maximal runs of letters a-z after lowercasing,
the same tokenizer as the code block in /library/term-statistics.

Set NLTK_DATA_DIR to the directory that holds corpora/reuters (see README.md).
"""
import os
import re

import nltk

nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters  # noqa: E402

TOKEN = re.compile(r"[a-z]+")


def tokens(text):
    return TOKEN.findall(text.lower())


def documents():
    """List of (docID, token list) in docID order."""
    fids = sorted(reuters.fileids(), key=lambda f: int(f.split("/")[1]))
    return [(i, tokens(reuters.raw(f))) for i, f in enumerate(fids, 1)]


def build_index(docs):
    """term -> sorted list of docIDs (no duplicates)."""
    index = {}
    for d, toks in docs:
        for t in set(toks):
            index.setdefault(t, []).append(d)
    return index
