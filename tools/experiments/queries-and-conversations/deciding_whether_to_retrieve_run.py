"""Model runs for the library article deciding-whether-to-retrieve (unit Queries and Conversations).

Needs PyTorch and transformers (the repository environment, or the rag-venv named in the brief) for `run`;
`fetch` needs only the standard library. The analysis, with every number the page shows, is in
deciding-whether-to-retrieve.py, which reads the small result files this script writes.

    python deciding_whether_to_retrieve_run.py fetch            # PopQA sample + Wikipedia introductions
    python deciding_whether_to_retrieve_run.py run 0.5B         # Qwen2.5-0.5B, closed book and with a passage
    python deciding_whether_to_retrieve_run.py run 1.5B         # Qwen2.5-1.5B, the same

What it does
------------
Questions. PopQA (Mallen et al., 2023), the file test.tsv of the Hugging Face dataset akariasai/PopQA at
revision 098765c79ea10a2cb19c828324e33281b8336ec0 (14,267 questions; SHA-256 pinned below). A simple random
sample of N = 1,000 questions is drawn with seed 20261123. Few-shot demonstrations are drawn from the other
13,267 questions only.

Prompt. As in Mallen et al. (Section 4.1 and Appendix B): the template "Q: <question> A:" with 15
demonstrations, one random question-answer pair from each of the 15 relation types other than the test
question's, the demonstration's answer being its first listed answer. One difference: Mallen et al. draw
the demonstrations per question; here one set is drawn per relation type (seeded) and shared by all test
questions of that type, so that its key-value cache is computed once. The
closed-book prompt is the 15 demonstrations and the test question. The retrieval prompt is the same with
one line "Context: <passage>" placed directly before the test question; the demonstrations carry no
passage.

Retrieval corpus. For every sampled question, the introduction (the text before the first heading) of the
English Wikipedia article on its subject (column s_wiki_title) and on its answer entity (o_wiki_title),
fetched through the MediaWiki API (action=query, prop=extracts with exintro and explaintext, and
prop=info for the revision id), following redirects. Each introduction is cut into passages of at most
100 words, each passage prefixed with its article title. The retriever is BM25 (k1 = 0.9, b = 0.4) over
lower-cased alphanumeric tokens, the query being the question; the top passage is the context. The corpus
holds each subject's introduction by construction, and the answer entities' introductions are the only
distractors, so its recall is not that of retrieval from all of Wikipedia; the page says so.

Generation. Greedy decoding, at most 16 new tokens, cut at the first newline; float32 on CPU with 4
threads. For each answer we keep the natural-log probabilities of its generated tokens (before the cut
point), from which the analysis computes the mean token log-probability (Kadavath et al. 2022, Appendix
B.1) and the smallest token probability (the trigger of FLARE, Jiang et al. 2023, Section 3.2.1).

Scoring. Correct if any gold answer (column possible_answers) occurs, case-insensitively, as a substring of
the answer, as in Mallen et al. (Section 2 "Metrics"; the substring rule).

Outputs (small, committed): data/dwtr-sample.json (ids, relation, popularity, corpus statistics, BM25
score and answer-in-passage flag per question) and data/dwtr-<model>.json (per question: closed-book and
retrieval answers' correctness and token log-probabilities). No question text, answer text or passage
text is committed; the caches in the system temp folder hold them.
"""
import csv
import gzip
import hashlib
import json
import math
import os
import random
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

POPQA_URL = ('https://huggingface.co/datasets/akariasai/PopQA/resolve/'
             '098765c79ea10a2cb19c828324e33281b8336ec0/test.tsv')
POPQA_SHA256 = '9a5227f41bff0e4c331d4a774d946b12f95307892b58f860a9606ef356e6089b'
MODELS = {
    '0.5B': ('Qwen/Qwen2.5-0.5B', '060db6499f32faf8b98477b0a26969ef7d8b9987'),
    '1.5B': ('Qwen/Qwen2.5-1.5B', '8faed761d45a263340a0528343f099c05c9a4323'),
}
N = 1000
SEED = 20261123
SHOTS_SEED = 20261124
PASSAGE_WORDS = 100
K1, B = 0.9, 0.4
MAX_NEW = 16
THREADS = 4
CACHE = Path(tempfile.gettempdir()) / 'deciding-whether-to-retrieve'
HERE = Path(__file__).resolve().parent
DATA = HERE / 'data'
UA = 'research-experiment/1.0 (non-commercial; small batch of article introductions)'


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 7:
                raise
            wait = int(e.headers.get('Retry-After') or 0) or 10 * 2 ** attempt
            log(f'429; waiting {wait}s')
            time.sleep(wait)


def popqa():
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / 'popqa.tsv'
    if not p.exists():
        p.write_bytes(get(POPQA_URL))
    raw = p.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == POPQA_SHA256
    rows = list(csv.DictReader(raw.decode('utf-8').splitlines(), delimiter='\t'))
    for r in rows:
        r['answers'] = json.loads(r['possible_answers'])
        r['s_pop'] = int(r['s_pop'])
    return rows


