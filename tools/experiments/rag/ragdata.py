"""Question-answering data for the retrieval-augmented generation pages: Liu et al.'s multi-document version of NQ-Open.

Runs under either Python (standard library only).

Source: the data released with Liu et al. (2024), "Lost in the middle: How language models use long contexts",
repository github.com/nelson-liu/lost-in-the-middle at commit 29b8a6d042ce29abccee3db1a73171a107d7e6af (MIT
licence for the repository). The questions and short answers are NQ-Open (Natural Questions, Kwiatkowski et al.
2019, released by Google under CC BY-SA 3.0); the passages are 100-word chunks of English Wikipedia (CC BY-SA).
Each example has 20 passages: the NQ-annotated gold paragraph (chunked to about 100 words) and the 19 highest
ranked passages that a Contriever retriever returned for the question and that do not contain an annotated
answer. Files are downloaded once into the system temp folder and checked against SHA-256 hashes; nothing
downloaded is committed.

`examples()` returns the 2,655 examples with the gold passage first (the file with the gold at position 0).
`clean_examples()` keeps those whose gold passage contains an answer under the SQuAD normalization of Liu et
al.'s scorer and whose 19 distractors contain none (2,345). `sample(n, seed)` draws questions from those.
`with_gold_at(ex, i)` moves the gold passage to position i, which is how Liu et al.'s script builds its files
(the distractors keep their retrieval order); `context_runs.check_construction()` checks this against the
published gold-at-9 file for every question of the runs.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import random
import re
import string
import tempfile
import urllib.request
from pathlib import Path

COMMIT = "29b8a6d042ce29abccee3db1a73171a107d7e6af"
BASE = f"https://raw.githubusercontent.com/nelson-liu/lost-in-the-middle/{COMMIT}/"
FILES = {
    "nq-open-20_total_documents_gold_at_0.jsonl.gz": (
        "qa_data/20_total_documents/nq-open-20_total_documents_gold_at_0.jsonl.gz",
        "69a8dd87a45f07fb3ed9b804917a89db975cd6e488682fc838edca029cc3881f"),
    "nq-open-20_total_documents_gold_at_9.jsonl.gz": (
        "qa_data/20_total_documents/nq-open-20_total_documents_gold_at_9.jsonl.gz",
        "cbada411f70235afc47d9b5407e9358ad72eb021742402ff032c8b65076ffb2f"),
    "qa.prompt": ("src/lost_in_the_middle/prompts/qa.prompt",
                  "368a84fe24373cc0a3a789ce5e62e6854994ece138747c93c76f25aafea25411"),
    "closedbook_qa.prompt": ("src/lost_in_the_middle/prompts/closedbook_qa.prompt",
                             "5b75e2b95b1562cdd9a1e8f69a32073eb8966cfa82634bd70b1259daf717193b"),
    "metrics.py": ("src/lost_in_the_middle/metrics.py",
                   "b2ac7e1c2fac7e1d09aabbeee782bebe4fb74b650b42cb9111b88692e5a2f35e"),
}
CACHE = Path(tempfile.gettempdir()) / "rag-cache" / "litm"


def path(name: str) -> Path:
    rel, sha = FILES[name]
    p = CACHE / name
    if not p.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(BASE + rel, headers={"User-Agent": "python-urllib"})
        data = urllib.request.urlopen(req, timeout=120).read()
        tmp = p.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(p)
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h != sha:
        raise SystemExit(f"{name}: SHA-256 {h} does not match the recorded {sha}")
    return p


def text_file(name: str) -> str:
    """A prompt template, with trailing newlines removed as Liu et al.'s prompting.py does."""
    return path(name).read_text(encoding="utf-8").rstrip("\n")


