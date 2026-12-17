"""The GPU run for measuring-long-context-use: three Qwen2.5 instruction models on seven seeded tasks at six lengths.

    C:/Users/mdelb/venvs/long-context/Scripts/python.exe measuring_long_context_use_run.py --model 0.5b --seeds 1-30

For each seed s in 1..30, length L in LENGTHS and task t, PER examples are built by measuring_long_context_use_tasks
(seeded by (s, t, L, index)) and answered greedily. Every answer is appended to
data/measuring-long-context-use/runs-<model>.jsonl.gz (gzip members appended per chunk; the run resumes by skipping
recorded keys). Each block that holds the GPU lasts at most CHUNK_MINUTES, then the lock is released for others.
"""
import argparse
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import measuring_long_context_use_tasks as T  # noqa: E402
from gpulock import gpu  # noqa: E402

SLUG = 'measuring-long-context-use'
DATA = HERE / 'data' / SLUG
MODELS = {
    '0.5b': ('Qwen/Qwen2.5-0.5B-Instruct', '7ae557604adf67be50417f59c2c2f167def9a775'),
    '1.5b': ('Qwen/Qwen2.5-1.5B-Instruct', '989aa7980e4cf806f80c7fef2b1adb7bc71aa306'),
    '3b': ('Qwen/Qwen2.5-3B-Instruct', 'aa8e72537993ba99e69dfaafa59ed015b17504d1'),
}
LENGTHS = [1000, 2000, 4000, 8000, 16000, 32000]
RUN_TASKS = T.TASKS + ['qa_closed']
PER = 1
CHUNK_MINUTES = 25
CHUNK_EXAMPLES = 480       # examples built ahead of each GPU block (about 25 minutes of work at most)
TOKENS_PER_BATCH = 24000


def parse_seeds(text):
    a, _, b = text.partition('-')
    return list(range(int(a), int(b or a) + 1))


def recorded(path):
    done = set()
    if path.exists():
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                done.add((r['seed'], r['task'], r['length'], r['index']))
    return done


def haystack_digest():
    h = hashlib.sha256()
    for p in sorted(T.PG_DIR.glob('*.txt')):
        h.update(p.read_bytes())
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True, choices=MODELS)
    ap.add_argument('--seeds', default='1-30')
    ap.add_argument('--lengths', default=','.join(map(str, LENGTHS)))
    ap.add_argument('--tasks', default=','.join(RUN_TASKS))
    ap.add_argument('--chunk-minutes', type=float, default=CHUNK_MINUTES)
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    name, rev = MODELS[args.model]
    tok = AutoTokenizer.from_pretrained(name, revision=rev)
    tok.padding_side = 'left'
    builder = T.Builder(tok)
    DATA.mkdir(parents=True, exist_ok=True)
    out = DATA / f'runs-{args.model}.jsonl.gz'
    seeds = parse_seeds(args.seeds)
    lengths = [int(x) for x in args.lengths.split(',')]
    tasks = args.tasks.split(',')
    hay = haystack_digest()

    # order: blocks of 10 seeds; within a block by length, then task, then seed (a GPU group = one task and length)
    blocks = [seeds[i:i + 10] for i in range(0, len(seeds), 10)]
    todo_keys = [(s, t, L, i) for blk in blocks for L in lengths for t in tasks for s in blk for i in range(T_PER(t))]
    done = recorded(out)
    todo_keys = [k for k in todo_keys if k not in done]
    print(f'{args.model}: {len(todo_keys)} examples to run, {len(done)} recorded', flush=True)

    while todo_keys:
        # build the next chunk's prompts before taking the GPU (tokenizing 32k prompts takes about a second each)
        pending = []
        for k in todo_keys[:CHUNK_EXAMPLES]:
            ex = T.build(k[1], builder, k[0], k[2], k[3])
            ex['key'] = k
            pending.append(ex)
        with gpu(SLUG):
            t_block = time.time()
            model = AutoModelForCausalLM.from_pretrained(name, revision=rev, dtype=torch.bfloat16,
                                                         attn_implementation='sdpa').to('cuda').eval()
            try:
                while pending and time.time() - t_block < args.chunk_minutes * 60:
                    # one group: the pending examples of the first pending (task, length), at most 10
                    t0, L0 = pending[0]['key'][1], pending[0]['key'][2]
                    exs = [e for e in pending if e['key'][1] == t0 and e['key'][2] == L0][:10]
                    block = [e['key'] for e in exs]
                    s0 = block[0][0]
                    rows = run_group(model, tok, exs, t0, L0)
                    with gzip.open(out, 'at', encoding='utf-8') as f:
                        for r in rows:
                            r.update(model=name, revision=rev, haystack_sha256=hay)
                            f.write(json.dumps(r) + '\n')
                    bset = set(block)
                    todo_keys = [k for k in todo_keys if k not in bset]
                    pending = [e for e in pending if e['key'] not in bset]
                    print(f'  {t0} L={L0} seeds {s0}-{block[-1][0]}: mean score '
                          f'{sum(r["score"] for r in rows) / len(rows):.3f}; {len(todo_keys)} left', flush=True)
            finally:
                del model
                torch.cuda.empty_cache()
                with open(DATA / 'gpu-time.jsonl', 'a', encoding='utf-8') as f:
                    f.write(json.dumps({'model': args.model, 'start': time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(t_block)),
                                        'seconds': round(time.time() - t_block, 1)}) + '\n')
        if todo_keys:
            time.sleep(30)   # let a waiting writer take the lock (it polls every 5 s)


def T_PER(task):
    return PER


def run_group(model, tok, exs, task, length):
    import torch
    from torch.nn.attention import SDPBackend, sdpa_kernel
    rows = []
    bs = max(1, min(16, TOKENS_PER_BATCH // length))
    for b in range(0, len(exs), bs):
        batch = exs[b:b + bs]
        enc = tok([e['prompt'] for e in batch], return_tensors='pt', padding=True, add_special_tokens=False)
        enc = {k: v.to('cuda') for k, v in enc.items()}
        t0 = time.time()
        # This Windows build of torch has no flash kernel and the default dispatch sends grouped-query attention to the
        # math kernel, which materializes the L x L scores (out of memory at 16k). cuDNN and memory-efficient kernels
        # compute the same attention without that matrix.
        with torch.no_grad(), sdpa_kernel([SDPBackend.CUDNN_ATTENTION, SDPBackend.EFFICIENT_ATTENTION]):
            gen = model.generate(**enc, max_new_tokens=T.MAX_NEW[task], do_sample=False, temperature=None,
                                 top_p=None, top_k=None, pad_token_id=tok.pad_token_id)
        dt = time.time() - t0
        new = gen[:, enc['input_ids'].shape[1]:]
        for e, ids, m in zip(batch, new, enc['attention_mask']):
            text = tok.decode(ids, skip_special_tokens=True)
            s, t_, L, i = e['key']
            row = {'seed': s, 'task': t_, 'length': L, 'index': i, 'n_tokens': int(m.sum()),
                   'answers': e['answers'], 'output': text, 'score': T.score(text, e['answers'], e['scoring']),
                   'meta': e['meta'], 'seconds_batch': round(dt, 3), 'batch_size': len(batch),
                   'max_new': T.MAX_NEW[t_], 'n_out': int((ids != tok.pad_token_id).sum()),
                   'stopped': bool((ids == tok.convert_tokens_to_ids('<|im_end|>')).any())}
            if t_ in ('niah', 'mk_niah'):
                row['strict'] = T.strict_first_number(text, e['answers'][0])
            rows.append(row)
    return rows


if __name__ == '__main__':
    main()
