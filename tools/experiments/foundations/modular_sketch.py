"""The Python sketch of /wiki/designing-a-modular-search-engine, run and checked.

Part 1 is the article's sketch as printed there (Analyzer, Index, InMemoryIndex, Ranker, BooleanAnd,
TfIdf, SearchEngine) on the four documents of /wiki/search-engine-architecture, with the two outputs
the article quotes and the two examples it states (a query path that forgets to stem; idf with the
natural logarithm).

Part 2 is the article's "Worked problems" section: the unit project (a layout, a command-line shell,
base classes, a test scaffold), solved with the sketch. It adds avg_doc_length to the index
interface, a BM25 ranker, an index that counts every token as this site's engine does, a second
index implementation, saving and loading, a command-line shell, and the five property tests the
article lists. Every number the section prints is asserted here.

Needs nltk (PorterStemmer only; no corpus). No randomness. Run with the system python:
    python tools/experiments/foundations/modular_sketch.py
"""
import argparse
import io
import json
import math
import re
import tempfile
from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path

from nltk.stem import PorterStemmer


# ------------------------------------------------------------------ the article's sketch
class Analyzer:
    """Turns raw text into index terms. Used for documents and queries alike."""

    def __init__(self, stop_words):
        self.stop_words = set(stop_words)
        self.stemmer = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM)

    def analyze(self, text):
        tokens = re.findall(r"[a-z]+", text.lower())
        return [self.stemmer.stem(t) for t in tokens if t not in self.stop_words]


class Index(ABC):
    """What a ranking model may ask of an index, and nothing more."""

    @abstractmethod
    def postings(self, term):
        """Return a list of (doc_id, term_frequency) pairs."""

    @abstractmethod
    def doc_freq(self, term): ...

    @abstractmethod
    def doc_length(self, doc_id): ...

    @property
    @abstractmethod
    def num_docs(self): ...

    # added in the worked problems: the statistic BM25 needs
    @property
    @abstractmethod
    def avg_doc_length(self): ...


class InMemoryIndex(Index):
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self._postings = defaultdict(dict)
        self._lengths = {}

    def add(self, doc_id, text):
        if doc_id in self._lengths:
            raise ValueError(f"document already indexed: {doc_id}")
        terms = self.analyzer.analyze(text)
        self._lengths[doc_id] = len(terms)
        for term, tf in Counter(terms).items():
            self._postings[term][doc_id] = tf

    def postings(self, term):
        return sorted(self._postings.get(term, {}).items())

    def doc_freq(self, term):
        return len(self._postings.get(term, {}))

    def doc_length(self, doc_id):
        return self._lengths[doc_id]

    @property
    def num_docs(self):
        return len(self._lengths)

    @property
    def avg_doc_length(self):
        return sum(self._lengths.values()) / len(self._lengths)

    # added in the worked problems: persistence
    def save(self, path):
        data = {"postings": self._postings, "lengths": self._lengths}
        Path(path).write_text(json.dumps(data, sort_keys=True), encoding="utf-8")

    @classmethod
    def load(cls, path, analyzer):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        index = cls(analyzer)
        index._lengths = dict(data["lengths"])
        for term, docs in data["postings"].items():
            index._postings[term] = dict(docs)
        return index


class Ranker(ABC):
    @abstractmethod
    def score(self, query_terms, index):
        """Return {doc_id: score} for documents matching the query."""


class BooleanAnd(Ranker):
    def score(self, query_terms, index):
        sets = [{d for d, _ in index.postings(t)} for t in query_terms]
        return {d: 1.0 for d in set.intersection(*sets)} if sets else {}


class TfIdf(Ranker):
    def score(self, query_terms, index):
        scores = defaultdict(float)
        for t in query_terms:
            df = index.doc_freq(t)
            if df == 0:
                continue
            idf = math.log10(index.num_docs / df)
            for doc_id, tf in index.postings(t):
                scores[doc_id] += tf * idf
        return dict(scores)


