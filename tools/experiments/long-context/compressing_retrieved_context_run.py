"""GPU runs for the library article `compressing-retrieved-context` (unit `long-context-and-context-management`).

Run with the long-context CUDA environment (C:/Users/mdelb/venvs/long-context/Scripts/python.exe) from this
directory. Every block that puts a model on the GPU holds `gpulock.gpu('compressing-retrieved-context')` for at most
LOCK_MINUTES and frees the GPU before leaving it; long steps resume from what is already written.

Data. Liu et al.'s 20-passage version of NQ-Open (repository nelson-liu/lost-in-the-middle at 29b8a6d0, MIT; NQ-Open
CC BY-SA 3.0; passages from Wikipedia, CC BY-SA), loaded and hash-checked by `../rag/ragdata.py`. We draw N_Q questions
(seed SEED) from the 2,345 "clean" examples (the gold passage holds an annotated answer, no distractor does) and put
the gold passage at a position drawn uniformly from the 20 slots (same seed). The context to compress is the document
block of Liu et al.'s prompt, `Document [i](Title: t) text` lines; the instruction and the question are never
compressed.

Steps (each resumable):
  prep        draw the questions; writes data/<slug>/questions.json
  compress    deterministic compressors on the GPU: surprisal (one pass), surprisal (iterative, LLMLingua's
              segment-by-segment scheme), question-aware surprisal (conditional pointwise mutual information with the
              question, LongLLMLingua's fine-grained token metric), extractive sentence selection by a cross-encoder,
              and an abstractive summary by a small instruction model. Compressed contexts go to the cache folder
              (not committed); per-question statistics to data/<slug>/compress.jsonl.gz
  read        the reader on every condition (closed-book, oracle, full, each compressor at each ratio, random token
              dropping and random sentence selection with seeds 1..30); data/<slug>/reads.jsonl.gz
  timing      wall-clock times of each compressor and of the reader, batch size 1; data/<slug>/timing.json

Models (Hugging Face, pinned by revision):
  compressor LM   Qwen/Qwen2.5-0.5B            060db6499f32faf8b98477b0a26969ef7d8b9987  Apache-2.0
  reader          Qwen/Qwen2.5-1.5B-Instruct   989aa7980e4cf806f80c7fef2b1adb7bc71aa306  Apache-2.0
  summarizer      Qwen/Qwen2.5-0.5B-Instruct   7ae557604adf67be50417f59c2c2f167def9a775  Apache-2.0
  sentence scorer cross-encoder/ms-marco-MiniLM-L6-v2  233902d25c440f23af6f7d6e94d2946bac0bee0a  Apache-2.0
"""
from __future__ import annotations

import argparse
import gc
import gzip
import json
import math
import os
import random
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "rag"))
import ragdata  # noqa: E402
from gpulock import gpu as _gpu  # noqa: E402
import contextlib  # noqa: E402

_HELD = False


@contextlib.contextmanager
def gpu(who):
    """gpulock.gpu, re-entrant within this process (the extras step runs two GPU steps under one acquisition)."""
    global _HELD
    if _HELD:
        yield
        return
    with _gpu(who):
        _HELD = True
        try:
            yield
        finally:
            _HELD = False

SLUG = "compressing-retrieved-context"
DATA = HERE / "data" / SLUG
CACHE = Path(tempfile.gettempdir()) / "crc-cache"
SEED = 20261216
N_Q = 300
RATIOS = [0.5, 0.25, 0.1, 0.05]
SEEDS = list(range(1, 31))
# the random baselines at the two largest rates have 5 seeds, not 30: their inputs are the longest, and with the GPU
# shared by four runs the full 30 would have taken most of a day (decided 17 December 2026 after 21,312 readings)
SEEDS_AT = {0.5: SEEDS[:5], 0.25: SEEDS[:5], 0.1: SEEDS, 0.05: SEEDS}
SEGMENT = 100          # LLMLingua's segment size for iterative compression (their Section 5.1)
LOCK_MINUTES = 25

M_LM = ("Qwen/Qwen2.5-0.5B", "060db6499f32faf8b98477b0a26969ef7d8b9987")
M_READER = ("Qwen/Qwen2.5-1.5B-Instruct", "989aa7980e4cf806f80c7fef2b1adb7bc71aa306")
M_SUM = ("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775")
M_CE = ("cross-encoder/ms-marco-MiniLM-L6-v2", "233902d25c440f23af6f7d6e94d2946bac0bee0a")

