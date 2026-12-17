"""Model runs for the library article compacting-conversation-history (unit Long Context and Context Management).

Needs the long-context CUDA environment (PyTorch, transformers); run from this directory so that gpulock.py and
compacting_conversation_history_convos.py import. The analysis, with every number the page shows, is in
compacting-conversation-history.py, which reads only the files this script writes (standard library).

    python compacting_conversation_history_run.py tokens q4           # message token counts (CPU, seconds)
    python compacting_conversation_history_run.py compact q4 generic  # compaction runs, one GPU block
    python compacting_conversation_history_run.py compact q4 facts
    python compacting_conversation_history_run.py qa q4               # questions on every memory, one GPU block
    python compacting_conversation_history_run.py all q15 generic,facts,qa   # the phases in one GPU block

Models (Hugging Face, pinned by revision; both Apache-2.0):
    q15  Qwen/Qwen2.5-1.5B-Instruct    989aa7980e4cf806f80c7fef2b1adb7bc71aa306
    q4   Qwen/Qwen3-4B-Instruct-2507   cdbee75f17c01a7cc42f958dc650907174af0554
bfloat16 on one GPU, greedy decoding, the model's own chat template.

What it does
------------
Conversations: seeds 0..29 of compacting_conversation_history_convos.make_conversation (240 messages, 16 planted
facts). The memory a model reads is a summary (possibly empty) plus messages kept word for word. Its size is counted
in the model's own tokens: the summary's tokens plus, for each kept message, the tokens of "User: <text>" or
"Assistant: <text>". The budget is W = 1,024 tokens. After each exchange (a user message and its reply) is
appended, if the memory exceeds W it is compacted:

- recursive ("summary only"): the model writes a new summary from the old summary and every kept message; no message
  is kept.
- recent ("summary + recent"): the same, but the last K = 6 messages (three exchanges) stay word for word and are not
  summarized.

Two summarization prompts: "generic" asks for a summary that lets the assistant continue the conversation; "facts"
adds an instruction to keep every specific detail the user gave, exactly, with only the latest value of anything
changed. A summary is generated with at most 320 new tokens. Every compaction is recorded: when it happened, which
messages it absorbed, the summary text and its token count.

Questions ("qa"): after the last exchange each fact is asked once, separately, with the final memory of each method:
the four summary methods (2 strategies x 2 prompts), truncation (the most recent whole exchanges that fit in W, no
summary) and the full conversation (no budget; about 6,000 tokens, within both models' windows). At most 32 new
tokens. Scoring is in the analysis script (the value, normalized, occurs in the answer).

Outputs (data/compacting-conversation-history/, gzip JSON lines):
    tokens-<model>.json.gz                    per seed, the token count of each message line
    compact-<model>-<prompt>.jsonl.gz         one record per compaction
    qa-<model>.jsonl.gz                       one record per (seed, method, fact)
"""
import gc
import gzip
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compacting_conversation_history_convos as cv  # noqa: E402

DATA = HERE / 'data' / 'compacting-conversation-history'
OUT = DATA                # trial runs write elsewhere
MODELS = {
    'q15': ('Qwen/Qwen2.5-1.5B-Instruct', '989aa7980e4cf806f80c7fef2b1adb7bc71aa306'),
    'q4': ('Qwen/Qwen3-4B-Instruct-2507', 'cdbee75f17c01a7cc42f958dc650907174af0554'),
}
SEEDS = list(range(30))
W = 1024
K_RECENT = 6
MAX_SUMMARY_NEW = 320
MAX_ANSWER_NEW = 32
STRATEGIES = ('recursive', 'recent')
PROMPTS = ('generic', 'facts')

SUMMARY_HEAD = ("You are keeping a running summary of a long conversation between a user and an assistant, so that "
                "the assistant can continue the conversation later without the full transcript. Below are the "
                "previous summary and the conversation since then. Write an updated summary that replaces both. "
                "Keep it under 120 words.")
FACTS_EXTRA = (" Keep every specific detail the user has told you about their own life (names, numbers, codes, "
               "dates, times, places) exactly as written. When a detail has changed or been corrected, keep only "
               "the latest value.")
SUMMARY_TAIL = " Write only the summary."


def line(m):
    return ('User: ' if m['role'] == 'user' else 'Assistant: ') + m['content']


