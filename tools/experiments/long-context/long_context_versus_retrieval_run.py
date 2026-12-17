"""GPU runs for the library article long-context-versus-retrieval (unit Long Context and Context Management).

Two experiments, both with small open instruction models from Hugging Face pinned by revision:

  accuracy  Liu et al.'s NQ-Open questions with their 20 passages each (tools/experiments/rag/ragdata.py). A
            collection is the union of the 20-passage sets of m questions, m in SIZES (20 to 160 passages). Each of
            the m questions is answered five ways over its collection:
              lc        the whole collection in the window, in a random order (the prefix is computed once per
                        collection and reused for its m questions, as a prompt cache would)
              bm25      BM25's top K passages from the collection, most relevant first
              dense     a dense retriever's top K, most relevant first
              route     the dense top K with Li et al.'s instruction to write "unanswerable" when the passages do
                        not answer; Self-Route takes this answer unless it says unanswerable, else the lc answer
              (once per question) closed-book and oracle (the gold passage alone)
            A run draws NQ questions (seed SEED + run) and uses them at every size. RUNS runs.
  timing    prefill time for n tokens from scratch; time to process a short question after a cached prefix of n
            tokens; time per generated token after n cached tokens. 30 repetitions per length, lengths in random
            order within each repetition.

Raw outputs (gzip JSONL) go to data/long-context-versus-retrieval/. Runs append and resume: a run already in the
file is skipped. Every block that puts a model on the GPU holds the shared lock (gpulock.py) and stops starting new
work after BLOCK_SECONDS so other writers can use the GPU; rerun the command to continue.

    python long_context_versus_retrieval_run.py accuracy --model qwen2.5-3b
    python long_context_versus_retrieval_run.py timing --model qwen2.5-3b
    python long_context_versus_retrieval_run.py tokens          # token counts only, no GPU

Run with the CUDA environment (C:/Users/mdelb/venvs/long-context/Scripts/python.exe).
"""
import argparse
import contextlib
import os
import gc
import gzip
import hashlib
import json
import math
import platform
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'rag'))
import ragdata  # noqa: E402
from gpulock import gpu  # noqa: E402

SLUG = 'long-context-versus-retrieval'
DEV = os.environ.get('LCVR_DEVICE', 'cuda')  # 'cpu' only for testing the code with a tiny model
DATA = HERE / 'data' / SLUG
MODELS = {
    'qwen2.5-1.5b': ('Qwen/Qwen2.5-1.5B-Instruct', '989aa7980e4cf806f80c7fef2b1adb7bc71aa306'),
    'qwen2.5-3b': ('Qwen/Qwen2.5-3B-Instruct', 'aa8e72537993ba99e69dfaafa59ed015b17504d1'),
    'test-0.5b': ('Qwen/Qwen2.5-0.5B-Instruct', '7ae557604adf67be50417f59c2c2f167def9a775'),  # code test only, never reported
}
EMBEDDER = ('BAAI/bge-small-en-v1.5', '5c38ec7c405ec4b44b94cc5a9bb96e735b38267a')
BGE_QUERY = 'Represent this sentence for searching relevant passages: '
SEED = 20261216
RUNS = 30
NQ = 40
SIZES = (1, 2, 4, 8)
if DEV != 'cuda':  # code test only
    NQ, SIZES = 4, (1, 2)
K = 5
MAX_NEW = 32
BATCH = 16
BLOCK_SECONDS = 25 * 60
SYSTEM = 'Answer with a short phrase or a single sentence, with no explanation.'
ROUTE_SENTENCE = ' If the question cannot be answered based on the provided search results, write "unanswerable".'
TIMING_LENGTHS = (512, 1024, 2048, 4096, 8192, 12288, 16384, 20480, 24576, 28672, 32000)
TIMING_REPS = 30
SUFFIX_TOKENS = 32
DECODE_TOKENS = 16


# ---------------------------------------------------------------- data, collections, retrieval (CPU)

def pool():
    return ragdata.clean_examples()


