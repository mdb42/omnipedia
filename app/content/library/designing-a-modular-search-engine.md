---
title: Designing a Modular Search Engine
summary: How to divide a search engine so that its analyzer, index, rankers and presenters can be replaced, compared and tested. Why fair comparisons of ranking models need the rest held fixed, with the open-source BM25 runs that spread on Gov2; boundaries chosen by the design decision each part hides, after Parnas; a runnable Python sketch on the four Arctic documents; how adding BM25 grows the index interface and exposes what "document length" means; tests against hand computation and a reference engine; this site's search engine and Lucene, Anserini and Pyserini as working instances; and four worked problems (a layout, a shell, a reference test, persistence and a second index).
tags: information retrieval, software design, search engines, implementation
parent: information-retrieval-foundations
---

A search engine whose ranking models are to be compared, replaced and tested should put each stage behind a narrow interface that hides one design decision, with one-way dependencies and one analyzer for documents and queries. A Python sketch on four Arctic documents and the query `arctic climate warming` gives a Boolean AND of d1 and d2, and TF-IDF scores of 0.551 for them and 0.125 for the others. A query path that skips stemming returns nothing, silently. BM25 ($k_1 = 1.2$, $b = 0.5$) needs one more index statistic, average document length. Length counted in all tokens reproduces this site's engine (0.6182, 0.1678); counted in index terms, it puts d4 above d3, so length belongs in the index's contract. Limits: the sketch is in memory; nothing checks which analyzer built an index.

Four one-sentence documents about the Arctic can be ranked for the query `arctic climate warming` in two ways that [[search-engine-architecture|The Architecture of a Search Engine]] works out by hand. The same page computes a third, BM25, with this site's engine. A [[boolean-retrieval|Boolean]] AND returns d1 and d2. A TF-IDF score ranks the same two first, at 0.551 each, and adds d3 and d4 below them at 0.125. BM25 scores d1 and d2 at 0.6182 and d3 and d4 at 0.1678, and the question is which of the three serves a searcher best. The answer is only as good as the comparison. Suppose that moving from TF-IDF to BM25 also changed how the words were stemmed or how document lengths were counted. A difference in the rankings could then come from either change, and nothing in the numbers would say which.

Written as one long script, a search engine makes that comparison hard to trust: changing the ranking function means editing code that also tokenizes, indexes and prints results. A **modular design** puts each stage of the [[search-engine-architecture|search engine pipeline]] behind an interface, and writes every other stage against the interface rather than the code behind it. The ranking model can then change while the analysis, the index and the documents stay byte for byte the same. The same boundaries let the index be made faster or smaller without touching a ranker. They also let one part be swapped for a setting that needs it, as [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]] shows with a permission filter, sorting by date and the parsing of product attributes.

This page assumes the pipeline and the hand-worked scores of [[search-engine-architecture|The Architecture of a Search Engine]]. It is the home of the modular decomposition of a search engine, of the index interface as a contract, and of testing retrieval code against hand computation and a reference implementation. It follows Parnas (1972) on dividing systems into modules and Manning, Raghavan and Schütze (2008, chs. 1, 2 and 6) for the models in the sketch. Lucene's documentation, Lin et al. (2016), Yang, Fang and Lin (2017) and Lin et al. (2021) supply the working instances, beside this site's own search code.

## Comparing rankers requires holding everything else fixed

A retrieval experiment holds the collection, the queries, the relevance judgments and the text analysis fixed, changes one thing, and measures the difference. That is the method [[retrieval-evaluation|Retrieval Evaluation]] describes. It needs a system whose parts can be varied one at a time. A ranking function that cannot be swapped without also changing the tokenizer gives a difference in effectiveness with two possible causes.