INSTRUCTION = ("Write a high-quality answer for the given question using only the provided search results "
               "(some of which might be irrelevant).\n\n")
SUM_PROMPT = ("Documents:\n{docs}\n\nQuestion: {question}\n\nIn at most two sentences, write what the documents say "
              "that answers the question. Use only the documents.")
LN2 = math.log(2)


# ---------------------------------------------------------------- data

def write_jsonl_gz(path: Path, rows, mode="at"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, mode, encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")


def read_jsonl_gz(path: Path) -> list:
    if not path.exists():
        return []
    out = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:  # a line cut by an interrupted write
                pass
    return out


def questions() -> list:
    """The sampled questions with their 20 passages in reading order (gold at the drawn position)."""
    meta = json.loads((DATA / "questions.json").read_text(encoding="utf-8"))
    by_qid = {r["qid"]: r for r in ragdata.examples()}
    out = []
    for m in meta["questions"]:
        ex = by_qid[m["qid"]]
        out.append({"qid": m["qid"], "question": ex["question"], "answers": ex["answers"],
                    "gold_pos": m["gold_pos"], "ctxs": ragdata.with_gold_at(ex, m["gold_pos"]),
                    "gold": ex["ctxs"][0]})
    return out


def cmd_prep(_):
    pool = ragdata.clean_examples()
    rng = random.Random(SEED)
    idx = sorted(rng.sample(range(len(pool)), N_Q))
    qs = [{"qid": pool[i]["qid"], "gold_pos": rng.randrange(20)} for i in idx]
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "questions.json").write_text(json.dumps(
        {"seed": SEED, "pool": len(pool), "n": N_Q, "questions": qs}, indent=1), encoding="utf-8")
    print(f"{N_Q} questions from {len(pool)}; running example nq0298 in sample: "
          f"{any(q['qid'] == 'nq0298' for q in qs)}")


# ---------------------------------------------------------------- models

def load_causal(name_rev, dtype="bfloat16"):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name_rev[0], revision=name_rev[1])
    model = AutoModelForCausalLM.from_pretrained(name_rev[0], revision=name_rev[1], dtype=getattr(torch, dtype),
                                                 attn_implementation="sdpa").to("cuda").eval()
    return tok, model


def free(*objs):
    import torch
    for o in objs:
        del o
    gc.collect()
    torch.cuda.empty_cache()


def token_logprobs(model, ids: list, start: int, chunk: int = 512) -> list:
    """Natural-log probabilities of ids[start:] given everything before each, from one forward pass of the model's
    body. Only the positions that predict ids[start:] go through the output layer, in chunks of `chunk` positions,
    so that the float32 log-probabilities over the vocabulary never take more than about 0.3 GB."""
    import torch
    import torch.nn.functional as F
    out = []
    with torch.no_grad():
        x = torch.tensor([ids], device="cuda")
        h = model.model(x).last_hidden_state[0, start - 1:-1]
        tgt = x[0, start:]
        for a in range(0, h.shape[0], chunk):
            logits = model.lm_head(h[a:a + chunk]).float()
            out.append(-F.cross_entropy(logits, tgt[a:a + chunk], reduction="none"))
            del logits
        lp = torch.cat(out)
    return lp.tolist()


# ---------------------------------------------------------------- compressors

_SENT = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[A-Z0-9])")


def sentences(text: str) -> list:
    return [s for s in _SENT.split(text.strip()) if s]


def header(i: int, title: str) -> str:
    return f"Document [{i}](Title: {title}) "


def assemble(ctxs: list, chosen: set) -> str:
    """Selected sentences, in their original order, under their passages' headers renumbered 1..m."""
    lines, j = [], 0
    for pi, c in enumerate(ctxs):
        sents = [s for si, s in enumerate(sentences(c["text"])) if (pi, si) in chosen]
        if sents:
            j += 1
            lines.append(header(j, c["title"]) + " ".join(sents))
    return "\n".join(lines)


_COSTS: dict = {}


