"""Recorded runs for attribution-and-citation: answers with citations, and model-judged support.

Needs the repository environment (`.venv`, Python 3.11) for `llm.py`. Replays `data/runs/citation-*.jsonl.gz`;
`--live` sends what is missing (Message Batches API, half price).

Answers. The first 50 questions of `context_runs.questions()` (all among Opus's 150), each with BM25's top five
passages from the corpus of `ragdata.py`, numbered [1] to [5] in BM25 order, in Gao et al.'s (2023) VANILLA
format: their instruction (their Table 23) verbatim, then the documents as "Document [n](Title: t) text", then
"Question: q" and "Answer:". Gao et al. also prepend two worked demonstrations; we do not. Answered by Opus 5.5
and by Haiku 5.5, effort low, max_tokens 2048, no system prompt.

Statements. Each answer is split into sentences (`statements()`); the bracketed numbers in a sentence are its
citations; the statement text given to a judge has the citation markers removed.

Support judgments. phi(premise, hypothesis) in Gao et al.'s definitions is a yes/no judgment that the premise
entails the hypothesis. Here it is asked of a model (`JUDGE_PROMPT`), effort low, max_tokens 512, the first
character of the reply read as 1 or 0. The checks needed are those of Gao et al.: phi(concat(C_i), s_i) for every
statement with at least one citation, and for statements with two or more citations phi(c, s_i) and
phi(concat(C_i minus c), s_i) for each citation c. Judged by Haiku 5.5 and by Opus 5.5.
"""
from __future__ import annotations

import re
import sys

import context_runs as cr
import llm
import ragdata

N_Q = 50
ALCE_INSTRUCTION = (
    "Instruction: Write an accurate, engaging, and concise answer for the given question using only the provided "
    "search results (some of which might be irrelevant) and cite them properly. Use an unbiased and journalistic "
    "tone. Always cite for any factual claim. When citing several search results, use [1][2][3]. Cite at least one "
    "document and at most three documents in each sentence. If multiple documents support the sentence, only cite "
    "a minimum sufficient subset of the documents.")
JUDGE_PROMPT = (
    "Premise:\n{premise}\n\nHypothesis: {hypothesis}\n\n"
    "Does the premise entail the hypothesis? The hypothesis is entailed if a reader who accepts everything in the "
    "premise, and nothing else, would affirm it as true. Reply with the single digit 1 if it is entailed and 0 if "
    "it is not.")
MODELS = {"opus": llm.OPUS, "haiku": llm.HAIKU}
RETRY_MAX_TOKENS = 2048


def questions() -> list:
    return cr.questions()[:N_Q]


def passages(ex: dict) -> list:
    c = ragdata.corpus()
    return [dict(c[pid], id=pid) for pid, _ in cr.bm25_top20()[ex["qid"]][:5]]


def answer_prompt(ex: dict) -> str:
    return (ALCE_INSTRUCTION + "\n\n" + ragdata.format_docs(passages(ex)) + "\n\nQuestion: " + ex["question"]
            + "\nAnswer:")


def answers(tag: str, live: bool = False, wait: bool = True) -> dict:
    run = llm.Run(f"citation-answers-{tag}", live=live)
    items = [(ex["qid"], {"model": MODELS[tag], "max_tokens": 2048, "effort": "low",
                          "messages": [{"role": "user", "content": answer_prompt(ex)}]}) for ex in questions()]
    return run.batch(items, poll_seconds=60, wait=wait)


# ---- statements and citations

_CITE = re.compile(r"\[(\d+)\]")
_MARKDOWN = re.compile(r"(\*\*|__|\*|`)")
# a piece ending in an initialism (U.S., D.C., U.K.) or a title abbreviation does not end a sentence
_ABBREV = re.compile(r"(?:\b(?:[A-Z]\.){2,}|\b(?:Mr|Mrs|Ms|Dr|St|Jr|Sr|No|vs|Mt|Ft|Gen|Lt|Col|Sgt|Rev)\.)$")


def statements(text: str) -> list:
    """[(statement text without citation markers, sorted list of cited passage numbers)], one per sentence.

    A sentence ends at '.', '!' or '?' (with any citation markers and closing quotes or brackets that follow it)
    when the next non-space character starts a new sentence (an upper-case letter, a digit, a quote or the end).
    Line breaks also end a sentence; list bullets and headings are stripped. Citation markers that follow a
    sentence's final punctuation belong to that sentence."""
    out = []
    for line in text.replace("\r", "").split("\n"):
        line = _MARKDOWN.sub("", line).strip()
        line = re.sub(r"^(#+\s*|[-*•]\s+|\d+\.\s+)", "", line)
        if not line:
            continue
        pieces = re.split(r"(?<=[.!?])((?:\s*\[\d+\])*[\"')\]]*)\s+(?=[A-Z0-9\"'(“])", line)
        # re.split with a group returns [sent, tail, sent, tail, ..., sent]
        sents = []
        for i in range(0, len(pieces), 2):
            s = pieces[i] + (pieces[i + 1] if i + 1 < len(pieces) else "")
            if sents and _ABBREV.search(sents[-1]):
                sents[-1] = sents[-1] + " " + s  # "U.S. Army", "Dr. Smith": not a sentence end
            else:
                sents.append(s)
        for s in sents:
            cites = sorted({int(n) for n in _CITE.findall(s)})
            bare = re.sub(r"\s*\[\d+\]", "", s).strip()
            if bare:
                out.append((bare, cites))
    return out