class SearchEngine:
    def __init__(self, analyzer, index, ranker):
        self.analyzer, self.index, self.ranker = analyzer, index, ranker

    def search(self, query, k=10):
        terms = self.analyzer.analyze(query)
        scores = self.ranker.score(terms, self.index)
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:k]


# ------------------------------------------------------------------ worked problems: additions
class BM25(Ranker):
    """BM25 with the idf of this site's engine: ln(1 + (N - df + 0.5) / (df + 0.5))."""

    def __init__(self, k1=1.2, b=0.5):
        self.k1, self.b = k1, b

    def score(self, query_terms, index):
        scores = defaultdict(float)
        n, avg = index.num_docs, index.avg_doc_length
        for t in query_terms:
            df = index.doc_freq(t)
            if df == 0:
                continue
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            for doc_id, tf in index.postings(t):
                norm = 1 - self.b + self.b * index.doc_length(doc_id) / avg
                pseudo = tf / norm
                scores[doc_id] += idf * pseudo / (self.k1 + pseudo)
        return dict(scores)


class TokenLengthIndex(InMemoryIndex):
    """Counts every token, stop words included, as this site's engine does."""

    def add(self, doc_id, text):
        super().add(doc_id, text)
        self._lengths[doc_id] = len(re.findall(r"[a-z]+", text.lower()))


class SortedListIndex(Index):
    """A second implementation: each postings list is kept as a sorted list of pairs."""

    def __init__(self, analyzer):
        self.analyzer = analyzer
        self._lists = {}
        self._lengths = {}

    def add(self, doc_id, text):
        if doc_id in self._lengths:
            raise ValueError(f"document already indexed: {doc_id}")
        terms = self.analyzer.analyze(text)
        self._lengths[doc_id] = len(terms)
        for term, tf in Counter(terms).items():
            plist = self._lists.setdefault(term, [])
            plist.append((doc_id, tf))
            plist.sort()

    def postings(self, term):
        return list(self._lists.get(term, []))

    def doc_freq(self, term):
        return len(self._lists.get(term, []))

    def doc_length(self, doc_id):
        return self._lengths[doc_id]

    @property
    def num_docs(self):
        return len(self._lengths)

    @property
    def avg_doc_length(self):
        return sum(self._lengths.values()) / len(self._lengths)


STOP = ["a", "and", "as", "in", "is", "of", "the", "their"]
RANKERS = {"boolean": BooleanAnd, "tfidf": TfIdf, "bm25": BM25}


def cli(argv=None):
    """The command-line shell: python cli.py DOCS [--ranker NAME] [-k N] QUERY..."""
    parser = argparse.ArgumentParser(
        description="Search a file of documents, one 'id<TAB>text' per line.")
    parser.add_argument("docs")
    parser.add_argument("query", nargs="+")
    parser.add_argument("--ranker", choices=sorted(RANKERS), default="tfidf")
    parser.add_argument("-k", type=int, default=10)
    args = parser.parse_args(argv)
    analyzer = Analyzer(STOP)
    index = InMemoryIndex(analyzer)
    for line in Path(args.docs).read_text(encoding="utf-8").splitlines():
        doc_id, text = line.split("\t", 1)
        index.add(doc_id, text)
    engine = SearchEngine(analyzer, index, RANKERS[args.ranker]())
    hits = engine.search(" ".join(args.query), args.k)
    for rank, (doc_id, score) in enumerate(hits, 1):
        print(f"{rank}. {doc_id}  {score:.4f}")


DOCS = {
    "d1": "Arctic sea ice is declining as the climate warms.",
    "d2": "A warming climate threatens Arctic seabirds and their food.",
    "d3": "Climate models predict warmer winters in Europe.",
    "d4": "Seabirds of the Arctic: a field guide.",
}
QUERY = "arctic climate warming"


def build(cls=InMemoryIndex, analyzer=None):
    analyzer = analyzer or Analyzer(STOP)
    index = cls(analyzer)
    for doc_id, text in DOCS.items():
        index.add(doc_id, text)
    return analyzer, index


def rounded(results, places=3):
    return [(d, round(s, places)) for d, s in results]