def costs(ctxs: list, tok):
    """Token cost of each sentence and of each passage's header line (cached per context list)."""
    key = id(ctxs)
    if key not in _COSTS:
        cost = {}
        for pi, c in enumerate(ctxs):
            for si, s in enumerate(sentences(c["text"])):
                cost[(pi, si)] = len(tok(" " + s, add_special_tokens=False)["input_ids"])
        hcost = {pi: len(tok(header(pi + 1, c["title"]) + "\n", add_special_tokens=False)["input_ids"])
                 for pi, c in enumerate(ctxs)}
        _COSTS[key] = (ctxs, cost, hcost)
    return _COSTS[key][1], _COSTS[key][2]


def select_sentences(ctxs: list, scores: dict, budget: int, tok) -> set:
    """Greedy by score: take each sentence, best first, if it still fits the token budget (counting a passage's
    header the first time one of its sentences is taken); skip those that do not fit and go on."""
    cost, hcost = costs(ctxs, tok)
    used, chosen, opened = 0, set(), set()
    for key in sorted(scores, key=lambda k: (-scores[k], k)):
        extra = cost[key] + (0 if key[0] in opened else hcost[key[0]])
        if used + extra <= budget:
            chosen.add(key)
            opened.add(key[0])
            used += extra
    return chosen


def keep_tokens(tok, ids: list, keep: list) -> str:
    return tok.decode([ids[i] for i in sorted(keep)], skip_special_tokens=True)


def top_indices(scores: list, m: int) -> list:
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:m]


def random_tokens(tok, ids: list, rho: float, seed: int, qid: str) -> str:
    rng = random.Random(f"{seed}:{qid}:{rho}:tok")
    m = round(rho * len(ids))
    return keep_tokens(tok, ids, rng.sample(range(len(ids)), m))


def random_sentences(tok, ctxs: list, budget: int, seed: int, qid: str) -> str:
    rng = random.Random(f"{seed}:{qid}:{budget}:sent")
    keys = [(pi, si) for pi, c in enumerate(ctxs) for si, _ in enumerate(sentences(c["text"]))]
    scores = {k: rng.random() for k in keys}
    return assemble(ctxs, select_sentences(ctxs, scores, budget, tok))