def sample(rows):
    idx = sorted(random.Random(SEED).sample(range(len(rows)), N))
    return idx


def tokens(text):
    return re.findall(r'[a-z0-9]+', text.lower())


def fetch_intros(titles):
    """Introductions of the given titles, batched 20 per request; returns {requested title: (title, revid, text)}."""
    out = {}
    titles = sorted(set(t for t in titles if t))
    for i in range(0, len(titles), 20):
        batch = titles[i:i + 20]
        q = urllib.parse.urlencode({'action': 'query', 'prop': 'extracts|info', 'exintro': 1, 'explaintext': 1,
                                    'exlimit': 20, 'redirects': 1, 'format': 'json', 'formatversion': 2,
                                    'titles': '|'.join(batch)})
        d = json.loads(get('https://en.wikipedia.org/w/api.php?' + q))['query']
        alias = {}
        for kind in ('normalized', 'redirects'):
            for m in d.get(kind, []):
                alias[m['from']] = m['to']
        pages = {p['title']: p for p in d.get('pages', [])}
        for t in batch:
            u = t
            for _ in range(3):
                u = alias.get(u, u)
            p = pages.get(u)
            if p and 'missing' not in p and p.get('extract'):
                out[t] = (p['title'], p.get('lastrevid'), p['extract'])
        time.sleep(2.0)
        log(f'fetch: {min(i + 20, len(titles))}/{len(titles)}')
    return out


def build_corpus(intros):
    passages = []   # (article title, text)
    for t in sorted(intros):
        title, _, text = intros[t]
        w = text.split()
        for j in range(0, len(w), PASSAGE_WORDS):
            passages.append((title, title + '. ' + ' '.join(w[j:j + PASSAGE_WORDS])))
    # one copy of each passage (subject and answer introductions can be the same article)
    seen, uniq = set(), []
    for p in passages:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


class BM25:
    def __init__(self, docs):
        self.docs = [Counter(tokens(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.docs]
        self.avg = math.fsum(self.len) / len(self.len)
        df = Counter()
        for c in self.docs:
            df.update(c.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - v + 0.5) / (v + 0.5)) for t, v in df.items()}
        self.plain_idf = {t: math.log(n / v) for t, v in df.items()}   # ln(N / df), as MaxIDF uses
        self.post = defaultdict(list)
        for i, c in enumerate(self.docs):
            for t, f in c.items():
                self.post[t].append((i, f))

    def search(self, q):
        sc = defaultdict(float)
        for t in set(tokens(q)):
            if t not in self.idf:
                continue
            for i, f in self.post[t]:
                sc[i] += self.idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * self.len[i] / self.avg))
        if not sc:
            return None, 0.0
        best = max(sc, key=lambda i: (sc[i], -i))
        return best, sc[best]


def has_answer(text, answers):
    t = text.lower()
    return any(a.lower() in t for a in answers if a)


def fetch():
    rows = popqa()
    idx = sample(rows)
    titles = set()
    for i in idx:
        titles.add(rows[i]['s_wiki_title'])
        titles.add(rows[i]['o_wiki_title'])
    cp = CACHE / 'intros.json.gz'
    if cp.exists():
        intros = json.loads(gzip.decompress(cp.read_bytes()))
    else:
        intros = fetch_intros(titles)
        cp.write_bytes(gzip.compress(json.dumps(intros, sort_keys=True).encode('utf-8'), mtime=0))
    digest = hashlib.sha256(cp.read_bytes()).hexdigest()
    corpus = build_corpus(intros)
    bm = BM25([p[1] for p in corpus])
    qs = []
    for i in idx:
        r = rows[i]
        best, score = bm.search(r['question'])
        text = corpus[best][1] if best is not None else ''
        qs.append({'row': i, 'id': r['id'], 'prop': r['prop'], 's_pop': r['s_pop'],
                   'subj_found': r['s_wiki_title'] in intros,
                   'top_title_is_subject': best is not None and r['s_wiki_title'] in intros
                   and corpus[best][0] == intros[r['s_wiki_title']][0],
                   'bm25': round(score, 6), 'answer_in_passage': has_answer(text, r['answers']),
                   'max_idf': round(max([bm.plain_idf.get(t, 0.0) for t in set(tokens(r['question']))] or [0.0]), 6)})
    out = {'popqa_sha256': POPQA_SHA256, 'n_popqa': len(rows), 'seed': SEED, 'n': N,
           'intros_fetched': len(intros), 'titles_requested': len(set(t for t in titles if t)),
           'intros_sha256': digest, 'fetched_utc': time.strftime('%Y-%m-%d', time.gmtime(cp.stat().st_mtime)),
           'passages': len(corpus), 'bm25': {'k1': K1, 'b': B}, 'passage_words': PASSAGE_WORDS, 'questions': qs}
    DATA.mkdir(exist_ok=True)
    (DATA / 'dwtr-sample.json').write_text(json.dumps(out, indent=0, sort_keys=True), encoding='utf-8')
    log(f'fetch: {len(intros)} introductions, {len(corpus)} passages; sha256 {digest}')
    return rows, idx, intros, corpus, bm