# ------------------------------------------------------------------ the test scaffold
def test_tfidf_matches_hand_computation():
    analyzer, index = build()
    results = dict(SearchEngine(analyzer, index, TfIdf()).search(QUERY))
    assert abs(results["d1"] - 0.551) < 1e-3
    assert abs(results["d3"] - 0.125) < 1e-3


def test_no_query_term_no_result():
    analyzer, index = build()
    for ranker in (BooleanAnd(), TfIdf(), BM25()):
        for query in ("seabirds", "europe winters", "field guide"):
            terms = set(analyzer.analyze(query))
            for doc_id, _ in SearchEngine(analyzer, index, ranker).search(query):
                assert terms & set(analyzer.analyze(DOCS[doc_id])), (query, doc_id)


def test_analyzer_is_the_same_on_both_paths():
    analyzer, index = build()
    for word in ("warming", "Warms", "CLIMATE", "seabirds"):
        (term,) = analyzer.analyze(word)
        assert index.doc_freq(term) > 0


def test_duplicate_identifier_is_rejected():
    analyzer, index = build()
    before = {t: index.postings(t) for t in ("arctic", "climat", "warm")}, index.num_docs, index.avg_doc_length
    try:
        index.add("d1", "A different text about tropical forests.")
    except ValueError:
        pass
    else:
        raise AssertionError("second add was accepted")
    after = {t: index.postings(t) for t in ("arctic", "climat", "warm")}, index.num_docs, index.avg_doc_length
    assert before == after and index.doc_freq("tropic") == 0


def test_save_and_load_change_nothing():
    analyzer, index = build()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "index.json"
        index.save(path)
        again = InMemoryIndex.load(path, analyzer)
    vocabulary = sorted(index._postings)
    assert sorted(again._postings) == vocabulary
    for term in vocabulary:
        assert again.postings(term) == index.postings(term) and again.doc_freq(term) == index.doc_freq(term)
    assert again.num_docs == index.num_docs and again.avg_doc_length == index.avg_doc_length
    assert all(again.doc_length(d) == index.doc_length(d) for d in DOCS)
    for ranker in (BooleanAnd(), TfIdf(), BM25()):
        assert SearchEngine(analyzer, again, ranker).search(QUERY) == SearchEngine(analyzer, index, ranker).search(QUERY)


def test_two_index_implementations_agree():
    analyzer, first = build(InMemoryIndex)
    _, second = build(SortedListIndex, analyzer)
    for term in sorted(first._postings):
        assert first.postings(term) == second.postings(term)
    assert first.num_docs == second.num_docs and first.avg_doc_length == second.avg_doc_length
    for ranker in (BooleanAnd(), TfIdf(), BM25()):
        assert SearchEngine(analyzer, first, ranker).search(QUERY) == SearchEngine(analyzer, second, ranker).search(QUERY)


TESTS = [test_tfidf_matches_hand_computation, test_no_query_term_no_result,
         test_analyzer_is_the_same_on_both_paths, test_duplicate_identifier_is_rejected,
         test_save_and_load_change_nothing, test_two_index_implementations_agree]