The Open-Source IR Reproducibility Challenge suggests how far runs under one model's name can spread. Lin et al. (2016, §§2–4) had the developers of seven open-source search engines build baselines on the Gov2 collection, about 25 million documents with TREC topics 701 to 850. Each system ran with its "out of the box" settings. Table 2 lists runs labeled BM25 from four of the systems (ATIRE, Lucene, MG4J and Terrier). Their mean average precision at rank 1000 over all 150 topics ranged from 0.2697 for Terrier to 0.3029 for Lucene (Table 2). Both Lucene runs were significantly better than Terrier's BM25 run (Tukey's HSD, $p < 0.05$). The paper found no other significant difference among the runs (§4, p. 414). The authors write that many runs "purport to implement the same model (e.g., BM25)". They attribute the spread, as their belief, to "relatively uninteresting differences in document pre-processing, tokenization, stemming, and stopwords" (§4, p. 414). The runs also used different BM25 parameters: $k_1 = 0.9$ and $b = 0.4$ for Lucene, $k_1 = 1.2$ and $b = 0.75$ for Terrier (§3). For Lucene and Terrier, the published runs cannot separate the parameters from the analysis as causes. ATIRE comes closest to holding the parameters fixed. It used Lucene's $k_1 = 0.9$ and $b = 0.4$ with "a modified version of BM25" and its own s-stripping stemmer, and scored 0.2902 against Lucene's 0.3029. The paper did not find that difference significant (§3; Table 2). When two systems differ in several parts at once, a comparison of their outputs cannot say which part made the difference. The authors' own proposed next step is modular in this sense. To test their suspicion that preprocessing explains much of the spread, they suggest a single document pre-processor, ideally through "a set of interfaces that allows different retrieval systems to inter-operate" (§6, pp. 418–419).

The same paper records what building the baselines turned up (§5, p. 417). In at least one case the exercise revealed "a hidden dependency", a pre-processing script that had never been released. In at least two cases it exposed bugs, later fixed. Neither kind of problem announces itself in a ranked list, which looks plausible whether or not the code is right.

Yang, Fang and Lin (2017, §2.2) give the same background for their toolkit, Anserini, citing earlier studies for two findings that Lin et al. (2016, p. 409) also report. Four systems that all claim to implement BM25 differed widely in effectiveness. And BM25 and query likelihood each name at least half a dozen variants, whose differences are sometimes statistically significant. Their proposed solution is "widely-available baselines that are both competitive in effectiveness and easy to replicate". This page reads a modular design as the same remedy applied inside a single system: the ranker becomes the only part that changes.

## Deciding where the boundaries go

The obvious way to divide a search engine follows its pipeline: read documents, analyze, index, parse the query, rank, present. Parnas (1972, p. 1056) describes this criterion, to "make each major step in the processing a module", as what one gets by drawing a flowchart, and argues that it is the wrong starting point. He compares two divisions of a small program that produces a KWIC index. In the first, every module shares the format in which lines are stored in memory, so a change to that format "would result in changes in every module" (p. 1055). In the second, each module hides one decision from the rest. "Every module in the second decomposition is characterized by its knowledge of a design decision which it hides from all others. Its interface or definition was chosen to reveal as little as possible about its inner workings" (p. 1056). His conclusion is a procedure: begin "with a list of difficult design decisions or design decisions which are likely to change", and design each module to hide one (p. 1058).

For a search engine, the decisions likely to change are easy to list, because each has alternatives treated on pages of their own:

| Component | The decision it hides | Alternatives on |
|---|---|---|
| Document source | Where documents come from and in what format: files, a database, a crawler | [[web-crawling|Web Crawling]], [[document-delineation|From Bytes to Documents]] |
| Analyzer | How text becomes index terms: tokenization, case, stop words, stemming | [[text-processing-and-indexing|Text Processing and Indexing]] |
| Index | How postings and statistics are stored: in memory or on disk, compressed or not | [[inverted-index|The Inverted Index]], [[index-compression|Index Compression]] |
| Query parser | What the query language allows: operators, phrases, fields | [[boolean-retrieval|Boolean Retrieval]] |
| Ranker | How a document is scored from the index's statistics | [[vector-space-model|The Vector Space Model]], [[cosine-similarity|Cosine Similarity]], [[probabilistic-retrieval|Probabilistic Retrieval]], [[binary-independence-model|Binary Independence Model]] |
| Presenter | How results are shown: titles, snippets, a page, a JSON response | |
| Evaluator | Which queries and judgments measure the ranking, and by which measures | [[retrieval-evaluation|Retrieval Evaluation]] |

For a search engine the two criteria mostly agree, because most pipeline stages happen to own one decision. Where they part is where the flowchart misleads. The length of a document, for instance, is computed when the index is built and used when a document is scored, so it belongs to two stages and is owned by neither. The BM25 section below shows what that costs.

The dependencies between the components run one way:

- the index depends on the analyzer, which it calls to turn each document into terms;
- a ranker depends on the index interface, not on any particular index;
- the search engine connects an analyzer, an index and a ranker;
- the evaluator depends only on the search engine's ability to answer a query.

Nothing depends on the presenter, so one engine can drive a command-line shell, a web page or an evaluation script. Parnas (1972, p. 1057) names the relation that matters here "uses" or "depends upon", and calls a system hierarchical when that relation is a partial ordering, with no cycles. He gives two benefits of the ordering. Each level is simplified because it uses the services of the levels below it. And the upper levels can be cut off while the lower ones remain usable. Here, an analyzer that depends on nothing can be tested, or reused in another program, with nothing else present. He also warns that the ordering and a clean division are "two desirable but independent properties" (p. 1058). A system can have one without the other.

{{figure: modules-sketch.svg | The components in the table, with the classes of the Python sketch below, and what each one uses. The sketch has no separate query parser: the search engine passes the query through the analyzer. No chain of arrows returns to a box it left, so the uses relation has no cycles. The two dashed boxes are interfaces: the search engine and the rankers depend only on them, and any class that implements them, such as InMemoryIndex or TfIdf, can be substituted.}}

## A working sketch in Python

A table of boundaries is easy to agree with, and the code shows whether it holds. The following Python implements the core of the design. It is small, but it runs, and it reproduces the scores that [[search-engine-architecture|The Architecture of a Search Engine]] computes by hand for the four Arctic documents.

The **analyzer** is one class, used for documents and queries alike. It lowercases the text, keeps runs of letters, drops stop words, and stems with the algorithm of Porter (1980) in its original form, the same steps the hand computation used:

```python
import math
import re
from abc import ABC, abstractmethod
from collections import Counter, defaultdict

from nltk.stem import PorterStemmer


class Analyzer:
    """Turns raw text into index terms. Used for documents and queries alike."""

    def __init__(self, stop_words):
        self.stop_words = set(stop_words)
        self.stemmer = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM)

    def analyze(self, text):
        tokens = re.findall(r"[a-z]+", text.lower())
        return [self.stemmer.stem(t) for t in tokens if t not in self.stop_words]
```

The **index interface** states what a ranking model may ask of an index, and nothing more: a term's postings, its document frequency, a document's length and the number of documents. An in-memory implementation stores postings in dictionaries. Another implementation could keep compressed postings on disk, and no ranking code would change, because no ranker ever sees the dictionaries.

```python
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
```

The `add` method rejects an identifier that is already in the index. Overwriting would be the shorter code, and it would be wrong: the old version's postings would stay behind, and a replaced document would still match terms it no longer contains. Supporting updates properly takes a delete operation that removes those postings and adjusts the collection statistics, which the sketch does not have.

**Rankers** share one method. A Boolean conjunction and a TF-IDF scorer are interchangeable because both use only the index interface. The Boolean model intersects the postings lists of the query terms (Manning, Raghavan and Schütze, 2008, ch. 1). The [[tf-idf|TF-IDF]] score sums, over the query terms, the term frequency times $\log_{10}(N/df)$ (ch. 6), computed on terms prepared as in ch. 2:

```python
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
```

`TfIdf` loops over the analyzed query terms as they come, so a term that appears twice in the query contributes twice to each score. That weights query terms by their frequency in the query. Iterating over `set(query_terms)` would treat the query as a set instead. Neither choice is wrong, but it is a decision, and the interface does not record it.

The **search engine** connects the parts. It analyzes the query with the analyzer it was given, asks the ranker for scores, and sorts them. Ties are broken by document identifier, so the output is the same on every run:

```python
class SearchEngine:
    def __init__(self, analyzer, index, ranker):
        self.analyzer, self.index, self.ranker = analyzer, index, ranker

    def search(self, query, k=10):
        terms = self.analyzer.analyze(query)
        scores = self.ranker.score(terms, self.index)
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:k]
```

Running both rankers on the four documents, with the eight stop words of the hand computation:

```python
docs = {
    "d1": "Arctic sea ice is declining as the climate warms.",
    "d2": "A warming climate threatens Arctic seabirds and their food.",
    "d3": "Climate models predict warmer winters in Europe.",
    "d4": "Seabirds of the Arctic: a field guide.",
}
analyzer = Analyzer(["a", "and", "as", "in", "is", "of", "the", "their"])
index = InMemoryIndex(analyzer)
for doc_id, text in docs.items():
    index.add(doc_id, text)

for ranker in (BooleanAnd(), TfIdf()):
    engine = SearchEngine(analyzer, index, ranker)
    hits = engine.search("arctic climate warming")
    print(type(ranker).__name__, [(d, round(s, 3)) for d, s in hits])
```

prints

```text
BooleanAnd [('d1', 1.0), ('d2', 1.0)]
TfIdf [('d1', 0.551), ('d2', 0.551), ('d3', 0.125), ('d4', 0.125)]
```

which matches the hand computation. The Boolean ranker returns d1 and d2, the two documents that contain all three stems. TF-IDF ranks the same two first and adds d3 and d4 below them, each matching one term.

## One analyzer for documents and queries

A query must pass through the same [[tokenization|tokenization]], [[stop-words|stop-word]] removal and stemming as the documents, or its terms silently fail to match. [[search-engine-architecture|The Architecture of a Search Engine]] makes the point for the pipeline. The sketch shows what it means for code.

**Example (a query path that forgets to stem).** The four Arctic documents are indexed with stemming. Suppose a second query path, written by hand for a new presenter, lowercases the query but does not stem it. Its Boolean AND for `arctic climate warming` returns nothing. The index holds the stems *climat* and *warm*, so the unstemmed *climate* and *warming* match no document. Only *arctic* survives, with a document frequency of 3 against 0 for the other two (checked by `tools/experiments/foundations/modular_sketch.py`, which runs the sketch with the stemmer removed from the query side). No error is raised. The result is simply empty.

Two copies of the analysis code invite exactly this. Each copy is correct when written, and they drift apart as one is changed and the other is not. The reliable remedy is structural: one analysis component that every path calls, so that there is no second copy to drift. Deliberate query-side additions, such as synonym expansion, are a separate design decision, made on purpose and documented. The danger is the accidental difference.

A shortcut gets the same guarantee at a price. The query path can call the index's own private preprocessing method. Documents and queries are then analyzed identically, but the query code now depends on an internal of one index class. Another index that stored postings or analyzed text differently would satisfy the interface and still break the query path. Making the analyzer its own component, handed to the index when it is built and to the search engine, gives the same guarantee with no such dependency.

The sketch still leaves a gap. Nothing in `SearchEngine` checks that the analyzer it is given is the one the index was built with. Both objects would satisfy their interfaces, and a mismatch would lower effectiveness without an error, as the unstemmed query path did. A larger system records the analyzer's configuration with the index (its stop list, its stemmer and the stemmer's mode) and builds the query analyzer from that record.