def demos_for(rows, sample_set, prop, rng, by_prop):
    shots = []
    for p in sorted(by_prop):
        if p == prop:
            continue
        r = rows[rng.choice(by_prop[p])]
        shots.append(f"Q: {r['question']} A: {r['answers'][0]}")
    rng.shuffle(shots)
    return shots


def run(size):
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    torch.set_num_threads(THREADS)
    rows, idx, intros, corpus, bm = fetch()
    repo, rev = MODELS[size]
    # the 0.5B model is shared with tools/experiments/statistics/mmlu_small_model.py; reuse its cache if present
    shared = Path(tempfile.gettempdir()) / 'mmlu-small-model' / 'models'
    cdir = shared if size == '0.5B' and shared.exists() else CACHE / 'models'
    path = snapshot_download(repo_id=repo, revision=rev, cache_dir=str(cdir), token=False,
                             allow_patterns=['config.json', 'generation_config.json', 'model.safetensors',
                                             'tokenizer.json', 'tokenizer_config.json', 'vocab.json', 'merges.txt'])
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float32).eval()
    sset = set(idx)
    by_prop = defaultdict(list)
    for i, r in enumerate(rows):
        if i not in sset:
            by_prop[r['prop']].append(i)
    nl = {i for t, i in tok.get_vocab().items() if '\n' in tok.convert_tokens_to_string([t])}
    import copy

    # One fixed set of 15 demonstrations per relation type (seeded), so that its key-value cache is computed
    # once per relation and reused for every question of that type.
    heads = {}
    for prop in sorted(by_prop):
        rng = random.Random(f'{SHOTS_SEED}-{prop}')
        heads[prop] = '\n'.join(demos_for(rows, sset, prop, rng, by_prop)) + '\n'
    prefix = {}

    def prefix_cache(prop):
        if prop not in prefix:
            ids = tok(heads[prop], return_tensors='pt').input_ids
            with torch.no_grad():
                o = model(ids, use_cache=True)
            prefix[prop] = (ids.shape[1], o.past_key_values)
        return prefix[prop]

    def answer(prop, suffix):
        n_head, past = prefix_cache(prop)
        past = copy.deepcopy(past)
        ids = tok(suffix, return_tensors='pt').input_ids
        lps, keep = [], []
        pos = n_head
        with torch.no_grad():
            for _ in range(MAX_NEW):
                L = ids.shape[1]
                o = model(ids, past_key_values=past, use_cache=True,
                          position_ids=torch.arange(pos, pos + L).unsqueeze(0))
                pos += L
                past = o.past_key_values
                lp = torch.log_softmax(o.logits[0, -1].float(), -1)
                t = int(torch.argmax(lp))
                if t in nl or t == tok.eos_token_id:
                    piece = tok.decode([t]).split('\n')[0] if t in nl else ''
                    if piece.strip():
                        keep.append(t)
                        lps.append(float(lp[t]))
                    break
                keep.append(t)
                lps.append(float(lp[t]))
                ids = torch.tensor([[t]])
        text = tok.decode(keep).split('\n')[0].strip()
        return text, lps, n_head + len(tok(suffix).input_ids)

    outp = DATA / f'dwtr-{size}.json'
    res = []
    t0 = time.time()
    for k, i in enumerate(idx):
        r = rows[i]
        best, _ = bm.search(r['question'])
        ctx = corpus[best][1] if best is not None else ''
        a0, l0, n0 = answer(r['prop'], f"Q: {r['question']} A:")
        a1, l1, n1 = answer(r['prop'], f"Context: {ctx}\nQ: {r['question']} A:")
        res.append({'row': i, 'c0': has_answer(a0, r['answers']), 'c1': has_answer(a1, r['answers']),
                    'lp0': [round(x, 5) for x in l0], 'lp1': [round(x, 5) for x in l1],
                    'empty0': not a0, 'empty1': not a1, 'ptok0': n0, 'ptok1': n1})
        if k % 50 == 0:
            log(f'{size}: {k + 1}/{N} {time.time() - t0:.0f}s  {a0!r} | {a1!r}')
    out = {'model': repo, 'revision': rev, 'seconds': round(time.time() - t0), 'threads': THREADS,
           'torch': torch.__version__, 'results': res}
    outp.write_text(json.dumps(out, indent=0), encoding='utf-8')
    log(f'{size}: done in {time.time() - t0:.0f}s')


if __name__ == '__main__':
    if sys.argv[1] == 'fetch':
        fetch()
    elif sys.argv[1] == 'run':
        run(sys.argv[2])