def pid_of(ex, j):
    c = ex['ctxs'][j]
    return f"gold:{ex['qid']}" if c['isgold'] else f"w:{c['id']}"


def passages():
    """pid -> {'title', 'text'} for every passage of the clean pool."""
    out = {}
    for ex in pool():
        for j, c in enumerate(ex['ctxs']):
            out.setdefault(pid_of(ex, j), {'title': c['title'], 'text': c['text']})
    return out


def plan(run):
    """The NQ questions of a run (indices into the pool) and, for each size m, its collections: a list of
    (question indices, passage ids in reading order)."""
    rng = random.Random(SEED + run)
    P = pool()
    qs = rng.sample(range(len(P)), NQ)
    out = {}
    for m in SIZES:
        colls = []
        for g0 in range(0, NQ, m):
            group = qs[g0:g0 + m]
            ids = sorted({pid_of(P[qi], j) for qi in group for j in range(20)})
            rng.shuffle(ids)
            colls.append((group, ids))
        out[m] = colls
    return qs, out


def bm25_rank(query, ids, PS, k1=1.2, b=0.75):
    """BM25 over the collection alone (its own idf and average length), Lucene's idf, the course's k1 and b;
    ties broken by position in the collection."""
    docs = [ragdata.tokens(PS[i]['title'] + ' ' + PS[i]['text']) for i in ids]
    N = len(docs)
    avg = sum(len(d) for d in docs) / N
    df = {}
    tfs = []
    for d in docs:
        tf = {}
        for t in d:
            tf[t] = tf.get(t, 0) + 1
        tfs.append(tf)
        for t in tf:
            df[t] = df.get(t, 0) + 1
    qt = ragdata.tokens(query)
    scores = []
    for j, (d, tf) in enumerate(zip(docs, tfs)):
        s = 0.0
        for t in qt:
            if t in tf:
                idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / avg))
        scores.append((-s, j))
    return [ids[j] for _, j in sorted(scores)]


def doc_text(p):
    return p['title'] + '. ' + p['text']


# ---------------------------------------------------------------- prompts

def qa_template():
    return ragdata.text_file('qa.prompt')


def route_template():
    t = qa_template()
    anchor = '(some of which might be irrelevant).'
    assert t.count(anchor) == 1
    return t.replace(anchor, anchor + ROUTE_SENTENCE)


def fill(template, question, ctxs):
    return template.format(question=question, search_results=ragdata.format_docs(ctxs))


def chat(tok, user):
    return tok.apply_chat_template([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}],
                                   tokenize=False, add_generation_prompt=True)


def split_lc(tok, question, ctxs):
    """The LC prompt as (prefix, suffix) strings: the prefix (system, instruction, documents) is shared by every
    question asked of the collection; the suffix is the question and the start of the answer."""
    full = chat(tok, fill(qa_template(), question, ctxs))
    marker = '\n\nQuestion: ' + question
    i = full.rindex(marker)
    return full[:i], full[i:]


def ids_of(tok, s):
    return tok(s, add_special_tokens=False)['input_ids']


# ---------------------------------------------------------------- model

def fused_attention_for_gqa():
    """Make transformers repeat the key and value heads before calling SDPA. With grouped-query attention it
    otherwise passes enable_gqa=True, and with torch 2.11 on this GPU neither fused kernel accepts that, so SDPA falls
    back to the math kernel, which materializes the n-by-n score matrix (about 20 GB at 25,000 tokens for the 3B
    model) and runs out of GPU memory into shared system memory. Repeating the heads is the same computation."""
    import transformers.integrations.sdpa_attention as sa
    if not hasattr(sa, '_original_use_gqa_in_sdpa'):
        sa._original_use_gqa_in_sdpa = sa.use_gqa_in_sdpa
    sa.use_gqa_in_sdpa = lambda *args, **kwargs: False


