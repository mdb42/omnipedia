"""The recorded question-answering runs (Opus 5.5 and Haiku 5.5 on NQ-Open passages) behind assembling-the-context
and evaluating-retrieval-augmented-systems.

Needs the repository environment (`.venv`, Python 3.11) for `llm.py`. Replays the recorded runs in
`data/runs/context-*.jsonl.gz`; `--live` sends whatever is missing (Message Batches API, half price).

Questions: 300 drawn with seed 20261118 from the 2,345 clean examples of `ragdata.py` (gold passage contains an
answer, none of the 19 distractors does); Haiku 5.5 answers all 300, Opus 5.5 the first 150 drawn.

Conditions, each one request per question and model (Liu et al.'s prompt templates, their document format):
- closedbook: the question alone;
- oracle: the gold passage alone;
- gold00, gold04, gold09, gold14, gold19: the gold passage at position 1, 5, 10, 15 or 20 of 20 passages, the
  other 19 being the distractors in their retrieval order (Liu et al.'s construction);
- bm25k01, bm25k05, bm25k20: the top 1, 5 or 20 passages of BM25 over the 50,769-passage corpus of
  `ragdata.corpus()`, best first.

Every request: system prompt SYSTEM below, max_tokens 1024, output_config effort "low" (thinking cannot be turned
off on Opus 5.5; low effort keeps it short), no temperature (current models accept none). Prompts are rebuilt
from the hash-checked data on every run and recorded as hashes (store_prompts=False); `prompt(...)` rebuilds any
of them.

    python context_runs.py            # replay, print accuracy per condition and model
    python context_runs.py --live     # send missing requests
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import llm
import ragdata

HERE = Path(__file__).resolve().parent
SEED = 20261118
N_HAIKU, N_OPUS = 300, 150
SYSTEM = "Answer with a short phrase or a single sentence, with no explanation."
POSITIONS = [0, 4, 9, 14, 19]
KS = [1, 5, 20]
BM25_FILE = HERE / "data" / "bm25-top20.json"
POS_CONDS = ["closedbook", "oracle"] + [f"gold{i:02d}" for i in POSITIONS]
BM25_CONDS = [f"bm25k{k:02d}" for k in KS]
MODELS = {"opus": llm.OPUS, "haiku": llm.HAIKU}


def questions() -> list:
    """The 300 questions in draw order (the first 150 are Opus's)."""
    pool = ragdata.clean_examples()
    rng = random.Random(SEED)
    return [pool[i] for i in rng.sample(range(len(pool)), N_HAIKU)]


def model_questions(tag: str) -> list:
    qs = questions()
    return qs[:N_OPUS] if tag == "opus" else qs


def bm25_top20() -> dict:
    """qid -> [[passage id, score], ...] (20 best). Computed once and stored in data/bm25-top20.json."""
    if BM25_FILE.exists():
        return json.loads(BM25_FILE.read_text(encoding="utf-8"))
    bm = ragdata.BM25()
    out = {ex["qid"]: [[pid, round(s, 6)] for pid, s in bm.top(ex["question"], 20)] for ex in questions()}
    BM25_FILE.parent.mkdir(parents=True, exist_ok=True)
    BM25_FILE.write_text(json.dumps(out, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    return out


def contexts(ex: dict, cond: str) -> list | None:
    if cond == "closedbook":
        return None
    if cond == "oracle":
        return [ex["ctxs"][0]]
    if cond.startswith("gold"):
        return ragdata.with_gold_at(ex, int(cond[4:]))
    if cond.startswith("bm25k"):
        k = int(cond[5:])
        c = ragdata.corpus()
        return [dict(c[pid], id=pid) for pid, _ in bm25_top20()[ex["qid"]][:k]]
    raise ValueError(cond)


def prompt(ex: dict, cond: str) -> str:
    ctx = contexts(ex, cond)
    return ragdata.closedbook_prompt(ex["question"]) if ctx is None else ragdata.qa_prompt(ex["question"], ctx)


def params(model: str, ex: dict, cond: str) -> dict:
    return {"model": model, "max_tokens": 1024, "effort": "low", "system": SYSTEM,
            "messages": [{"role": "user", "content": prompt(ex, cond)}]}


def run_name(tag: str, family: str) -> str:
    return f"context-{family}-{tag}"


def load(tag: str, family: str, live: bool = False) -> dict:
    """custom_id -> record for one model and one family of conditions ('position' or 'bm25')."""
    conds = POS_CONDS if family == "position" else BM25_CONDS
    run = llm.Run(run_name(tag, family), live=live, store_prompts=False)
    out = {}
    items = {c: [(f"{ex['qid']}-{c}", params(MODELS[tag], ex, c)) for ex in model_questions(tag)] for c in conds}
    if live:  # one batch per condition, all submitted before any is collected
        for c in conds:
            run.batch(items[c], wait=False)
    for c in conds:
        out.update(run.batch(items[c], poll_seconds=60))
    return out


def check_construction() -> int:
    """with_gold_at(ex, 9) equals the published gold-at-9 file for every sampled question."""
    import gzip
    pub = {}
    with gzip.open(ragdata.path("nq-open-20_total_documents_gold_at_9.jsonl.gz"), "rt", encoding="utf-8") as f:
        for i, line in enumerate(f):
            pub[f"nq{i:04d}"] = json.loads(line)
    n = 0
    for ex in questions():
        mine = ragdata.with_gold_at(ex, 9)
        theirs = pub[ex["qid"]]
        assert theirs["question"] == ex["question"]
        assert [(c["title"], c["text"]) for c in mine] == [(c["title"], c["text"]) for c in theirs["ctxs"]], ex["qid"]
        assert theirs["ctxs"][9]["isgold"]
        n += 1
    return n


def accuracy(recs: dict, qs: list, cond: str) -> tuple:
    hits = [ragdata.score(llm.text(recs[f"{ex['qid']}-{cond}"]), ex["answers"]) for ex in qs]
    return sum(hits), len(hits)


if __name__ == "__main__":
    live = llm.live_flag()
    print("gold-at-9 construction matches the published file for", check_construction(), "questions")
    tops = bm25_top20()
    for tag in sys.argv[1:] if any(a in MODELS for a in sys.argv[1:]) else ["haiku", "opus"]:
        if tag not in MODELS:
            continue
        fams = [f for f in ("position", "bm25") if f in sys.argv[1:]] or ["position", "bm25"]
        for fam in fams:
            recs = load(tag, fam, live)
            qs = model_questions(tag)
            for c in (POS_CONDS if fam == "position" else BM25_CONDS):
                h, n = accuracy(recs, qs, c)
                print(f"{tag:6s} {c:11s} {h:4d}/{n}  {h / n:.3f}")
            print(f"  run {run_name(tag, fam)} cost ${llm.Run(run_name(tag, fam)).cost():.4f}")