def _load(name: str) -> list:
    with gzip.open(path(name), "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


_cache: dict = {}


def examples() -> list:
    if "ex" not in _cache:
        rows = _load("nq-open-20_total_documents_gold_at_0.jsonl.gz")
        for i, r in enumerate(rows):
            r["qid"] = f"nq{i:04d}"  # line number in the published file
            assert r["ctxs"][0]["isgold"] and not any(c["isgold"] for c in r["ctxs"][1:])
        _cache["ex"] = rows
    return _cache["ex"]


# ---- Liu et al.'s scorer (SQuAD normalization; an answer counts if it is a substring of the prediction)

def normalize_answer(s: str) -> str:
    s = s.lower()
    exclude = set(string.punctuation)
    s = "".join(ch for ch in s if ch not in exclude)
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def best_subspan_em(prediction: str, answers: list) -> int:
    p = normalize_answer(prediction)
    return int(any(normalize_answer(a) in p for a in answers))


def score(model_answer: str, answers: list) -> int:
    """Liu et al.'s accuracy: best_subspan_em (their metrics.py) on the first line of the answer, the cut their
    scripts/evaluate_qa_responses.py makes at 29b8a6d.
    We strip leading whitespace first (an API response that opens with a blank line would otherwise score 0)."""
    return best_subspan_em(model_answer.strip().split("\n")[0].strip(), answers)


def has_answer(text: str, answers: list) -> bool:
    return bool(best_subspan_em(text, answers))


def clean_examples() -> list:
    if "clean" not in _cache:
        out = []
        for r in examples():
            if has_answer(r["ctxs"][0]["text"], r["answers"]) and not any(
                    has_answer(c["text"], r["answers"]) for c in r["ctxs"][1:]):
                out.append(r)
        _cache["clean"] = out
    return _cache["clean"]


def sample(n: int, seed: int) -> list:
    pool = clean_examples()
    rng = random.Random(seed)
    idx = sorted(rng.sample(range(len(pool)), n))
    return [pool[i] for i in idx]


def with_gold_at(ex: dict, i: int) -> list:
    ctxs = list(ex["ctxs"])
    gold = ctxs.pop(0)
    ctxs.insert(i, gold)
    return ctxs


def format_docs(ctxs: list) -> str:
    """Liu et al.'s document format (prompting.py): 'Document [n](Title: t) text', one per line."""
    return "\n".join(f"Document [{i + 1}](Title: {c['title']}) {c['text']}" for i, c in enumerate(ctxs))


def qa_prompt(question: str, ctxs: list) -> str:
    return text_file("qa.prompt").format(question=question, search_results=format_docs(ctxs))


def closedbook_prompt(question: str) -> str:
    return text_file("closedbook_qa.prompt").format(question=question)


# ---- a small retrieval corpus and BM25 over it
#
# The corpus is the union of every passage in the 2,655 examples: each example's gold chunk (id "gold:<qid>")
# and its 19 distractors (their Wikipedia passage ids from the published file), each passage once. For a question
# the corpus holds its own gold chunk, its own 19 hard distractors and about 50,000 passages retrieved for other
# questions. BM25 (Lucene's idf ln(1 + (N - df + 0.5)/(df + 0.5)), k1 = 1.2, b = 0.75) over
# lowercased word tokens of title and text, no stemming, no stopword list.

_TOK = re.compile(r"\w+", re.UNICODE)


def tokens(s: str) -> list:
    return _TOK.findall(s.lower())


def corpus() -> dict:
    """passage id -> {"title", "text"}; ids sorted for a deterministic order."""
    if "corpus" not in _cache:
        c = {}
        for r in examples():
            g = r["ctxs"][0]
            c[f"gold:{r['qid']}"] = {"title": g["title"], "text": g["text"]}
            for d in r["ctxs"][1:]:
                pid = f"w:{d['id']}"
                if pid in c:
                    assert c[pid]["text"] == d["text"], pid
                else:
                    c[pid] = {"title": d["title"], "text": d["text"]}
        _cache["corpus"] = dict(sorted(c.items()))
    return _cache["corpus"]


class BM25:
    def __init__(self, k1: float = 1.2, b: float = 0.75):
        import math
        self.k1, self.b = k1, b
        self.ids = list(corpus())
        self.post: dict = {}
        self.dl = []
        for j, pid in enumerate(self.ids):
            p = corpus()[pid]
            toks = tokens(p["title"] + " " + p["text"])
            self.dl.append(len(toks))
            tf: dict = {}
            for t in toks:
                tf[t] = tf.get(t, 0) + 1
            for t, n in tf.items():
                self.post.setdefault(t, []).append((j, n))
        self.N = len(self.ids)
        self.avgdl = math.fsum(self.dl) / self.N
        self.idf = {t: math.log(1 + (self.N - len(pl) + 0.5) / (len(pl) + 0.5)) for t, pl in self.post.items()}

    def top(self, query: str, k: int) -> list:
        """[(passage id, score)] best first; ties broken by passage id."""
        import math
        acc: dict = {}
        for t in sorted(set(tokens(query))):
            if t not in self.post:
                continue
            w = self.idf[t]
            for j, n in self.post[t]:
                norm = self.k1 * (1 - self.b + self.b * self.dl[j] / self.avgdl)
                acc.setdefault(j, []).append(w * n * (self.k1 + 1) / (n + norm))
        scored = sorted(((math.fsum(v), j) for j, v in acc.items()), key=lambda x: (-x[0], self.ids[x[1]]))
        return [(self.ids[j], s) for s, j in scored[:k]]