def compress_question(q, tok, lm, ce_tok, ce, sum_tok, sum_model, timings=None):
    """All deterministic compressions of one question's document block. Returns (contexts, stats)."""
    import torch
    docs = ragdata.format_docs(q["ctxs"])
    pre = tok(INSTRUCTION, add_special_tokens=False)["input_ids"]
    ids = tok(docs, add_special_tokens=False)["input_ids"]
    n = len(ids)
    ctx, st = {}, {"qid": q["qid"], "n": n}

    def tick():
        torch.cuda.synchronize()
        return time.perf_counter()

    # one-pass surprisal (Selective-Context / LLMLingua without iteration), in bits
    t0 = tick()
    s = [-v / LN2 for v in token_logprobs(lm, pre + ids, len(pre))]
    t1 = tick()
    st["bits_total"] = sum(s)
    for rho in RATIOS:
        m = round(rho * n)
        keep = top_indices(s, m)
        ctx[f"surprisal@{rho}"] = keep_tokens(tok, ids, keep)
        kept_bits = sum(s[i] for i in keep)
        st[f"bits_kept@{rho}"] = kept_bits
        st[f"m@{rho}"] = m
        rng = random.Random(f"1:{q['qid']}:{rho}:tok")
        rkeep = rng.sample(range(n), m)
        st[f"bits_kept_random1@{rho}"] = sum(s[i] for i in rkeep)
    t_onepass = t1 - t0

    # question-aware: conditional pointwise mutual information of each token with the question
    t2 = tick()
    qpre = tok(INSTRUCTION + f"Question: {q['question']}\n\n", add_special_tokens=False)["input_ids"]
    lq = token_logprobs(lm, qpre + ids, len(qpre))
    t3 = tick()
    pmi = [lq[i] / LN2 + s[i] for i in range(n)]  # log2 p(x|q,ctx) - log2 p(x|ctx)
    for rho in RATIOS:
        ctx[f"pmi@{rho}"] = keep_tokens(tok, ids, top_indices(pmi, round(rho * n)))
    t_pmi = (t3 - t2) + t_onepass  # the metric needs both passes

    # iterative (LLMLingua's ITPC): segments of SEGMENT tokens, each scored given the compressed earlier segments
    t_iter = {}
    for rho in RATIOS:
        t4 = tick()
        kept_ids = []
        for a in range(0, n, SEGMENT):
            seg = ids[a:a + SEGMENT]
            prefix = pre + kept_ids
            ss = [-v for v in token_logprobs(lm, prefix + seg, len(prefix))]
            k = top_indices(ss, round(rho * len(seg)))
            kept_ids += [seg[i] for i in sorted(k)]
        ctx[f"iterative@{rho}"] = tok.decode(kept_ids, skip_special_tokens=True)
        t_iter[rho] = tick() - t4

    # extractive: cross-encoder relevance of (question, title + sentence), greedy fill
    t5 = tick()
    pairs, keys = [], []
    for pi, c in enumerate(q["ctxs"]):
        for si, sent in enumerate(sentences(c["text"])):
            pairs.append((q["question"], f"{c['title']}: {sent}"))
            keys.append((pi, si))
    with torch.no_grad():
        enc = ce_tok([p[0] for p in pairs], [p[1] for p in pairs], padding=True, truncation=True,
                     max_length=256, return_tensors="pt").to("cuda")
        sc = ce(**enc).logits[:, 0].float().tolist()
    scores = dict(zip(keys, sc))
    t6 = tick()
    st["n_sentences"] = len(keys)
    gold_pi = q["gold_pos"]
    best = max(scores, key=lambda k: scores[k])
    st["ce_top_in_gold"] = best[0] == gold_pi
    for rho in RATIOS:
        ctx[f"extractive@{rho}"] = assemble(q["ctxs"], select_sentences(q["ctxs"], scores, round(rho * n), tok))
    t_ext = t6 - t5

    # abstractive: a small instruction model writes a query-focused summary (greedy, at most 64 new tokens)
    t7 = tick()
    msgs = [{"role": "user", "content": SUM_PROMPT.format(docs=docs, question=q["question"])}]
    x = sum_tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True)
    x = {k: v.to("cuda") for k, v in x.items()}
    with torch.no_grad():
        out = sum_model.generate(**x, max_new_tokens=64, do_sample=False, top_p=None, top_k=None,
                                 temperature=None, pad_token_id=sum_tok.eos_token_id)
    gen = out[0, x["input_ids"].shape[1]:]
    summary = sum_tok.decode(gen, skip_special_tokens=True).strip()
    t8 = tick()
    ctx["abstractive"] = summary
    st["abstractive_new_tokens"] = int(gen.shape[0])
    t_abs = t8 - t7

    if timings is not None:
        timings.append({"qid": q["qid"], "n": n, "onepass": t_onepass, "pmi": t_pmi, "extractive": t_ext,
                        "abstractive": t_abs, **{f"iterative@{r}": v for r, v in t_iter.items()}})
    return ctx, st


def load_compressors():
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    tok, lm = load_causal(M_LM)
    ce_tok = AutoTokenizer.from_pretrained(M_CE[0], revision=M_CE[1])
    ce = AutoModelForSequenceClassification.from_pretrained(M_CE[0], revision=M_CE[1]).to("cuda").eval()
    sum_tok, sum_model = load_causal(M_SUM)
    return tok, lm, ce_tok, ce, sum_tok, sum_model


def cmd_compress(args):
    qs = questions()
    out_ctx = CACHE / "contexts.jsonl.gz"
    out_st = DATA / "compress.jsonl.gz"
    done = {r["qid"] for r in read_jsonl_gz(out_st)}
    have = {r["qid"] for r in read_jsonl_gz(out_ctx)}
    todo = [q for q in qs if q["qid"] not in done or q["qid"] not in have]
    print(f"compress: {len(todo)} questions to do")
    while todo:
        with gpu(SLUG):
            models = load_compressors()
            t_start = time.time()
            while todo and time.time() - t_start < LOCK_MINUTES * 60:
                q = todo.pop(0)
                ctx, st = compress_question(q, *models)
                if q["qid"] not in have:
                    write_jsonl_gz(out_ctx, [{"qid": q["qid"], **ctx}])
                if q["qid"] not in done:
                    write_jsonl_gz(out_st, [st])
                import torch
                torch.cuda.empty_cache()
                print(f"  {q['qid']} n={st['n']}  left {len(todo)}  "
                      f"{torch.cuda.max_memory_allocated() / 2**30:.1f} GB peak", flush=True)
            free(*models)
            del models
        if todo:
            time.sleep(20)


# ---------------------------------------------------------------- reading

