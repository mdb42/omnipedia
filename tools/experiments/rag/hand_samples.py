"""Draw the items for the reading judgments and print them without any automatic verdict.

Replay only, standard library only. Two samples, both with seed 20261118:

- `support`: entailment checks of Opus 5.5's cited answers (citation_runs.py). Every check on which the Haiku 5.5
  and Opus 5.5 judges disagree (or either gave no verdict), plus 40 drawn at random from the rest.
- `answers`: Opus 5.5's responses in the conditions closedbook, gold09 and bm25k05 (context_runs.py). Every
  response on which the substring rule, the Haiku judge and the Opus judge are not unanimous, plus 40 drawn at
  random from the unanimous ones.

    python hand_samples.py support > support-items.txt
    python hand_samples.py answers > answer-items.txt

The labels are written by a reader into data/hand-support.tsv and data/hand-answers.tsv (columns: item id,
label 0 or 1, note). The items are printed in a shuffled order, without the automatic verdicts.
"""
from __future__ import annotations

import random
import sys

SEED = 20261118


def support_items() -> list:
    import citation_runs as cit
    import llm
    ans = cit.answers("opus")
    jh, jo = cit.judgments("opus", "haiku"), cit.judgments("opus", "opus")
    items = []
    for ex in cit.questions():
        ps = cit.passages(ex)
        for cid, nums, _, s in cit.checks(ex, llm.text(ans[ex["qid"]])):
            items.append((f"{ex['qid']}-{cid}", cit.premise(ps, nums), s, jh.get((ex["qid"], cid)), jo.get((ex["qid"], cid))))
    dis = [it for it in items if it[3] is None or it[4] is None or it[3] != it[4]]
    rest = [it for it in items if it not in dis]
    rng = random.Random(SEED)
    pick = dis + rng.sample(rest, 40)
    rng.shuffle(pick)
    return [(i, p, s) for i, p, s, _, _ in pick], len(dis), len(items)


def answer_items() -> list:
    import answer_judge_runs as aj
    import context_runs as cr
    import ragdata
    resp = aj.responses("opus")
    jh, jo = aj.judge("opus", "haiku"), aj.judge("opus", "opus")
    exs = {ex["qid"]: ex for ex in cr.model_questions("opus")}
    items = []
    for c in aj.OPUS_JUDGED:
        for q, ex in exs.items():
            sub = ragdata.score(resp[(q, c)], ex["answers"])
            items.append((f"{q}-{c}", ex["question"], ex["answers"], resp[(q, c)], (sub, jh[(q, c)], jo[(q, c)])))
    split = [it for it in items if len(set(it[4])) > 1]
    rest = [it for it in items if len(set(it[4])) == 1]
    rng = random.Random(SEED)
    pick = split + rng.sample(rest, 40)
    rng.shuffle(pick)
    return [it[:4] for it in pick], len(split), len(items)


def labels(kind: str) -> dict:
    """item id -> 0/1 from data/hand-<kind>.tsv."""
    from pathlib import Path
    path = Path(__file__).resolve().parent / "data" / f"hand-{kind}.tsv"
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#") or line.startswith("item\t") or not line.strip():
                continue
            parts = line.split("\t")
            out[parts[0]] = int(parts[1])
    return out


if __name__ == "__main__":
    skip = labels("support" if sys.argv[1] == "support" else "answers") if "--unlabeled" in sys.argv else {}
    if sys.argv[1] == "support":
        items, nd, n = support_items()
        print(f"# {len(items)} support checks ({nd} judge disagreements of {n}, plus 40 random)")
        for i, p, s in items:
            if i in skip:
                continue
            print(f"\n=== {i}\nPREMISE:\n{p}\nSTATEMENT: {s}")
    else:
        items, ns, n = answer_items()
        print(f"# {len(items)} responses ({ns} not unanimous of {n}, plus 40 random unanimous)")
        for i, q, a, r in items:
            if i in skip:
                continue
            print(f"\n=== {i}\nQUESTION: {q}\nGOLD: {' | '.join(a)}\nRESPONSE: {r.strip()}")