## Growing the interface for BM25

[[okapi-bm25|Okapi BM25]] adds two corrections to the TF-IDF score. Repeated occurrences of a term add less and less, and a match in a short document counts a little more than one in a long document. The second correction needs a document's length compared with the average length. The interface above can give `doc_length` for one document, but it cannot give the average: a ranker cannot sum the lengths without a way to list the documents. BM25, the third model, has revealed a statistic the interface lacks.

The fix is one new member of `Index`, implemented once in each index class:

```python
class Index(ABC):
    ...
    @property
    @abstractmethod
    def avg_doc_length(self): ...


class InMemoryIndex(Index):
    ...
    @property
    def avg_doc_length(self):
        return sum(self._lengths.values()) / len(self._lengths)
```

The ranker is one new class. It uses the formula of [[search-engine-architecture|The Architecture of a Search Engine]], with $k_1 = 1.2$, $b = 0.5$ and the IDF $\ln\left(1 + \frac{N - df + 0.5}{df + 0.5}\right)$ that Lucene uses:

```python
class BM25(Ranker):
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
```

The analyzer, the search engine and the two older rankers are unchanged. That is how an interface should grow: a new model reveals a statistic it needs, the index learns to supply it, and nothing else moves. Run on the sketch's index,

```python
def show(name, hits):
    print(name, [(d, round(s, 4)) for d, s in hits])

show("BM25", SearchEngine(analyzer, index, BM25()).search("arctic climate warming"))
```

