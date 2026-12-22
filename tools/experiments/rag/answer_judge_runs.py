"""Recorded model judgments of answer correctness for the context runs (assembling-the-context,
evaluating-retrieval-augmented-systems).

Needs an environment with `anthropic==2.4.0` for `--live` (see README); replays `data/runs/answerjudge-*.jsonl.gz`.

Each judgment shows the judge the question, the gold answers of NQ-Open (any one is acceptable) and the reader's
whole response, and asks whether the response answers the question with one of the gold answers or an answer
that means the same (`PROMPT`). Effort low, max_tokens 512; the first character of the reply is read as 1 or 0.

- Haiku 5.5 judges every response of `context_runs.py` (both readers, all ten conditions).
- Opus 5.5 judges Opus's responses in three conditions: closedbook, gold09 and bm25k05.
"""
from __future__ import annotations

import context_runs as cr
import llm

PROMPT = (
    "Question: {question}\n"
    "Gold answers (any one is acceptable): {gold}\n"
    "Response: {response}\n\n"
    "Does the response answer the question with one of the gold answers, or with an answer that means the same "
    "thing? Judge only the answer the response gives, not its explanation. Reply with the single digit 1 if it "
    "does and 0 if it does not.")
OPUS_JUDGED = ["closedbook", "gold09", "bm25k05"]
RETRY_MAX_TOKENS = 2048  # for replies that gave no verdict within 512 tokens


def params(model: str, ex: dict, response: str) -> dict:
    gold = "; ".join(ex["answers"])
    return {"model": model, "max_tokens": 512, "effort": "low",
            "messages": [{"role": "user", "content": PROMPT.format(question=ex["question"], gold=gold,
                                                                   response=response.strip())}]}


def responses(reader: str) -> dict:
    """(qid, cond) -> response text, from the recorded context runs."""
    out = {}
    for fam, conds in (("position", cr.POS_CONDS), ("bm25", cr.BM25_CONDS)):
        recs = cr.load(reader, fam)
        for ex in cr.model_questions(reader):
            for c in conds:
                out[(ex["qid"], c)] = llm.text(recs[f"{ex['qid']}-{c}"])
    return out


def judge(reader: str, judge_tag: str, live: bool = False) -> dict:
    """(qid, cond) -> 0/1/None."""
    resp = responses(reader)
    exs = {ex["qid"]: ex for ex in cr.model_questions(reader)}
    conds = cr.POS_CONDS + cr.BM25_CONDS if judge_tag == "haiku" else OPUS_JUDGED
    run = llm.Run(f"answerjudge-{reader}-by-{judge_tag}", live=live, store_prompts=False)
    out = {}
    items = {c: [(f"{q}-{c}", params(cr.MODELS[judge_tag], exs[q], resp[(q, c)])) for q in exs] for c in conds}
    if live:
        for c in conds:
            run.batch(items[c], wait=False)
    recs = {}
    for c in conds:
        recs.update(run.batch(items[c], poll_seconds=60))
    # replies with no verdict (cut off at max_tokens, or no leading digit) are asked again with more room
    allp = dict(kv for c in conds for kv in items[c])
    retry = [(k, dict(allp[k], max_tokens=RETRY_MAX_TOKENS)) for k in sorted(recs) if llm.digit(recs[k]) is None]
    rrecs = {}
    if retry:
        rrun = llm.Run(f"answerjudge-{reader}-by-{judge_tag}-retry", live=live, store_prompts=False)
        rrecs = rrun.batch(retry, poll_seconds=60)
    for key, rec in recs.items():
        q, cc = key.split("-", 1)
        v = llm.digit(rec)
        out[(q, cc)] = v if v is not None else llm.digit(rrecs[key])
    return out


if __name__ == "__main__":
    import sys
    live = llm.live_flag()
    jobs = [("opus", "haiku"), ("haiku", "haiku"), ("opus", "opus")]
    for reader, jt in jobs:
        if f"{reader}-by-{jt}" in sys.argv or not any("-by-" in a for a in sys.argv):
            judge(reader, jt, live)
    for name in ("answerjudge-opus-by-haiku", "answerjudge-haiku-by-haiku", "answerjudge-opus-by-opus"):
        print(name, f"${llm.Run(name).cost():.4f}")