if __name__ == "__main__":
    print("== Part 1: the sketch as printed in the article")
    analyzer, index = build()
    out = {}
    for ranker in (BooleanAnd(), TfIdf()):
        engine = SearchEngine(analyzer, index, ranker)
        out[type(ranker).__name__] = rounded(engine.search(QUERY))
        print(type(ranker).__name__, out[type(ranker).__name__])
    assert out["BooleanAnd"] == [("d1", 1.0), ("d2", 1.0)]
    assert out["TfIdf"] == [("d1", 0.551), ("d2", 0.551), ("d3", 0.125), ("d4", 0.125)]

    # a query path that lowercases but forgets to stem
    raw_terms = re.findall(r"[a-z]+", QUERY.lower())
    assert raw_terms == ["arctic", "climate", "warming"]
    assert BooleanAnd().score(raw_terms, index) == {}
    assert [index.doc_freq(t) for t in raw_terms] == [3, 0, 0]
    print("unstemmed query path:", BooleanAnd().score(raw_terms, index), "doc freqs", [index.doc_freq(t) for t in raw_terms])

    # idf with the natural logarithm: every score times ln 10, same order
    class TfIdfLn(TfIdf):
        def score(self, query_terms, index):
            return {d: s * math.log(10) for d, s in super().score(query_terms, index).items()}
    ln = SearchEngine(analyzer, index, TfIdfLn()).search(QUERY)
    assert [d for d, _ in ln] == ["d1", "d2", "d3", "d4"] and rounded(ln) == [("d1", 1.269), ("d2", 1.269), ("d3", 0.288), ("d4", 0.288)]
    assert round(math.log(10), 4) == 2.3026 and abs(dict(ln)["d1"] - 0.551) > 1e-3
    print("natural-log idf:", rounded(ln))

    print("\n== Reference pass (Nov 2026)")
    # lengths and the average under the two definitions of document length
    assert [index.doc_length(d) for d in DOCS] == [6, 6, 6, 4] and index.avg_doc_length == 5.5
    _, tok = build(TokenLengthIndex, analyzer)
    assert [tok.doc_length(d) for d in DOCS] == [9, 9, 7, 7] and tok.avg_doc_length == 8.0

    bm_terms = rounded(SearchEngine(analyzer, index, BM25()).search(QUERY), 4)
    bm_tokens = rounded(SearchEngine(analyzer, tok, BM25()).search(QUERY), 4)
    print("BM25, length = index terms:", bm_terms)
    print("BM25, length = all tokens: ", bm_tokens)
    assert bm_tokens == [("d1", 0.6182), ("d2", 0.6182), ("d3", 0.1678), ("d4", 0.1678)]   # the architecture article
    assert bm_terms == [("d1", 0.6238), ("d2", 0.6238), ("d4", 0.1752), ("d3", 0.1582)]
    # the intermediate values quoted in the article
    assert round(1 - 0.5 + 0.5 * 6 / 5.5, 4) == 1.0455 and round(1 - 0.5 + 0.5 * 4 / 5.5, 4) == 0.8636
    assert round(1 / 1.0455, 4) == 0.9565 and round(1 / 0.8636, 4) == 1.1579
    sat6 = (1 / (0.5 + 0.5 * 6 / 5.5)) / (1.2 + 1 / (0.5 + 0.5 * 6 / 5.5))
    sat4 = (1 / (0.5 + 0.5 * 4 / 5.5)) / (1.2 + 1 / (0.5 + 0.5 * 4 / 5.5))
    assert round(sat6, 4) == 0.4435 and round(sat4, 4) == 0.4911
    idf3, idf2 = math.log(1 + 1.5 / 3.5), math.log(1 + 2.5 / 2.5)
    assert round(idf3, 4) == 0.3567 and round(idf2, 4) == 0.6931
    assert round(sat6 * (2 * idf3 + idf2), 4) == 0.6238 and round(sat6 * idf3, 4) == 0.1582 and round(sat4 * idf3, 4) == 0.1752

    # the command-line shell on the four documents
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "arctic.tsv"
        path.write_text("\n".join(f"{k}\t{v}" for k, v in DOCS.items()), encoding="utf-8")
        shell = {}
        for name in ("boolean", "tfidf", "bm25"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli([str(path), "--ranker", name, "arctic", "climate", "warming"])
            shell[name] = buf.getvalue().splitlines()
            print(f"cli --ranker {name}:", shell[name])
    assert shell["boolean"] == ["1. d1  1.0000", "2. d2  1.0000"]
    assert shell["tfidf"] == ["1. d1  0.5509", "2. d2  0.5509", "3. d3  0.1249", "4. d4  0.1249"]
    assert shell["bm25"] == ["1. d1  0.6238", "2. d2  0.6238", "3. d4  0.1752", "4. d3  0.1582"]

    # the test scaffold
    for test in TESTS:
        test()
        print("passed:", test.__name__)
    assert len(TESTS) == 6