def reader_prompt(question: str, block: str | None) -> str:
    if block is None:
        return ragdata.closedbook_prompt(question)
    return ragdata.text_file("qa.prompt").format(question=question, search_results=block)


def conditions(qs: list, tok, ctxs: dict) -> list:
    """(key, qid, prompt text, answer survives in the block, block tokens) for every reading; key method|ratio|seed."""
    out = []
    for q in qs:
        qid, ques, ans = q["qid"], q["question"], q["answers"]
        docs = ragdata.format_docs(q["ctxs"])
        ids = tok(docs, add_special_tokens=False)["input_ids"]
        n = len(ids)
        c = ctxs[qid]

        def add(key, block):
            m = 0 if block is None else len(tok(block, add_special_tokens=False)["input_ids"])
            a = 0 if block is None else int(ragdata.has_answer(block, ans))
            out.append((key, qid, reader_prompt(ques, block), a, m))

        add("closedbook||", None)
        add("oracle||", ragdata.format_docs([q["gold"]]))
        add("full||", docs)
        add("abstractive||", c["abstractive"])
        for rho in RATIOS:
            for meth in ("surprisal", "iterative", "pmi", "extractive"):
                add(f"{meth}|{rho}|", c[f"{meth}@{rho}"])
            for sd in SEEDS_AT[rho]:
                add(f"random-tokens|{rho}|{sd}", random_tokens(tok, ids, rho, sd, qid))
                add(f"random-sentences|{rho}|{sd}", random_sentences(tok, q["ctxs"], round(rho * n), sd, qid))
    return out


SYSTEM = "Answer with a short phrase or a single sentence, with no explanation."


def chat_ids(tok, text: str) -> list:
    """The reader's input: the system prompt of assembling-the-context's runs (without it the reader writes
    paragraphs and Liu et al.'s scorer reads only the first line), then the prompt as the user turn."""
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    return tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True)["input_ids"]


def generate_batch(tok, model, batch_ids: list, max_new: int = 32) -> list:
    import torch
    L = max(len(x) for x in batch_ids)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    inp = torch.tensor([[pad] * (L - len(x)) + x for x in batch_ids], device="cuda")
    att = torch.tensor([[0] * (L - len(x)) + [1] * len(x) for x in batch_ids], device="cuda")
    from transformers import StoppingCriteria, StoppingCriteriaList

    class FirstLine(StoppingCriteria):
        """Stop a sequence once its response has a complete first line: only the first line is scored and
        recorded, so the rows are the same as without stopping, at a fraction of the decoding steps."""
        def __call__(self, input_ids, scores, **kw):
            done = [("\n" in tok.decode(row[L:], skip_special_tokens=True).strip()) for row in input_ids]
            return torch.tensor(done, device=input_ids.device)

    with torch.no_grad():
        out = model.generate(input_ids=inp, attention_mask=att, max_new_tokens=max_new, do_sample=False,
                             top_p=None, top_k=None, temperature=None, pad_token_id=pad,
                             stopping_criteria=StoppingCriteriaList([FirstLine()]))
    return [tok.decode(o[L:], skip_special_tokens=True) for o in out]