prints

```text
BM25 [('d1', 0.6238), ('d2', 0.6238), ('d4', 0.1752), ('d3', 0.1582)]
```

These are not the scores of this site's engine on the same documents, which the architecture page gives as 0.6182 for d1 and d2 and 0.1678 for d3 and d4. And d4 is now ahead of d3, where the site's engine ties them. The formula is the same. The difference is in what the index reports as a document's length. `InMemoryIndex` counts index terms, after stop words are removed: 6, 6, 6 and 4, with an average of 5.5. The site's engine counts every token, stop words included: 9, 9, 7 and 7, with an average of 8. By hand, for the sketch's lengths, rounded to four places:

- d1 and d2: the divisor is $1 - 0.5 + 0.5 \times 6/5.5 = 1.0455$, so $tf' = 1/1.0455 = 0.9565$ and $tf'/(k_1 + tf') = 0.9565/2.1565 = 0.4435$. The three terms have IDF 0.3567, 0.3567 and 0.6931, which sum to 1.4065, and $0.4435 \times 1.4065 = 0.6238$.
- d3 has the same length as d1, so its one term, *climat*, gives $0.4435 \times 0.3567 = 0.1582$.
- d4: the divisor is $1 - 0.5 + 0.5 \times 4/5.5 = 0.8636$, so $tf' = 1.1579$ and $tf'/(k_1 + tf') = 1.1579/2.3579 = 0.4911$. Its one term, *arctic*, gives $0.4911 \times 0.3567 = 0.1752$.

d3 and d4 have 7 tokens each, but d4 loses three of them to the stop list (*of*, *the*, *a*) and d3 loses one (*in*). Counted in index terms, d4 is the shorter document, and BM25 rewards it.

An index class that counts tokens changes one method:

```python
class TokenLengthIndex(InMemoryIndex):
    """Counts every token, stop words included, as this site's engine does."""

    def add(self, doc_id, text):
        super().add(doc_id, text)
        self._lengths[doc_id] = len(re.findall(r"[a-z]+", text.lower()))


tokens_index = TokenLengthIndex(analyzer)
for doc_id, text in docs.items():
    tokens_index.add(doc_id, text)
show("BM25", SearchEngine(analyzer, tokens_index, BM25()).search("arctic climate warming"))
```

With it, the same `BM25` class prints

```text
BM25 [('d1', 0.6182), ('d2', 0.6182), ('d3', 0.1678), ('d4', 0.1678)]
```

which is the site engine's table to four places. Two indexes that both satisfy the interface gave two different rankings of d3 and d4, and neither is a bug. "Document length" turned out to be a decision the interface's name did not settle. It is made when the index is built and consumed when a document is scored, so it lives on the boundary between two components. A docstring on `doc_length` that says which tokens are counted is part of the contract, not decoration.

Lucene meets the same question and settles it in its scoring interface. Its `Similarity` class is consulted at indexing time, when `computeNorm` stores a per-document value that is "most useful for encoding length normalization information", and again at query time (Apache Lucene 9.12.0, `Similarity` documentation). The default stores the number of terms in a single byte. A flag decides whether "overlap tokens", such as synonyms injected at the same position, count toward a document's length, and changing it means reindexing. The documentation states the consequence for replacement. Because the supplied similarities share the default length encoding, "you can change the Similarity at runtime without reindexing", while a class that overrides it needs the documents reindexed. [[implementing-bm25|Implementing BM25]] reports how much such variants change effectiveness, Lucene's one-byte lengths among them, and measures the others on Cranfield.

The episode also says when an interface should be written. The four-member interface was written before any ranker used a length: `doc_length` was there for a model not yet written, and still missed what that model needed. It took the third model, BM25, to show that the average was needed, and a second index class to show that "length" had two meanings. Parnas's procedure starts from the decisions likely to change, and with one implementation those are guesses. He records a guess of his own that went wrong. In hindsight, his circular-shift module's interface fixed the order of the shifts, which gave "more information than necessary" and restricted the systems that could be built behind it. He classifies the choice as "a design error" (Parnas, 1972, p. 1056). This page draws a working rule from that; the rule is the page's reading, not Parnas's. Write the first version concretely, and extract an interface when the second implementation arrives. Only then is it clear which operations actually vary. An abstract class with a single implementation adds code without adding a choice.

The same reasoning argues for narrow interfaces. An index interface that also declared JSON export, memory reporting and the processing of individual files would make every alternative index implement all of them, even though no ranker uses them. Keeping the interface that rankers depend on to what rankers need, and moving reporting and persistence to separate interfaces or helper functions, keeps a second implementation cheap. Parnas puts the criterion as revealing "as little as possible" (p. 1056); the cost of a wide interface is paid by every implementation written later.

## Testing retrieval code

A bug in a ranking function rarely causes an error. It produces a slightly different ranking that looks plausible, which is the same property the reproducibility challenge ran into at the scale of whole systems. The most useful tests therefore use small collections with **hand-computed expected scores**, such as the four Arctic documents:

```python
def test_tfidf_matches_hand_computation():
    engine = SearchEngine(analyzer, index, TfIdf())
    results = dict(engine.search("arctic climate warming"))
    assert abs(results["d1"] - 0.551) < 1e-3
    assert abs(results["d3"] - 0.125) < 1e-3
```

**Example (a change of logarithm).** Suppose `TfIdf` computed idf with the natural logarithm instead of base 10. The ranking of the four documents would not change: every idf, and so every score, would be multiplied by the same constant, $\ln 10 \approx 2.3026$, giving 1.269, 1.269, 0.288 and 0.288. The test above still catches the slip, because it checks the score 0.551 and not only the order. A test that compared rankings alone would pass. That is why hand-computed scores are worth the trouble: an error that scales every score by the same factor is invisible to the order.

Other tests check properties that any correct implementation must have:

- a document containing none of the query terms is never returned;
- the analyzer produces, for a word in a query, a term that the index holds for the same word in a document;
- adding a document identifier twice is rejected and leaves the index unchanged;
- saving and loading an index, for implementations that support it, leaves every statistic unchanged;
- two index implementations return identical postings for the same collection.

The last kind of test is what makes it safe to replace a simple index with a faster one. The reproducibility challenge reports an outcome of that kind at full scale. Lucene built a count index and a positional index of Gov2, and its BM25 runs over the two scored the same mean average precision: 0.3029 on all 150 topics, and the same on each set of 50 (Lin et al., 2016, Table 2).

A stronger test compares a ranker with an independent implementation of the same model, a **reference implementation**. The BM25 class above passed such a test only once its index counted length as the reference did. That is what a reference is for: it finds the decisions on which two correct implementations differ. Pyserini's authors describe the practice at the scale of a toolkit, in the extended version of their paper (Lin et al., 2021, arXiv version, §5). Anserini's regression framework, for each test collection, builds the index from scratch, performs retrieval runs with different ranking models, evaluates them, and checks the effectiveness figures against expected results. Pyserini's own regression tests compare its output with Anserini's, to confirm that the Python interface introduces no bugs, and check that single-threaded and multi-threaded runs give identical results.

Beyond unit tests, the **evaluator** is the end-to-end test. Given queries with relevance judgments, it computes measures such as precision and average precision for each ranker. Whenever a component changes, rerunning the evaluation shows whether effectiveness rose, fell or stayed the same. Because the evaluator depends only on the engine's ability to answer a query, it can compare any two configurations of the engine without knowing how either was built.

## This site's search engine as a second instance

The search box on this site is a working engine of the same kind, and it divides the work differently from the sketch in instructive places. The description below was checked against the code on main on 20 December 2026 (commit `242a7cf1`). The engine does six things:

- builds an inverted index of the library's pages before any query, when a generation of the site is built (`SearchIndex` in `app/search.py`);
- ranks them with [[bm25f|BM25F]] over five fields: title, summary (with the page's tags), headings, body, and the names of Greek letters used in the page's mathematics, the last with a weight of 0.1 (`FIELDS` and `WEIGHTS`);
- for the full results, fuses that ranking with a dense ranking from a small sentence encoder;
- answers Boolean and phrase queries;
- suggests spelling corrections;
- gives instant results in the browser as a query is typed.

The figure shows the BM25F path. The table adds the two modules of the hybrid ranking, which sit beside it.

{{figure: modules-site.svg | The modules of this site's search engine and the checks around them, as drawn in November 2026: the BM25F path, without the dense and hybrid modules of the table. The server side runs from routes.py down to the stemmer and the article files. Notice that the browser's instant search does not call the server's code at all: it fetches the index that SearchIndex exports, and the parity test runs both sides on the same queries to confirm they rank alike.}}

| Module | Public interface | Used by |
|---|---|---|
| `porter.py` | `stem(word)` | `search.py`; `check_porter.py`, a local check, compares it with NLTK's implementation |
| `query.py` | `parse(query)` returns a tree and repair notes | `SearchIndex.search`; `hybrid.py`, to decide whether a query can be fused |
| `wiki.py` | `Wiki().all()` returns page records | `routes.py`, which hands the records to `SearchIndex` |
| `search.py` | `SearchIndex(articles)`, with `search(query)`, `suggest(query)` and `export()` | `routes.py`, `builder.py`, `evaluate.py`, `test_parity.py` |
| `search-core.js` | `new Index(data).search(text)` over the exported index | `search-ui.js` in the browser, and the parity test under Node |
| `dense.py` | `load(articles)` returns a `DenseIndex`, whose `search(query, limit)` ranks pages by their best passage, or `None` when the model or the passage vectors are missing or were built from other pages | `hybrid.py`; `test_hybrid.py` |
| `hybrid.py` | `build(index, articles)` returns a `HybridSearch`, whose `search(query)` takes the arguments of `SearchIndex.search` | `routes.py`, for `/search` and `/api/search`; `test_hybrid.py` |

The encoder behind `dense.py` is the pinned MiniLM model `all-MiniLM-L6-v2`, run with onnxruntime. Its passage vectors are computed before any query, at deploy (`tools/search/dense_build.py`) and when a new generation is built, and the site encodes only the query.

**The parser does not analyze.** `query.py` turns `(stemming OR lemmatization) AND NOT porter` into a tree of operators over the words as typed. It does not lowercase, remove stop words or stem: `The Porter's μ Warming` parses to the words *The*, *Porter*, *mu* and *Warming*. It does apply two normalizations, dropping a possessive *'s* and spelling a Greek letter by name. It applies them with the same functions (`strip_possessive` and `greek_names`) that the index's tokenizer calls. The index does the rest when it evaluates the tree, with the folding, stop list and stemmer it used when indexing. The parser can therefore be tested alone, as pure syntax, and it cannot analyze a word differently from the index. The risk the sketch's analyzer guards against remains in one place. Inside `SearchIndex`, indexing (`_build`) and query evaluation (`_stems`) each call the shared tokenizer, stop list and stemmer from their own code. A divergence between them would surface only as a failing test. The build checks, for instance, that every page ranks first for its own title.

**Ranking is a method, not a component.** Here the site departs from the sketch. BM25F is a method of `SearchIndex` (`_bm25f`), with its field weights and parameters as module constants, not a `Ranker` behind an interface. When variants were wanted for evaluation, the interface that emerged was narrower than a `Ranker` class. The evaluation code makes a variant by subclassing `SearchIndex` and overriding the methods that change (`_bm25f`, `title_bonus` or `search`). Every registered ranker, the dense and hybrid ones included, is reduced to a function from a query to a ranked list of pages (`tools/search/eval/rankers.py`). The fusion needs no more than that. `hybrid.rrf` takes two ranked lists and gives each page $\sum 1/(60 + \text{rank})$ over the two rankings' top 100, as [[rank-fusion|Rank Fusion]] defines reciprocal rank fusion and [[hybrid-retrieval|Hybrid Retrieval]] evaluates it.

The wrapper around the fusion depends on more than its formula suggests. To show the fused results, `HybridSearch` reads the index's page records directly (`index.docs`). It needs each page's title terms for the rule that a page whose title's index terms are exactly the query's comes first. It also calls the index's `snippet` method. A change to the layout of those records would break the hybrid results, although `SearchIndex.search` itself would be unchanged. BM25F answers alone in four cases. The query has operators that restrict the matches (AND, OR, NOT, a quoted phrase, a `+` or `-` sign, a field prefix). BM25F finds nothing for it. The setting `SEARCH_HYBRID` is off, or the dense index did not load. Or encoding the query fails, which affects that query only.

**The export is a contract, and a test enforces it.** BM25F gives each pair of a term and a page a fixed contribution to the score. So `export()` precomputes those weights, rounded to four places, and the browser's code only adds them up, with the same title bonus. The browser needs no stemmer and no BM25F of its own: a typed word is mapped to its index term through an exported word list. The instant results match only the BM25F part of the server's ranking, never the fused full results. The browser hides them for a query with quotes, parentheses, AND, OR or NOT, a leading sign, a field prefix or a `*`. `test_parity.py` enforces the contract. It runs `search-core.js` under Node and the server's BM25F path in Python on every page title, cut to 3, 6 and 10 characters and in full, and on the known-item queries. It compares the top eight results of each. It tolerates a swap only between pages whose server scores differ by less than 0.005, which the rounding of the exported weights can cause, and fails on any other difference. It is the test recommended above for two index implementations, applied across two languages.

**The evaluator is a script over judged queries.** `tools/search/evaluate.py` measures mean reciprocal rank and success at 1 and 3 on a file of known-item queries. Each query is paired with the one page that should come first. The BM25F field weights and $k_1$ were tuned by grid search on the first half of the file and checked on the held-out second half. The same script now also runs any registered ranker on further query sets, including topical queries with graded judgments, and compares two rankers with a paired bootstrap. That is the controlled comparison of the first section, in miniature: the queries and judgments stay fixed, and only the ranker changes.

**Nothing depends on the presenter.** The same searcher serves the results page and the JSON interface (`/api/search`, described for tool use at `/openapi.json`). It also serves the `search` tool of the site's MCP server, through which a language-model assistant can search the site. The instant results are a fourth presenter, built on the export rather than the searcher. [[how-this-search-works|How This Search Works]] traces the engine on its real index.

## How Lucene, Anserini and Pyserini divide the work

Lucene, and the research toolkits built on it, draw the same boundaries. The three are one lineage, Anserini built on Lucene and Pyserini on Anserini (Lin et al., 2021, §1), so they show one design that has survived long use, not three independent confirmations. Apache Lucene, the library beneath Solr and Elasticsearch (Yang, Fang and Lin, 2017, §1), keeps the analysis and the scoring in separate classes. Its `Analyzer` "represents a policy for extracting index terms from text", assembled from a tokenizer followed by a chain of filters (Apache Lucene 9.12.0, `Analyzer` documentation). Its scoring model is a pluggable `Similarity`, set on the index writer and on the searcher. As the BM25 section above describes, the supplied similarities share one length encoding. A searcher can therefore change the scoring model without reindexing, while a similarity that encodes length differently needs the documents indexed again.

Research toolkits build on that separation. Anserini wraps Lucene so that researchers can index standard test collections and run baselines such as BM25 and query likelihood with documented settings. It also advocates a multi-stage architecture, in which an initial Lucene ranking feeds reranking stages built through Anserini's interfaces (Yang, Fang and Lin, 2017, §2.2). Pyserini, its Python interface, adds dense retrieval and a hybrid searcher whose constructor takes a sparse searcher and a dense searcher and interpolates their scores (Lin et al., 2021, §3.1). Pyserini's design discussion lists the details that trip up researchers, among them building indexes "with the appropriate settings (tokenization, stopwords, etc.)" (§2). The toolkit ships pre-built indexes with the queries, relevance judgments and evaluation scripts of common test collections (§1). [[implementing-bm25|Implementing BM25]] returns to Anserini as a source of reproducible BM25 baselines.

Set beside one another, this site's hybrid search and Pyserini's make the same division with a different combination rule. Both keep the lexical and the dense ranker as separate components and combine their outputs in a third: Pyserini interpolates scores, this site fuses ranks. Neither ranker knows the other exists, which is what lets either be replaced. The comparison is this page's.

## Terms used on this page

- **Modular design**: a division of a system into components, each behind an interface, with every other component written against the interface rather than the code behind it.
- **Interface**: the operations a component offers and what each returns; here an abstract class such as `Index` or `Ranker`.
- **Analyzer**: the component that turns text into index terms (tokenization, case folding, stop-word removal, stemming), used for documents and queries alike.
- **Index term**: a unit stored in the index and matched against the query, here a stem such as `climat`.
- **Postings list**: one term's list of the documents that contain it, here with the term's frequency in each.
- **Document frequency** ($df$): the number of documents that contain a term.
- **Document length**: the number of tokens a document is counted as having; on this page either its index terms (stop words removed) or all its tokens.
- **Uses relation**: one component depending on another to do its work; a **partial ordering** of it has no cycles (Parnas, 1972).
- **Reference implementation**: an independent implementation of the same model, used to check another's results.
- **BM25F**: BM25 extended to documents with several weighted fields, the ranking of this site's engine.
- **Reciprocal rank fusion**: combining ranked lists by giving each item the sum, over the lists, of $1/(60 + \text{rank})$.
- **Norm** (Lucene): a per-document value stored at indexing time by a `Similarity`, usually encoding length normalization.

## Worked problems

The problems below extend the sketch. The script `tools/experiments/foundations/modular_sketch.py` contains every class and test used here and asserts every number.

**Problem 1 (a layout whose imports run one way).** Arrange the sketch's components as files so that every import follows the uses relation and no file imports one that depends on it.

*Solution.* One file per component, with imports that follow the arrows of the component figure, satisfies the rule:

```text
searchengine/
    analysis.py     Analyzer
    index.py        Index (interface), InMemoryIndex, SortedListIndex
    ranking.py      Ranker (interface), BooleanAnd, TfIdf, BM25
    engine.py       SearchEngine
    cli.py          the command-line shell
tests/
    test_engine.py  hand-computed scores and property tests
```

- `analysis.py` imports nothing from the package.
- `index.py` imports nothing from the package either. An index is handed an analyzer when it is built and calls its `analyze` method.
- `ranking.py` imports nothing from the package. A ranker receives an index as an argument and uses only the methods of the `Index` interface.
- `engine.py` uses an analyzer, an index and a ranker, all passed to it.
- `cli.py` is the only file that names concrete classes, because it is where the choice among them is made.

No file imports from a file below it in the list, so the uses relation is a partial order. Each of the first three files can be tested with nothing else present. The analyzer is a file of its own, not a method of the index, so the query path reaches it without touching any index's internals. Naming concrete classes in one file has a further effect: the rest of the code never needs to know which index or ranker it received. A factory that chooses an implementation from the collection's size, for instance a parallel index for large collections and a simple one otherwise, belongs in that file for the same reason.

**Problem 2 (a shell that selects a ranker by name).** Write a command-line shell that builds an index from a file of documents and answers a query with a ranker chosen on the command line.

*Solution.* The shell is the presenter, and it needs about twenty lines. It reads one document per line, as an identifier, a tab and the text:

```python
import argparse
from pathlib import Path

RANKERS = {"boolean": BooleanAnd, "tfidf": TfIdf, "bm25": BM25}
STOP = ["a", "and", "as", "in", "is", "of", "the", "their"]


def cli(argv=None):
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
```

On a file holding the four Arctic documents, `cli.py arctic.tsv --ranker tfidf arctic climate warming` prints

```text
1. d1  0.5509
2. d2  0.5509
3. d3  0.1249
4. d4  0.1249
```

and with `--ranker boolean` it prints `1. d1  1.0000` and `2. d2  1.0000`. These are the sketch's results to four places. The score 0.5509 is the 0.551 of the earlier output, the sum $2\log_{10}(4/3) + \log_{10} 2 = 2 \times 0.1249 + 0.3010$, with each term rounded separately. The ranker is chosen by name from a table, so adding a model means adding one entry, and nothing else in the shell refers to a particular model.

**Problem 3 (testing a ranker against a reference).** [[search-engine-architecture|The Architecture of a Search Engine]] reports that this site's BM25F, on the one-word query `arctic`, scores d4 at 0.1678 and d1 and d2 at 0.1568 each. Use that as a reference for the sketch's `BM25` ranker, and say what a test needs in order to catch the length definition.

*Solution.* With `TokenLengthIndex` the sketch reproduces the reference exactly. With `InMemoryIndex` it gives different scores in the same order, so a test of the order alone would pass with the wrong definition.

- Token lengths (9, 9, 7, 7; average 8): the divisor is 1.0625 for d1 and d2 and 0.9375 for d4, the saturated frequencies are 0.4396 and 0.4706, and the IDF of *arctic* is 0.3567. So d4 scores $0.4706 \times 0.3567 = 0.1678$ and d1 and d2 score $0.4396 \times 0.3567 = 0.1568$: the reference to four places.
- Index-term lengths (6, 6, 6, 4; average 5.5): the saturated frequencies are 0.4435 and 0.4911, from the BM25 section. So d4 scores $0.4911 \times 0.3567 = 0.1752$ and d1 and d2 score $0.4435 \times 0.3567 = 0.1582$.

Both definitions rank d4 first, then d1 and d2, so on `arctic` the definitions disagree only in the scores. A reference test that compared orders would pass with the wrong index. On `arctic climate warming` they disagree in the order itself (d4 above d3 under index-term lengths), so a test on that query catches the difference even by order. A reference test is therefore strongest when it compares scores and includes a query on which the disputed quantity changes the ranking. Here that query needs two documents of equal token length that lose different numbers of words to the stop list.

**Problem 4 (persistence and a second index).** Give the index a way to be saved and loaded, add a second implementation of the interface, and write the tests that hold the sketch together.

*Solution.* Two short methods save and load an `InMemoryIndex` (with `json` imported). A second class, `SortedListIndex`, keeps each postings list as a sorted list of pairs instead of a dictionary and implements the same five members of the interface. Six tests, each a plain function with `assert` statements, hold the sketch together, and all six pass. Saving and loading:

```python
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
```

The analyzer is passed to `load` and not stored in the file. That keeps the file format simple. It also leaves open the gap named in the section on the analyzer: nothing checks that the analyzer handed to `load` is the one the index was built with. A fuller version writes the analyzer's configuration (stop list, stemmer and its mode) into the file and rebuilds the analyzer from it.

The conventions the tests rely on are the ones the sketch already shows:

- every interface method has a docstring that states what it returns, including units and order (`postings` returns pairs sorted by document identifier), and `doc_length` says which tokens it counts;
- a ranker touches an index only through the interface;
- every result is deterministic, with ties broken by identifier, so that a test can compare whole outputs;
- a number in a test comes from a hand computation that is written down, here the architecture page's tables.

The tests:

| Test | What it asserts on the four documents |
|---|---|
| `test_tfidf_matches_hand_computation` | d1 scores 0.551 and d3 scores 0.125, to within 0.001 |
| `test_no_query_term_no_result` | for three queries and all three rankers, every document returned contains at least one query term |
| `test_analyzer_is_the_same_on_both_paths` | *warming*, *Warms*, *CLIMATE* and *seabirds*, analyzed as queries, each give a term that is in the index |
| `test_duplicate_identifier_is_rejected` | a second `add` of d1 raises an error and leaves postings, document count and average length unchanged |
| `test_save_and_load_change_nothing` | an index saved to a file and loaded back has the same vocabulary, postings, lengths and average, and gives the same results under all three rankers |
| `test_two_index_implementations_agree` | `InMemoryIndex` and `SortedListIndex` return identical postings for every term and identical results under all three rankers |

`SortedListIndex` exists to make the sixth test possible, and the test is what would make it safe to replace the dictionary index with a compressed or on-disk one. The result is a layout whose imports run one way, a shell that selects a ranker by name, and an index interface with five members and three implementations. The three rankers agree with hand computation, BM25 given token lengths agrees with the site's engine, and six tests pass.

## What an interface leaves unstated, implementations decide differently

A modular search engine lets one part change while the rest stays fixed, and the four Arctic documents showed where that guarantee holds and where it leaks. It holds for whatever an interface states. A ranker that uses only postings, frequencies and lengths can be swapped without touching the index, and an index that passes the same tests can be swapped without touching a ranker. It leaks wherever a decision crosses a boundary without being written into it. A query path with its own copy of the analysis returned nothing. An index that counted length in index terms ranked d4 above d3 while satisfying the same interface as one that counted tokens. Four systems shipping BM25 under one name scored from 0.2697 to 0.3029 in mean average precision on Gov2, and two of them differed significantly. Lucene makes the length encoding part of its scoring interface, so that changing it forces a reindex, and this site's hybrid wrapper depends on page records that no interface names. Two correct implementations can be relied on to agree only on what the contract says. Designing the boundaries is therefore deciding which decisions to write down, and testing them is finding the ones that were missed.

Other pages build out each component. [[document-delineation|From Bytes to Documents]] starts where the sketch's analyzer assumed clean English sentences: how bytes on disk, in many encodings and formats, become the documents an analyzer can work with. [[text-processing-and-indexing|Text Processing and Indexing]] treats the analyzer's choices in full, and [[inverted-index|The Inverted Index]] and [[index-compression|Index Compression]] the structures an index interface hides. [[implementing-bm25|Implementing BM25]] builds a tested BM25 and measures what its variants change. [[rank-fusion|Rank Fusion]] derives the methods that combine rankers, and [[retrieval-evaluation|Retrieval Evaluation]] the measures an evaluator computes.

## References

- Apache Lucene 9.12.0 API documentation: `org.apache.lucene.analysis.Analyzer` and `org.apache.lucene.search.similarities.Similarity`. https://lucene.apache.org/core/9_12_0/core/ (accessed 20 December 2026).
- Lin, J., Crane, M., Trotman, A., Callan, J., Chattopadhyaya, I., Foley, J., Ingersoll, G., Macdonald, C., and Vigna, S. (2016). Toward reproducible baselines: The open-source IR reproducibility challenge. In *Proceedings of ECIR 2016*, LNCS 9626, 408–420.
- Lin, J., Ma, X., Lin, S.-C., Yang, J.-H., Pradeep, R., and Nogueira, R. (2021). Pyserini: A Python toolkit for reproducible information retrieval research with sparse and dense representations. In *Proceedings of SIGIR 2021*, 2356–2362. Cited from the authors' copy. The regression framework (§5) is cited from the extended version the paper refers to: Pyserini: An easy-to-use Python toolkit to support replicable IR research with sparse and dense representations, arXiv:2102.10073 (v1), §5 read.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 1–2 and 6. Cambridge University Press.
- Parnas, D. L. (1972). On the criteria to be used in decomposing systems into modules. *Communications of the ACM*, 15(12), 1053–1058.
- Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137.
- Yang, P., Fang, H., and Lin, J. (2017). Anserini: Enabling the use of Lucene for information retrieval research. In *Proceedings of SIGIR 2017*, 1253–1256. Cited from the authors' copy (cs.uwaterloo.ca).