def summary_prompt(prompt, summary, msgs):
    head = SUMMARY_HEAD + (FACTS_EXTRA if prompt == 'facts' else '') + SUMMARY_TAIL
    return (head + '\n\nPrevious summary:\n' + (summary if summary else '(none yet)') +
            '\n\nConversation since then:\n' + '\n'.join(line(m) for m in msgs))


def load(model_key):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    name, rev = MODELS[model_key]
    tok = AutoTokenizer.from_pretrained(name, revision=rev)
    tok.padding_side = 'left'
    model = AutoModelForCausalLM.from_pretrained(name, revision=rev, dtype=torch.bfloat16).to('cuda')
    model.eval()
    return tok, model


def generate(tok, model, chats, max_new, batch):
    """Greedy generation for a list of chats (lists of messages); returns texts in order."""
    import torch
    texts = [tok.apply_chat_template(c, tokenize=False, add_generation_prompt=True) for c in chats]
    order = sorted(range(len(texts)), key=lambda i: -len(texts[i]))
    out = [None] * len(texts)
    for s in range(0, len(order), batch):
        idx = order[s:s + batch]
        enc = tok([texts[i] for i in idx], return_tensors='pt', padding=True).to('cuda')
        with torch.no_grad():
            gen = model.generate(**enc, max_new_tokens=max_new, do_sample=False, temperature=None, top_p=None,
                                 top_k=None, pad_token_id=tok.pad_token_id or tok.eos_token_id)
        for j, i in enumerate(idx):
            out[i] = tok.decode(gen[j, enc['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        del enc, gen
    return out


def generate_shared_prefix(tok, model, chats, max_new):
    """Greedy answers for chats that share a long prefix (one conversation, several questions).

    The prefix is encoded once and its key-value cache copied for each question; decoding is greedy, token by token,
    as generate() does. Used for the full conversations with the 4B model, where padded batches of ~6,000-token
    prompts did not fit in 16 GB and one prompt at a time stalled."""
    import copy
    import torch
    texts = [tok.apply_chat_template(c, tokenize=False, add_generation_prompt=True) for c in chats]
    ids = [tok(t, return_tensors='pt')['input_ids'][0] for t in texts]
    L = min(len(x) for x in ids) - 1
    for x in ids:
        while L > 0 and not torch.equal(x[:L], ids[0][:L]):
            L -= 1
    eos = model.generation_config.eos_token_id
    eos = set(eos if isinstance(eos, (list, tuple)) else [eos])
    out = []
    with torch.inference_mode():
        # the prefix in chunks of 512 tokens: in one piece, the attention scores of a ~6,800-token prompt did not
        # fit beside the model on this Windows build of PyTorch, and the driver's spill to system memory stalled it
        pkv = None
        for c0 in range(0, L, 512):
            pre = model(ids[0][c0:min(L, c0 + 512)].unsqueeze(0).to('cuda'), past_key_values=pkv, use_cache=True,
                        logits_to_keep=1)
            pkv = pre.past_key_values
        for x in ids:
            cache = copy.deepcopy(pkv)
            step = x[L:].unsqueeze(0).to('cuda')
            gen = []
            for _ in range(max_new):
                o = model(step, past_key_values=cache, use_cache=True, logits_to_keep=1)
                cache = o.past_key_values
                nxt = int(o.logits[0, -1].argmax())
                if nxt in eos:
                    break
                gen.append(nxt)
                step = torch.tensor([[nxt]], device='cuda')
            out.append(tok.decode(gen, skip_special_tokens=True).strip())
            del cache
        del pre, pkv
    return out


def ntok(tok, text):
    return len(tok(text, add_special_tokens=False)['input_ids'])


def cmd_tokens(model_key):
    from transformers import AutoTokenizer
    name, rev = MODELS[model_key]
    tok = AutoTokenizer.from_pretrained(name, revision=rev)
    rec = {}
    for seed in SEEDS:
        c = cv.make_conversation(seed)
        rec[seed] = [ntok(tok, line(m)) for m in c['messages']]
    DATA.mkdir(parents=True, exist_ok=True)
    with gzip.open(DATA / ('tokens-%s.json.gz' % model_key), 'wt', encoding='utf-8') as f:
        json.dump({'model': MODELS[model_key], 'tokens': rec}, f)
    tot = [sum(v) for v in rec.values()]
    print('tokens per conversation: min %d max %d' % (min(tot), max(tot)))


class State:
    def __init__(self, seed, strategy, toks):
        self.seed, self.strategy, self.toks = seed, strategy, toks
        self.conv = cv.make_conversation(seed)
        self.t = 0                # next message index to append
        self.kept = []            # indices of messages kept word for word
        self.summary, self.stoks = '', 0
        self.n = 0                # compactions so far
        self.pending = None

    def size(self):
        return self.stoks + sum(self.toks[i] for i in self.kept)

    def advance(self):
        """Append exchanges until a compaction is needed (returns the messages to absorb) or the end (None)."""
        msgs = self.conv['messages']
        while self.t < len(msgs):
            self.kept += [self.t, self.t + 1]
            self.t += 2
            if self.size() > W:
                absorb = self.kept if self.strategy == 'recursive' else self.kept[:-K_RECENT]
                self.pending = absorb
                return absorb
        return None


def cmd_compact(model_key, prompt, gpu=None):
    if gpu is None:
        from gpulock import gpu
    import torch
    toks = json.load(gzip.open(DATA / ('tokens-%s.json.gz' % model_key), 'rt', encoding='utf-8'))['tokens']
    out_path = OUT / ('compact-%s-%s.jsonl.gz' % (model_key, prompt))
    OUT.mkdir(parents=True, exist_ok=True)
    batch = 30 if model_key == 'q15' else 20
    t0 = time.time()
    with gpu('compacting-conversation-history'):
        tok, model = load(model_key)
        records = []
        states = [State(s, st, toks[str(s)]) for st in STRATEGIES for s in SEEDS]
        live = [s for s in states if s.advance() is not None]
        wave = 0
        while live:
            chats = [[{'role': 'user', 'content': summary_prompt(prompt, s.summary,
                                                                   [s.conv['messages'][i] for i in s.pending])}]
                     for s in live]
            summaries = generate(tok, model, chats, MAX_SUMMARY_NEW, batch)
            nxt = []
            for s, text in zip(live, summaries):
                absorbed = list(s.pending)
                s.n += 1
                s.summary = text
                s.stoks = ntok(tok, text)
                s.kept = [i for i in s.kept if i not in set(absorbed)]
                records.append({'model': model_key, 'prompt': prompt, 'strategy': s.strategy, 'seed': s.seed,
                                'n': s.n, 'after_msg': s.t - 1, 'absorbed': [absorbed[0], absorbed[-1]],
                                'summary': text, 'summary_tokens': s.stoks,
                                'input_tokens': ntok(tok, chats[live.index(s)][0]['content'])})
                if s.stoks + sum(s.toks[i] for i in s.kept) > W:
                    print('warning: memory still over budget after compaction', s.seed, s.strategy, s.n)
                if s.advance() is not None:
                    nxt.append(s)
            wave += 1
            print('wave %d: %d compactions, %d still running, %.0f s' % (wave, len(live), len(nxt),
                                                                       time.time() - t0), flush=True)
            live = nxt
        finals = [{'model': model_key, 'prompt': prompt, 'strategy': s.strategy, 'seed': s.seed, 'final': True,
                   'summary': s.summary, 'kept': s.kept, 'n': s.n} for s in states]
        del model
        gc.collect()
        torch.cuda.empty_cache()
    with gzip.open(out_path, 'wt', encoding='utf-8') as f:
        for r in records + finals:
            f.write(json.dumps(r) + '\n')
    print('wrote', out_path, len(records), 'compactions in %.0f s' % (time.time() - t0))


def truncation_kept(toks):
    kept, size = [], 0
    for t in range(len(toks) - 2, -1, -2):
        add = toks[t] + toks[t + 1]
        if size + add > W:
            break
        kept = [t, t + 1] + kept
        size += add
    return kept


def qa_chat(conv, summary, kept, fact):
    sys_text = 'You are a helpful assistant.'
    if summary:
        sys_text += ' Summary of the earlier conversation with this user:\n' + summary
    chat = [{'role': 'system', 'content': sys_text}]
    chat += [dict(conv['messages'][i]) for i in kept]
    chat.append({'role': 'user', 'content': cv.question_text(fact)})
    return chat


def cmd_qa(model_key, gpu=None):
    if gpu is None:
        from gpulock import gpu
    import torch
    toks = json.load(gzip.open(DATA / ('tokens-%s.json.gz' % model_key), 'rt', encoding='utf-8'))['tokens']
    finals = {}
    for prompt in PROMPTS:
        with gzip.open(DATA / ('compact-%s-%s.jsonl.gz' % (model_key, prompt)), 'rt', encoding='utf-8') as f:
            for ln in f:
                r = json.loads(ln)
                if r.get('final'):
                    finals[(r['strategy'] + '-' + prompt, r['seed'])] = (r['summary'], r['kept'])
    jobs = []
    for seed in SEEDS:
        conv = cv.make_conversation(seed)
        mems = {k[0]: v for k, v in finals.items() if k[1] == seed}
        mems['truncation'] = ('', truncation_kept(toks[str(seed)]))
        mems['full'] = ('', list(range(len(conv['messages']))))
        for method, (summary, kept) in sorted(mems.items()):
            for fact in conv['facts']:
                jobs.append(({'model': model_key, 'seed': seed, 'method': method, 'key': fact['key']},
                             qa_chat(conv, summary, kept, fact)))
    t0 = time.time()
    out_path = DATA / ('qa-%s.jsonl.gz' % model_key)
    with gpu('compacting-conversation-history'):
        tok, model = load(model_key)
        short = [j for j in jobs if j[0]['method'] != 'full']
        full = [j for j in jobs if j[0]['method'] == 'full']
        # the short-memory answers are kept in a part file until the run completes, so that a failure in the
        # full-conversation phase does not repeat them
        part = DATA / ('qa-%s.part.jsonl.gz' % model_key)
        prev = {}
        if part.exists():
            with gzip.open(part, 'rt', encoding='utf-8') as f:
                for ln in f:
                    r = json.loads(ln)
                    prev[(r['seed'], r['method'], r['key'])] = r['answer']
        if all((m['seed'], m['method'], m['key']) in prev for m, _ in short):
            answers = [prev[(m['seed'], m['method'], m['key'])] for m, _ in short]
            print('short memories: answers from', part, flush=True)
        else:
            answers = generate(tok, model, [c for _, c in short], MAX_ANSWER_NEW, 48 if model_key == 'q15' else 24)
            with gzip.open(part, 'wt', encoding='utf-8') as f:
                for (meta, _), a in zip(short, answers):
                    f.write(json.dumps(dict(meta, answer=a)) + '\n')
        print('short memories answered, %.0f s' % (time.time() - t0), flush=True)
        # for the 4B model, one conversation at a time with a shared prefix cache (see generate_shared_prefix)
        if model_key == 'q15':
            answers_full = generate(tok, model, [c for _, c in full], MAX_ANSWER_NEW, 8)
        else:
            answers_full = []
            for seed in SEEDS:
                answers_full += generate_shared_prefix(tok, model, [c for m, c in full if m['seed'] == seed],
                                                       MAX_ANSWER_NEW)
                print('  full conversation, seed %d answered, %.0f s' % (seed, time.time() - t0), flush=True)
        print('full conversations answered, %.0f s' % (time.time() - t0), flush=True)
        del model
        gc.collect()
        torch.cuda.empty_cache()
    with gzip.open(out_path, 'wt', encoding='utf-8') as f:
        for (meta, _), a in list(zip(short, answers)) + list(zip(full, answers_full)):
            f.write(json.dumps(dict(meta, answer=a)) + '\n')
    part.unlink(missing_ok=True)
    print('wrote', out_path, len(jobs), 'answers in %.0f s' % (time.time() - t0))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'tokens':
        cmd_tokens(sys.argv[2])
    elif cmd == 'compact':
        if len(sys.argv) > 4:
            SEEDS[:] = list(range(int(sys.argv[4])))
            OUT = Path(os.environ.get('TEMP', '.')) / 'cch-trial'
        cmd_compact(sys.argv[2], sys.argv[3])
    elif cmd == 'qa':
        cmd_qa(sys.argv[2])
    elif cmd == 'all':
        # every phase for one model inside one GPU lock (fewer waits; keep under ~30 minutes)
        import contextlib
        import gpulock
        from gpulock import gpu as _gpu
        # poll the shared lock every second instead of every five (the lock itself is unchanged)
        _sleep = gpulock.time.sleep
        gpulock.time = type('T', (), {'sleep': staticmethod(lambda s: _sleep(1.0))})
        with _gpu('compacting-conversation-history'):
            nolock = lambda who: contextlib.nullcontext()  # noqa: E731
            for p in sys.argv[3].split(',') if len(sys.argv) > 3 else PROMPTS:
                if p == 'qa':
                    cmd_qa(sys.argv[2], gpu=nolock)
                else:
                    cmd_compact(sys.argv[2], p, gpu=nolock)