def check_fused_attention(model):
    """The patch changes the kernel, not the result: compare next-token logits on 1,024 tokens with and without it."""
    import torch
    import transformers.integrations.sdpa_attention as sa
    x = torch.arange(1000, 2024, device=DEV)[None]
    with torch.no_grad():
        a = model(input_ids=x, logits_to_keep=1).logits.float()
        patched = sa.use_gqa_in_sdpa
        sa.use_gqa_in_sdpa = sa._original_use_gqa_in_sdpa
        b = model(input_ids=x, logits_to_keep=1).logits.float()
        sa.use_gqa_in_sdpa = patched
    diff = (a - b).abs().max().item()
    same = bool((a.argmax(-1) == b.argmax(-1)).all())
    print(f'fused-attention check: max |logit difference| {diff:.4f}, same argmax {same}', flush=True)
    assert same
    return diff


def load(name):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    fused_attention_for_gqa()
    repo, rev = MODELS[name]
    tok = AutoTokenizer.from_pretrained(repo, revision=rev)
    tok.padding_side = 'left'
    model = AutoModelForCausalLM.from_pretrained(repo, revision=rev, dtype=torch.bfloat16,
                                                 attn_implementation='sdpa').to(DEV).eval()
    return tok, model


def gen_config(tok):
    from transformers import GenerationConfig
    eos = sorted({tok.convert_tokens_to_ids('<|im_end|>'), tok.convert_tokens_to_ids('<|endoftext|>')})
    return GenerationConfig(do_sample=False, max_new_tokens=MAX_NEW, repetition_penalty=1.0, eos_token_id=eos,
                            pad_token_id=tok.convert_tokens_to_ids('<|endoftext|>'), temperature=None, top_p=None,
                            top_k=None)


def generate_batch(tok, model, cfg, prompts):
    """Greedy answers for chat-formatted prompts, in batches sorted by length; returns {prompt: (answer, n_in)}."""
    import torch
    out = {}
    order = sorted(set(prompts), key=lambda s: len(s))
    for i in range(0, len(order), BATCH):
        chunk = order[i:i + BATCH]
        enc = tok(chunk, return_tensors='pt', padding=True, add_special_tokens=False).to(DEV)
        with torch.no_grad():
            g = model.generate(**enc, generation_config=cfg)
        new = g[:, enc['input_ids'].shape[1]:]
        for s, row, mask in zip(chunk, new, enc['attention_mask']):
            out[s] = (tok.decode(row, skip_special_tokens=True), int(mask.sum()))
    return out


def lc_answers(tok, model, cfg, prefix, suffixes):
    """Prefill the shared prefix once, then answer each suffix greedily from the cached prefix, cropping the
    cache back after each. Returns ([answers], prefix tokens, [suffix tokens], prefill seconds)."""
    import torch
    from transformers import DynamicCache
    pids = ids_of(tok, prefix)
    free()  # return cached blocks first: on Windows an over-full GPU pages into system memory instead of failing
    cache = DynamicCache()
    sync()
    t0 = time.perf_counter()
    with torch.no_grad():
        model(input_ids=torch.tensor([pids], device=DEV), past_key_values=cache, use_cache=True,
              logits_to_keep=1)
    sync()
    t_prefill = time.perf_counter() - t0
    answers, slens = [], []
    for suf in suffixes:
        sids = ids_of(tok, suf)
        x = torch.tensor([pids + sids], device=DEV)
        with torch.no_grad():
            g = model.generate(input_ids=x, attention_mask=torch.ones_like(x), past_key_values=cache,
                               generation_config=cfg)
        answers.append(tok.decode(g[0, x.shape[1]:], skip_special_tokens=True))
        slens.append(len(sids))
        cache.crop(-(cache.get_seq_length() - len(pids)))  # transformers 5: a negative count to remove
        assert cache.get_seq_length() == len(pids)
    del cache
    return answers, len(pids), slens, t_prefill


def sync():
    import torch
    if DEV == 'cuda':
        torch.cuda.synchronize()


def lock(who):
    return gpu(who) if DEV == 'cuda' else contextlib.nullcontext()