def cmd_read(args):
    from transformers import AutoTokenizer
    qs = questions()
    if args.limit:
        qs = qs[:args.limit]
    ctxs = {r["qid"]: r for r in read_jsonl_gz(CACHE / "contexts.jsonl.gz")}
    missing = [q["qid"] for q in qs if q["qid"] not in ctxs]
    if missing:
        raise SystemExit(f"compress first: {len(missing)} questions have no contexts")
    tok = AutoTokenizer.from_pretrained(M_READER[0], revision=M_READER[1])
    out = DATA / "reads.jsonl.gz"
    done = {(r["k"], r["q"]) for r in read_jsonl_gz(out)}
    t0 = time.time()
    allc = conditions(qs, tok, ctxs)
    import numpy as np
    todo = [(k, qid, np.asarray(chat_ids(tok, p), dtype=np.int32), a, m) for k, qid, p, a, m in allc
            if (k, qid) not in done]
    print(f"read: {len(allc)} readings, {len(todo)} to do (built in {time.time() - t0:.0f} s)", flush=True)
    del allc
    todo.sort(key=lambda r: len(r[2]))
    ans = {q["qid"]: q["answers"] for q in qs}
    TOK_BUDGET = args.tok_budget
    while todo:
        with gpu(SLUG):
            import torch
            _, model = load_causal(M_READER)
            t_start = time.time()
            while todo and time.time() - t_start < LOCK_MINUTES * 60:
                # todo is sorted by length, so a batch's last item is its longest
                bs = max(1, min(64, TOK_BUDGET // len(todo[0][2])))
                bs = max(1, min(bs, TOK_BUDGET // len(todo[min(bs, len(todo)) - 1][2])))
                batch = todo[:bs]
                resp = generate_batch(tok, model, [b[2].tolist() for b in batch])
                rows = [{"k": k, "q": qid, "n_in": len(x), "m": m, "a": a, "r": r.strip().split("\n")[0][:120],
                         "c": ragdata.score(r, ans[qid])} for (k, qid, x, a, m), r in zip(batch, resp)]
                write_jsonl_gz(out, rows)
                del todo[:len(batch)]
                if len(todo) % 2000 < len(batch):
                    print(f"  left {len(todo)}  ({time.time() - t_start:.0f} s in this block; batch {len(batch)} of"
                          f" {len(batch[-1][2])} tokens; {torch.cuda.max_memory_allocated() / 2**30:.1f} GB peak)",
                          flush=True)
            free(model)
            del model
        if todo:
            time.sleep(20)


# ---------------------------------------------------------------- timing

def cmd_timing(args):
    """Batch-size-1 wall-clock times on the first args.n questions: each compressor, and the reader's full
    generation (prefill and decoding) for the full context, each compressed context and closed-book."""
    import torch
    qs = questions()[:args.n]
    ctxs = {r["qid"]: r for r in read_jsonl_gz(CACHE / "contexts.jsonl.gz")}
    res = {"n_questions": len(qs), "gpu": None, "compressors": [], "reader": []}
    with gpu(SLUG):
        res["gpu"] = torch.cuda.get_device_name(0)
        res["torch"] = torch.__version__
        import transformers
        res["transformers"] = transformers.__version__
        models = load_compressors()
        print("timing: compressors", flush=True)
        compress_question(qs[0], *models)  # warm-up
        for q in qs:
            compress_question(q, *models, timings=res["compressors"])
        (DATA / "timing.partial.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print("timing: surprisal curve", flush=True)
        # the compressor LM's surprisal pass (forward and per-token log-probabilities) against length
        ltok, lm = models[0], models[1]
        base = ltok(ragdata.format_docs(qs[0]["ctxs"]), add_special_tokens=False)["input_ids"]
        res["surprisal_curve"] = []
        for L in (256, 512, 1024, 2048, 3072, 4096):
            x = (base * (L // len(base) + 1))[:L]
            ts = []
            for _ in range(5):
                torch.cuda.synchronize(); a = time.perf_counter()
                token_logprobs(lm, x, 1)
                torch.cuda.synchronize(); ts.append(time.perf_counter() - a)
            res["surprisal_curve"].append({"n": L, "seconds": sorted(ts)[2]})
        free(*models)
        del models, lm
        tok, model = load_causal(M_READER)
        conds = [("full", None)] + [(f"{m}@{r}", f"{m}@{r}") for m in ("surprisal", "iterative", "pmi", "extractive") for r in RATIOS] \
            + [("abstractive", "abstractive"), ("closedbook", "cb")]
        (DATA / "timing.partial.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print("timing: reader", flush=True)
        generate_batch(tok, model, [chat_ids(tok, reader_prompt(qs[0]["question"], "warm up"))])
        for q in qs:
            for name, key in conds:
                block = ragdata.format_docs(q["ctxs"]) if key is None else (None if key == "cb" else ctxs[q["qid"]][key])
                x = chat_ids(tok, reader_prompt(q["question"], block))
                inp = torch.tensor([x], device="cuda")
                torch.cuda.synchronize(); a = time.perf_counter()
                with torch.no_grad():
                    model(inp, logits_to_keep=1)
                torch.cuda.synchronize(); b = time.perf_counter()
                with torch.no_grad():
                    o = model.generate(input_ids=inp, attention_mask=torch.ones_like(inp), max_new_tokens=32,
                                       do_sample=False, top_p=None, top_k=None, temperature=None,
                                       pad_token_id=tok.eos_token_id)
                torch.cuda.synchronize(); c = time.perf_counter()
                res["reader"].append({"qid": q["qid"], "cond": name, "n_in": len(x), "prefill": b - a,
                                      "generate": c - b, "new_tokens": int(o.shape[1] - inp.shape[1])})
        # prefill time against length, on synthetic lengths (the first question's tokens repeated)
        base = chat_ids(tok, reader_prompt(qs[0]["question"], ragdata.format_docs(qs[0]["ctxs"])))
        print("timing: prefill curve", flush=True)
        res["prefill_curve"] = []
        for L in (64, 128, 256, 512, 1024, 2048, 3072, 4096):
            x = (base * (L // len(base) + 1))[:L]
            inp = torch.tensor([x], device="cuda")
            ts = []
            for _ in range(5):
                torch.cuda.synchronize(); a = time.perf_counter()
                with torch.no_grad():
                    model(inp, logits_to_keep=1)
                torch.cuda.synchronize(); ts.append(time.perf_counter() - a)
            res["prefill_curve"].append({"n": L, "seconds": sorted(ts)[2]})
        free(model)
        del model
    (DATA / "timing.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (DATA / "timing.partial.json").unlink(missing_ok=True)
    print("timing written")


def cmd_example(args):
    """The running example's compressed contexts (question nq0298, gold at position 10 as in assembling-the-context's
    opening), for display on the page."""
    by_qid = {r["qid"]: r for r in ragdata.examples()}
    ex = by_qid["nq0298"]
    q = {"qid": "nq0298", "question": ex["question"], "answers": ex["answers"], "gold_pos": 9,
         "ctxs": ragdata.with_gold_at(ex, 9), "gold": ex["ctxs"][0]}
    with gpu(SLUG):
        models = load_compressors()
        ctx, st = compress_question(q, *models)
        tok = models[0]
        # per-token surprisal of the gold passage's line, for the page's table
        docs = ragdata.format_docs(q["ctxs"])
        pre = tok(INSTRUCTION, add_special_tokens=False)["input_ids"]
        ids = tok(docs, add_special_tokens=False)["input_ids"]
        s = [-v / LN2 for v in token_logprobs(models[1], pre + ids, len(pre))]
        _, lq = None, token_logprobs(models[1], tok(INSTRUCTION + f"Question: {q['question']}\n\n",
                                                    add_special_tokens=False)["input_ids"] + ids,
                                     len(tok(INSTRUCTION + f"Question: {q['question']}\n\n",
                                             add_special_tokens=False)["input_ids"]))
        pieces = [tok.decode([t]) for t in ids]
        free(*models)
        del models
        _, reader = load_causal(M_READER)
        rtok = __import__("transformers").AutoTokenizer.from_pretrained(M_READER[0], revision=M_READER[1])
        answers = {}
        for key, block in [("closedbook", None), ("full", docs)] + [(k, v) for k, v in ctx.items()]:
            x = chat_ids(rtok, reader_prompt(q["question"], block))
            r = generate_batch(rtok, reader, [x])[0]
            answers[key] = {"n_in": len(x), "r": r.strip().split("\n")[0][:200], "c": ragdata.score(r, q["answers"])}
        free(reader)
        del reader
    out = {"qid": "nq0298", "question": q["question"], "answers": q["answers"], "gold_pos": 9, "stats": st,
           "contexts": ctx, "reads": answers,
           "tokens": [{"t": p, "bits": round(b, 3), "pmi_bits": round(lq[i] / LN2 + s[i], 3)}
                      for i, (p, b) in enumerate(zip(pieces, s))]}
    write_jsonl_gz(DATA / "example.jsonl.gz", [out], mode="wt")
    print(json.dumps(answers, indent=1))


def cmd_extras(args):
    """The example and the timing under one acquisition of the GPU lock (together well under 30 minutes)."""
    with gpu(SLUG):
        cmd_example(args)
        cmd_timing(args)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prep")
    sub.add_parser("compress")
    r = sub.add_parser("read")
    r.add_argument("--limit", type=int, default=0)
    r.add_argument("--tok-budget", type=int, default=32000)
    t = sub.add_parser("timing")
    t.add_argument("--n", type=int, default=50)
    sub.add_parser("example")
    e = sub.add_parser("extras")
    e.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    {"prep": cmd_prep, "compress": cmd_compress, "read": cmd_read, "timing": cmd_timing,
     "example": cmd_example, "extras": cmd_extras}[a.cmd](a)


if __name__ == "__main__":
    main()