# ---- support checks

def premise(ps: list, nums: list) -> str:
    return "\n\n".join(f"(Title: {ps[n - 1]['title']}) {ps[n - 1]['text']}" for n in nums)


def checks(ex: dict, ans_text: str) -> list:
    """[(check id, premise passage numbers, statement index, statement)] for Gao et al.'s definitions."""
    ps = passages(ex)
    out = []
    for i, (s, cites) in enumerate(statements(ans_text)):
        cites = [c for c in cites if 1 <= c <= len(ps)]
        if not cites:
            continue
        out.append((f"s{i}-all", cites, i, s))
        if len(cites) >= 2:
            for c in cites:
                rest = [d for d in cites if d != c]
                out.append((f"s{i}-only{c}", [c], i, s))
                out.append((f"s{i}-without{c}", rest, i, s))
    return out


def judge_params(model: str, ps: list, nums: list, s: str) -> dict:
    return {"model": model, "max_tokens": 512, "effort": "low",
            "messages": [{"role": "user", "content": JUDGE_PROMPT.format(premise=premise(ps, nums), hypothesis=s)}]}


def judgments(ans_tag: str, judge_tag: str, live: bool = False, wait: bool = True) -> dict:
    """(qid, check id) -> 0/1 (None if the judge's reply did not start with 0 or 1)."""
    ans = answers(ans_tag)
    run = llm.Run(f"citation-judge-{ans_tag}-by-{judge_tag}", live=live, store_prompts=False)
    items = []
    for ex in questions():
        ps = passages(ex)
        for cid, nums, _, s in checks(ex, llm.text(ans[ex["qid"]])):
            items.append((f"{ex['qid']}-{cid}", judge_params(MODELS[judge_tag], ps, nums, s)))
    recs = run.batch(items, poll_seconds=60, wait=wait)
    if not wait:
        return {}
    if live:
        run.prune({k for k, _ in items})
        run.flush()
    # replies with no verdict (cut off at max_tokens, or no leading digit) are asked again with more room
    retry = [(k, dict(p, max_tokens=RETRY_MAX_TOKENS)) for k, p in items if llm.digit(recs[k]) is None]
    rrun = llm.Run(f"citation-judge-{ans_tag}-by-{judge_tag}-retry", live=live, store_prompts=False)
    rrecs = rrun.batch(retry, poll_seconds=60) if retry else {}
    if live:
        rrun.prune({k for k, _ in retry})
    out = {}
    for key, rec in recs.items():
        qid, cid = key.split("-", 1)
        v = llm.digit(rec)
        out[(qid, cid)] = v if v is not None else llm.digit(rrecs[key])
    return out


def scores(ex: dict, ans_text: str, phi) -> dict:
    """Gao et al.'s citation recall and precision for one answer, given phi(check id) -> 0/1.

    Statement recall: 1 iff the statement cites something and phi(all cited, s) = 1.
    Citation precision: citation c of statement s scores 1 iff s has recall 1 and c is not irrelevant, where c is
    irrelevant iff phi(c alone, s) = 0 and phi(the other citations, s) = 1. With one citation the other set is
    empty, so the citation is irrelevant never, and its precision equals the statement's recall."""
    ps = passages(ex)
    sts = statements(ans_text)
    rec, prec = [], []
    for i, (s, cites) in enumerate(sts):
        cites = [c for c in cites if 1 <= c <= len(ps)]
        r = 1 if cites and phi(f"s{i}-all") == 1 else 0
        rec.append(r)
        for c in cites:
            if len(cites) >= 2:
                irrelevant = phi(f"s{i}-only{c}") == 0 and phi(f"s{i}-without{c}") == 1
            else:
                irrelevant = False
            prec.append(1 if (r == 1 and not irrelevant) else 0)
    return {"statements": len(sts), "recall": rec, "precision": prec}


if __name__ == "__main__":
    live = llm.live_flag()
    if live:
        for tag in ("opus", "haiku"):
            answers(tag, live, wait=False)
    for tag in ("opus", "haiku"):
        answers(tag, live)
    if live:
        for at in ("opus", "haiku"):
            for jt in ("haiku", "opus"):
                judgments(at, jt, live, wait=False)
    for at in ("opus", "haiku"):
        for jt in ("haiku", "opus"):
            judgments(at, jt, live)
    for at in ("opus", "haiku"):
        print(at, llm.Run(f"citation-answers-{at}").cost())