def free(*objs):
    import torch
    for o in objs:
        del o
    gc.collect()
    if DEV == 'cuda':
        torch.cuda.empty_cache()


# ---------------------------------------------------------------- files

def jsonl_read(path):
    if not path.exists():
        return []
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def jsonl_append(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, 'at', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n')


def environment():
    import torch
    import transformers
    return {'python': platform.python_version(), 'torch': torch.__version__, 'transformers': transformers.__version__,
            'gpu': torch.cuda.get_device_name(0) if DEV == 'cuda' else 'cpu', 'cuda': torch.version.cuda}


# ---------------------------------------------------------------- embeddings (dense retriever)

def embed_all(pids, PS):
    """Unit-normalized bge-small embeddings of every passage in pids (CPU arrays)."""
    import torch
    from sentence_transformers import SentenceTransformer
    repo, rev = EMBEDDER
    enc = SentenceTransformer(repo, revision=rev, device=DEV)
    ids = sorted(pids)
    vecs = enc.encode([doc_text(PS[i]) for i in ids], batch_size=128, normalize_embeddings=True,
                      convert_to_numpy=True, show_progress_bar=False)
    qtexts = sorted(q_by_id())
    qv = enc.encode([BGE_QUERY + q_by_id()[q]['question'] for q in qtexts], batch_size=128,
                    normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    del enc
    gc.collect()
    if DEV == 'cuda':
        torch.cuda.empty_cache()
    return dict(zip(ids, vecs)), dict(zip(qtexts, qv))


_qid = {}


def q_by_id():
    if not _qid:
        for ex in pool():
            _qid[ex['qid']] = ex
    return _qid


def dense_rank(qvec, ids, pvec):
    import numpy as np
    M = np.stack([pvec[i] for i in ids])
    s = M @ qvec
    order = sorted(range(len(ids)), key=lambda j: (-float(s[j]), j))
    return [ids[j] for j in order]


# ---------------------------------------------------------------- accuracy experiment

def accuracy(model_name, max_runs=None):
    import numpy as np  # noqa: F401
    import torch
    P = pool()
    PS = passages()
    out_dir = DATA if DEV == 'cuda' else Path(os.environ['LCVR_TEST_DIR'])
    runs_path = out_dir / f'runs-{model_name}.jsonl.gz'
    perq_path = out_dir / f'perq-{model_name}.jsonl.gz'
    done = {r['run'] for r in jsonl_read(runs_path)}
    todo = [r for r in range(RUNS) if r not in done][:max_runs]
    if not todo:
        print('accuracy: all runs done for', model_name)
        return
    plans = {r: plan(r) for r in todo}
    need_q = sorted({qi for r in todo for qi in plans[r][0]})
    perq_done = {r['qid'] for r in jsonl_read(perq_path)}
    with lock(SLUG):
        t_start = time.time()
        pvec, qvec = embed_all({pid_of(P[qi], j) for qi in need_q for j in range(20)}, PS)
        tok, model = load(model_name)
        cfg = gen_config(tok)
        env = environment()
        env['fused_check_max_logit_diff'] = check_fused_attention(model)
        # closed-book and oracle, once per question
        new_q = [qi for qi in need_q if P[qi]['qid'] not in perq_done]
        if new_q:
            cb = {qi: chat(tok, ragdata.closedbook_prompt(P[qi]['question'])) for qi in new_q}
            orc = {qi: chat(tok, fill(qa_template(), P[qi]['question'], [P[qi]['ctxs'][0]])) for qi in new_q}
            ans = generate_batch(tok, model, cfg, list(cb.values()) + list(orc.values()))
            rows = []
            for qi in new_q:
                a_cb, n_cb = ans[cb[qi]]
                a_or, n_or = ans[orc[qi]]
                golds = P[qi]['answers']
                rows.append({'qid': P[qi]['qid'], 'model': model_name, 'closed': a_cb, 'closed_ok': ragdata.score(a_cb, golds),
                             'closed_tokens': n_cb, 'oracle': a_or, 'oracle_ok': ragdata.score(a_or, golds),
                             'oracle_tokens': n_or})
            jsonl_append(perq_path, rows)
            print(f'per-question: {len(rows)} questions', flush=True)
        for r in todo:
            if time.time() - t_start > BLOCK_SECONDS:
                print('block time used; rerun to continue', flush=True)
                break
            t_run = time.time()
            qs, colls = plans[r]
            recs = []
            rag_prompts = []
            for m in SIZES:
                for group, ids in colls[m]:
                    for qi in group:
                        ex = P[qi]
                        q = ex['question']
                        top_b = bm25_rank(q, ids, PS)[:K]
                        top_d = dense_rank(qvec[ex['qid']], ids, pvec)[:K]
                        ctx_b = [PS[i] for i in top_b]
                        ctx_d = [PS[i] for i in top_d]
                        rec = {'run': r, 'm': m, 'qid': ex['qid'], 'model': model_name, 'n_passages': len(ids),
                               'gold_pos': ids.index(f"gold:{ex['qid']}"),
                               'bm25_ids': top_b, 'dense_ids': top_d,
                               '_p_bm25': chat(tok, fill(qa_template(), q, ctx_b)),
                               '_p_dense': chat(tok, fill(qa_template(), q, ctx_d)),
                               '_p_route': chat(tok, fill(route_template(), q, ctx_d))}
                        rag_prompts += [rec['_p_bm25'], rec['_p_dense'], rec['_p_route']]
                        recs.append(rec)
            ans = generate_batch(tok, model, cfg, rag_prompts)
            by_key = {(rec['m'], rec['qid']): rec for rec in recs}
            for m in SIZES:
                for group, ids in colls[m]:
                    qtexts = [P[qi]['question'] for qi in group]
                    pre, sufs = None, []
                    for q in qtexts:
                        p_, s_ = split_lc(tok, q, [PS[i] for i in ids])
                        assert pre is None or p_ == pre
                        pre = p_
                        sufs.append(s_)
                    a_lc, plen, slens, t_pre = lc_answers(tok, model, cfg, pre, sufs)
                    for qi, a, sl in zip(group, a_lc, slens):
                        rec = by_key[(m, P[qi]['qid'])]
                        rec.update({'lc': a, 'lc_prefix_tokens': plen, 'lc_suffix_tokens': sl,
                                    'lc_prefill_seconds': t_pre, 'collection_questions': len(group)})
            for rec in recs:
                golds = q_by_id()[rec['qid']]['answers']
                for c in ('bm25', 'dense', 'route'):
                    a, n = ans[rec.pop('_p_' + c)]
                    rec[c] = a
                    rec[c + '_tokens'] = n
                    rec[c + '_ok'] = ragdata.score(a, golds)
                rec['lc_ok'] = ragdata.score(rec['lc'], golds)
                rec['bm25_hit'] = f"gold:{rec['qid']}" in rec['bm25_ids']
                rec['dense_hit'] = f"gold:{rec['qid']}" in rec['dense_ids']
                rec['route_declined'] = 'unanswerable' in rec['route'].lower()
                rec['env'] = env
            jsonl_append(runs_path, recs)
            peak = torch.cuda.max_memory_allocated() / 2**30 if DEV == 'cuda' else 0.0
            print(f'run {r}: {len(recs)} records, {time.time() - t_run:.0f} s, peak {peak:.1f} GiB', flush=True)
            if DEV == 'cuda':
                torch.cuda.reset_peak_memory_stats()
        free(model)
    print('accuracy block done', flush=True)


# ---------------------------------------------------------------- timing experiment

def timing_tokens(tok):
    """A deterministic stream of real text: the passages of the pool in qid order, as LC prompts format them."""
    P = pool()
    text = ragdata.format_docs([c for ex in P[:400] for c in ex['ctxs']])
    ids = ids_of(tok, text)
    assert len(ids) > max(TIMING_LENGTHS) + SUFFIX_TOKENS
    return ids


def timing(model_name):
    import torch
    from transformers import DynamicCache
    path = DATA / f'timing-{model_name}.jsonl.gz'
    done = {r['rep'] for r in jsonl_read(path)}
    todo = [r for r in range(TIMING_REPS) if r not in done]
    if not todo:
        print('timing: done for', model_name)
        return
    with lock(SLUG):
        t_start = time.time()
        tok, model = load(model_name)
        env = environment()
        ids = timing_tokens(tok)
        # warm-up (kernels, allocator), not recorded
        for n in (1024, 8192, 32000):
            with torch.no_grad():
                model(input_ids=torch.tensor([ids[:n]], device=DEV), use_cache=True, logits_to_keep=1)
        sync()
        for rep in todo:
            if time.time() - t_start > BLOCK_SECONDS:
                print('block time used; rerun to continue', flush=True)
                break
            rng = random.Random(SEED * 7 + rep)
            lengths = list(TIMING_LENGTHS)
            rng.shuffle(lengths)
            rows = []
            for n in lengths:
                x = torch.tensor([ids[:n]], device=DEV)
                cache = DynamicCache()
                torch.cuda.reset_peak_memory_stats()
                sync()
                t0 = time.perf_counter()
                with torch.no_grad():
                    out = model(input_ids=x, past_key_values=cache, use_cache=True, logits_to_keep=1)
                sync()
                t_prefill = time.perf_counter() - t0
                peak = torch.cuda.max_memory_allocated()
                # a question of SUFFIX_TOKENS tokens after the cached prefix
                s = torch.tensor([ids[n:n + SUFFIX_TOKENS]], device=DEV)
                sync()
                t0 = time.perf_counter()
                with torch.no_grad():
                    out = model(input_ids=s, past_key_values=cache, use_cache=True, logits_to_keep=1)
                sync()
                t_suffix = time.perf_counter() - t0
                # DECODE_TOKENS single-token steps (greedy) after n + SUFFIX_TOKENS cached tokens
                nxt = out.logits[:, -1:].argmax(-1)
                sync()
                t0 = time.perf_counter()
                with torch.no_grad():
                    for _ in range(DECODE_TOKENS):
                        out = model(input_ids=nxt, past_key_values=cache, use_cache=True)
                        nxt = out.logits[:, -1:].argmax(-1)
                sync()
                t_decode = (time.perf_counter() - t0) / DECODE_TOKENS
                rows.append({'rep': rep, 'n': n, 'model': model_name, 'prefill_s': t_prefill, 'suffix_s': t_suffix,
                             'decode_s_per_token': t_decode, 'peak_bytes': peak, 'env': env})
                del cache, out, x, s
                free()
            jsonl_append(path, rows)
            print(f'timing rep {rep} done', flush=True)
        free(model)
    print('timing block done', flush=True)


# ---------------------------------------------------------------- token counts (no GPU)

def tokens_only(model_name):
    from transformers import AutoTokenizer
    repo, rev = MODELS[model_name]
    tok = AutoTokenizer.from_pretrained(repo, revision=rev)
    P = pool()
    PS = passages()
    for r in range(2):
        qs, colls = plan(r)
        for m in SIZES:
            lens = []
            for group, ids in colls[m]:
                pre, suf = split_lc(tok, P[group[0]]['question'], [PS[i] for i in ids])
                lens.append(len(ids_of(tok, pre)) + len(ids_of(tok, suf)))
            print(f'run {r} m={m}: LC prompt tokens min {min(lens)} max {max(lens)}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['accuracy', 'timing', 'tokens'])
    ap.add_argument('--model', default='qwen2.5-3b', choices=sorted(MODELS))
    ap.add_argument('--max-runs', type=int, default=None)
    a = ap.parse_args()
    if a.what == 'accuracy':
        accuracy(a.model, a.max_runs)
    else:
        {'timing': timing, 'tokens': tokens_only}[a.what](a.model)
