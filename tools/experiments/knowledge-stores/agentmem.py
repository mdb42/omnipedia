"""(module) LongMemEval_S as an agent's memory, for memory-for-language-model-agents.py: the data (downloaded once,
checked by size and SHA-256), per-session features (BM25 terms, exact-match words, entities), the site's MiniLM
vectors of every turn, and tie-aware retrieval measures.

Data: Hugging Face xiaowu0162/longmemeval-cleaned at revision REV, file longmemeval_s_cleaned.json (MIT), cached in
<system temp>/agent-memory-cache/ with everything derived from it. Never committed.

Text analysis (stated here once; the page quotes it):
  words      lowercase runs of [a-z0-9] (accents folded), so "I'm" gives "i" and "m"; STOP removed
  exact      the set of a session's words; a query's words after STOP; score = number of distinct query words
             present (grep -i -w over the session, one count per word)
  bm25       Porter stems (app/porter.py) of the same words; Lucene's BM25 (k1 = 1.2, b = 0.75,
             idf = ln(1 + (N - df + 0.5) / (df + 0.5))), N, df and the average length taken over the question's own
             haystack (the agent's memory), query terms weighted by their count in the question
  entities   maximal runs of capitalized words (first letter upper case) separated by single spaces; a run of two or
             more words is kept wherever it stands, a single word only when it does not start a sentence (start of
             the text, or after . ! ? : or a line break, a title such as "Dr." excepted); leading words in STOP or
             NOT_ENTITY dropped ("But I", "The Beatles" -> "beatles"); lowercased; dropped if in NOT_ENTITY or
             with fewer than two letters; then filtered by document frequency over all unique sessions (ENTITY_DF_MAX)
  dense      the site's MiniLM (app/dense.py: all-MiniLM-L6-v2 ONNX, its WordPiece tokenizer, mean pooling, unit
             vectors); every turn cut into consecutive windows of 254 word pieces ([CLS] and [SEP] added, the
             encoder's 256), each window encoded; the query is the question text (cut at 256 pieces)
"""
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import math
import re
import sys
import tempfile
import time
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = Path(tempfile.gettempdir()) / 'agent-memory-cache'
REPO = 'xiaowu0162/longmemeval-cleaned'
REV = '98d7416c24c778c2fee6e6f3006e7a073259d48f'
NAME = 'longmemeval_s_cleaned.json'
SIZE = 277383467
SHA256 = 'd6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
URL = f'https://huggingface.co/datasets/{REPO}/resolve/{REV}/{NAME}'
MODEL_DIR = Path(r'C:\Dropbox\omniverse-web\app\content\.dense')    # read only (gitignored; absent in worktrees)
FEATURES_VERSION = 'agentmem-features-2'
VECTORS_VERSION = 'agentmem-windows-1'
WINDOW = 254
MODEL_REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'   # app/dense.py REVISION, checked in check_model
T0 = time.perf_counter()


def log(*a):
    print(f'[{time.perf_counter() - T0:7.1f}s]', *a, file=sys.stderr, flush=True)


# ---- data ---------------------------------------------------------------------------------------------------
def fetch():
    """The data file, downloaded at the pinned revision if missing, always checked by size and SHA-256."""
    path = CACHE / NAME
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        log(f'downloading {URL}')
        req = urllib.request.Request(URL, headers={'User-Agent': 'python-urllib'})
        tmp = path.with_suffix('.part')
        with urllib.request.urlopen(req) as r, open(tmp, 'wb') as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        tmp.replace(path)
    assert path.stat().st_size == SIZE, (path, path.stat().st_size)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    assert h.hexdigest() == SHA256, (NAME, h.hexdigest())
    return path


def parse_date(s):
    """'2023/05/20 (Sat) 02:21' -> datetime (minute resolution)."""
    day, rest = s.split(' (')
    return dt.datetime.strptime(day + ' ' + rest.split(') ')[1], '%Y/%m/%d %H:%M')


def session_key(turns):
    """Identity of a session by its content (roles and text; has_answer flags left out)."""
    return hashlib.sha256(json.dumps([[t['role'], t['content']] for t in turns],
                                     ensure_ascii=False).encode('utf-8')).hexdigest()[:20]


def load_raw():
    """(questions, sessions): the 470 non-abstention questions in file order, and every unique session's turns."""
    data = json.loads(fetch().read_text(encoding='utf-8'))
    assert len(data) == 500
    questions, sessions = [], {}
    for x in data:
        if x['question_id'].endswith('_abs'):
            continue
        keys = []
        for turns in x['haystack_sessions']:
            k = session_key(turns)
            sessions.setdefault(k, [(t['role'], t['content']) for t in turns])
            keys.append(k)
        questions.append({
            'id': x['question_id'], 'type': x['question_type'], 'question': x['question'],
            'date': x['question_date'], 'session_ids': x['haystack_session_ids'], 'keys': keys,
            'dates': x['haystack_dates'], 'gold_ids': x['answer_session_ids'],
            'has_answer_turns': [[i for i, t in enumerate(s) if t.get('has_answer')] for s in x['haystack_sessions']],
        })
    del data
    return questions, sessions


# ---- text -----------------------------------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location('site_porter', ROOT / 'app' / 'porter.py')
_porter = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_porter)
# NLTK's English stop-word list (179 entries) reduced to the tokens WORD can produce (contractions split at the
# apostrophe give "don", "t", ... which are in it already).
STOP = frozenset("""i me my myself we our ours ourselves you your yours yourself yourselves he him his himself she
her hers herself it its itself they them their theirs themselves what which who whom this that these those am is
are was were be been being have has had having do does did doing a an the and but if or because as until while of
at by for with about against between into through during before after above below to from up down in out on off over
under again further then once here there when where why how all any both each few more most other some such no nor
not only own same so than too very s t can will just don should now d ll m o re ve y ain aren couldn didn doesn
hadn hasn haven isn ma mightn mustn needn shan shouldn wasn weren won wouldn""".split())
WORD = re.compile(r'[a-z0-9]+')
_stems = {}


def fold(text):
    if text.isascii():
        return text.lower()
    text = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in text if not unicodedata.combining(c)).lower()


def words(text):
    return [w for w in WORD.findall(fold(text)) if w not in STOP]


def stem(w):
    s = _stems.get(w)
    if s is None:
        s = _stems[w] = _porter.stem(w)
    return s


def stems(text):
    return [stem(w) for w in words(text)]


# Entities: see the module docstring.
_CAPWORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\u2019&.-]*")
_BOUNDARY = re.compile(r'[.!?:\n]')
NOT_ENTITY = frozenset("""i i'm i've i'll i'd i\u2019m i\u2019ve i\u2019ll i\u2019d ok okay hi hello hey thanks
thank yes no please sure great""".split())
TITLES = frozenset('mr mrs ms dr prof st jr sr'.split())   # "Dr. Smith" is one run, not a sentence break
ENTITY_DF_MAX = 0.01      # an entity in more than 1% of the unique sessions is too common to link anything


def raw_entities(text):
    """Candidate entity strings of a text (before the document-frequency filter), in order of appearance."""
    out = []
    run, run_initial, prev_end = [], False, 0
    toks = list(_CAPWORD.finditer(text))

    def flush():
        if run and (len(run) >= 2 or not run_initial):
            ws = [w.strip(".'\u2019-").lower() for w in run]
            while ws and (ws[0] in STOP or ws[0] in NOT_ENTITY):
                ws.pop(0)
            e = ' '.join(ws)
            if ws and e not in NOT_ENTITY and sum(c.isalpha() for c in e) >= 2:
                out.append(' '.join(ws))

    for i, m in enumerate(toks):
        w = m.group()
        gap = text[prev_end:m.start()]
        prev = toks[i - 1].group() if i else ''
        initial = i == 0 or bool(_BOUNDARY.search(gap)) or (prev.endswith('.') and prev[:-1].lower() not in TITLES)
        cap = w[0].isupper()
        if cap and run and gap == ' ' and not initial:
            run.append(w)
        else:
            flush()
            run, run_initial = ([w], initial) if cap else ([], False)
        prev_end = m.end()
    flush()
    return out


def session_text(turns):
    return '\n'.join(c for _, c in turns)


def build_features(sessions):
    """Per unique session: BM25 term counts and length, exact-match words, raw entities (cached)."""
    path = CACHE / f'{FEATURES_VERSION}.json.gz'
    if path.exists():
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            feats = json.load(f)
        if set(feats) == set(sessions):
            return feats
    log(f'features of {len(sessions)} sessions')
    feats = {}
    for n, k in enumerate(sorted(sessions)):
        text = session_text(sessions[k])
        ws = words(text)
        st = Counter(stem(w) for w in ws)
        feats[k] = {'tf': dict(st), 'len': sum(st.values()), 'words': sorted(set(ws)),
                    'ents': sorted(set(raw_entities(text)))}
        if n % 2000 == 0:
            log(f'  {n}')
    tmp = path.with_suffix('.part')
    with gzip.open(tmp, 'wt', encoding='utf-8') as f:
        json.dump(feats, f)
    tmp.replace(path)
    return feats


def entity_filter(feats):
    """The kept entities: in at least 2 and at most ENTITY_DF_MAX of the unique sessions."""
    df = Counter(e for f in feats.values() for e in f['ents'])
    cap = ENTITY_DF_MAX * len(feats)
    return {e for e, c in df.items() if 2 <= c <= cap}, df


# ---- dense vectors of every turn window ---------------------------------------------------------------------
def _encoder_module():
    spec = importlib.util.spec_from_file_location('site_dense', ROOT / 'app' / 'dense.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_model(dense):
    assert dense.REVISION == MODEL_REVISION, dense.REVISION
    for name, (_, sha) in dense.FILES.items():
        h = hashlib.sha256((MODEL_DIR / name).read_bytes()).hexdigest()
        assert h == sha, (name, h)


def turn_windows(tok, text):
    ids = tok.encode(text, max_len=10 ** 12)[1:-1]
    if not ids:
        return [[tok.cls, tok.sep]]
    return [[tok.cls] + ids[i:i + WINDOW] + [tok.sep] for i in range(0, len(ids), WINDOW)]


def vectors_digest(keys):
    return hashlib.sha256((VECTORS_VERSION + MODEL_REVISION + ''.join(keys)).encode()).hexdigest()[:16]


def load_vectors(keys):
    """The cached window vectors for these turns, or None."""
    path = CACHE / f'{VECTORS_VERSION}.npz'
    if not path.exists():
        return None
    z = np.load(path, allow_pickle=False)
    if str(z['digest']) != vectors_digest(keys):
        return None
    return {'offsets': z['offsets'], 'vectors': z['vectors']}


def build_vectors(texts, threads=4, batch=32, part_size=8192):
    """Window vectors of every unique turn text (sorted): the vectors of turn i are rows offsets[i]:offsets[i+1].
    Encoded in parts (resumable), then merged into one cached file."""
    keys = [hashlib.sha1(t.encode('utf-8')).hexdigest() for t in texts]
    got = load_vectors(keys)
    if got is not None:
        return got
    path = CACHE / f'{VECTORS_VERSION}.npz'
    dense = _encoder_module()
    check_model(dense)
    digest = vectors_digest(keys)
    tok = dense.WordPiece(MODEL_DIR / 'vocab.txt')
    log(f'tokenizing {len(texts)} unique turns')
    wins, offsets = [], [0]
    for t in texts:
        w = turn_windows(tok, t)
        wins.extend(w)
        offsets.append(len(wins))
    log(f'{len(wins)} windows, {sum(len(w) for w in wins)} word pieces')
    order = sorted(range(len(wins)), key=lambda i: (len(wins[i]), i))
    parts = CACHE / f'parts-{digest}'
    parts.mkdir(parents=True, exist_ok=True)
    enc = None
    vectors = np.zeros((len(wins), 384), dtype=np.float32)
    for p in range(0, len(order), part_size):
        f = parts / f'{p // part_size:04d}.npy'
        idx = order[p:p + part_size]
        if f.exists():
            vectors[idx] = np.load(f, allow_pickle=False)
            continue
        if enc is None:
            enc = dense.Encoder(MODEL_DIR, threads=threads)
        out = np.zeros((len(idx), 384), dtype=np.float32)
        for b in range(0, len(idx), batch):
            out[b:b + batch] = enc.encode_ids([wins[i] for i in idx[b:b + batch]])
        np.save(f.with_suffix('.tmp.npy'), out)
        f.with_suffix('.tmp.npy').replace(f)
        vectors[idx] = out
        log(f'  encoded {min(p + part_size, len(order))} of {len(order)} windows')
    np.savez(path.with_suffix('.tmp.npz'), digest=np.array(digest), offsets=np.array(offsets, dtype=np.int64),
             vectors=vectors)
    path.with_suffix('.tmp.npz').replace(path)
    return {'offsets': np.array(offsets, dtype=np.int64), 'vectors': vectors}


INDEX_VERSION = 'agentmem-index-1'


def prepare(threads=4):
    """(questions, features, session_turns, turn_vectors_info): everything the experiment needs, from the caches
    when they are complete; the 277 MB file is parsed only when one is missing. The data file is checked always."""
    fetch()
    ipath = CACHE / f'{INDEX_VERSION}.json.gz'
    raw = None
    if ipath.exists():
        with gzip.open(ipath, 'rt', encoding='utf-8') as f:
            index = json.load(f)
    else:
        raw = load_raw()
        questions, sessions = raw
        texts = sorted({c for turns in sessions.values() for _, c in turns})
        pos = {t: i for i, t in enumerate(texts)}
        index = {'questions': questions,
                 'session_turns': {k: [pos[c] for _, c in turns] for k, turns in sessions.items()},
                 'session_roles': {k: [r for r, _ in turns] for k, turns in sessions.items()},
                 'turn_keys': [hashlib.sha1(t.encode('utf-8')).hexdigest() for t in texts],
                 'turn_pieces': None}
        tmp = ipath.with_suffix('.part')
        with gzip.open(tmp, 'wt', encoding='utf-8') as f:
            json.dump(index, f)
        tmp.replace(ipath)
    fpath = CACHE / f'{FEATURES_VERSION}.json.gz'
    feats = None
    if fpath.exists():
        with gzip.open(fpath, 'rt', encoding='utf-8') as f:
            feats = json.load(f)
        if set(feats) != set(index['session_turns']):
            feats = None
    vec = load_vectors(index['turn_keys'])
    if feats is None or vec is None:
        if raw is None:
            raw = load_raw()
        questions, sessions = raw
        if feats is None:
            feats = build_features(sessions)
        if vec is None:
            vec = build_vectors(sorted({c for turns in sessions.values() for _, c in turns}), threads=threads)
    del raw
    return index, feats, vec


def encode_queries(texts, threads=4):
    dense = _encoder_module()
    enc = dense.Encoder(MODEL_DIR, threads=threads)
    return enc.encode(texts, batch_size=1)


# ---- measures (tie-aware: the expectation over a uniformly random order of tied candidates) ---------------------
def measures(S, gold, ks=(5, 10)):
    """S: (configs, n) scores, larger first; gold: index array. Returns dict of arrays (configs,):
    r@k (share of gold in the top k), all@k (every gold in the top k), mrr (reciprocal rank of the first gold)."""
    S = np.asarray(S, dtype=np.float64)
    if S.ndim == 1:
        S = S[None]
    G = S[:, gold]                                              # (C, g)
    greater = (S[:, :, None] > G[:, None, :]).sum(1)            # (C, g)
    equal = (S[:, :, None] == G[:, None, :]).sum(1)
    out = {}
    for k in ks:
        out[f'r@{k}'] = np.clip((k - greater) / equal, 0, 1).mean(1)
    # first gold: the highest gold score level
    top = G.max(1)
    a = (S > top[:, None]).sum(1)
    n = (S == top[:, None]).sum(1)
    g = (G == top[:, None]).sum(1)
    mrr = 1.0 / (a + 1.0)
    for c in np.nonzero(n > 1)[0]:
        nn, gg, aa = int(n[c]), int(g[c]), int(a[c])
        tot = math.comb(nn, gg)
        mrr[c] = sum(math.comb(nn - j, gg - 1) / tot / (aa + j) for j in range(1, nn - gg + 2))
    out['mrr'] = mrr
    low = G.min(1)
    a2 = (S > low[:, None]).sum(1)
    n2 = (S == low[:, None]).sum(1)
    g2 = (G == low[:, None]).sum(1)
    for k in ks:
        r = np.minimum(k - a2, n2)
        v = np.zeros(len(S))
        for c in range(len(S)):
            rr, gg, nn = int(r[c]), int(g2[c]), int(n2[c])
            v[c] = math.comb(rr, gg) / math.comb(nn, gg) if rr >= gg else 0.0
        out[f'all@{k}'] = v
    return out


def newer_above(S, newest, older):
    """P(the newest gold scores above every older gold), ties in random order: 0 if an older one is above,
    else 1 / (1 + number of older ones tied with it). S: (configs, n)."""
    S = np.atleast_2d(np.asarray(S, dtype=np.float64))
    sn = S[:, newest]
    O = S[:, older]
    above = (O > sn[:, None]).any(1)
    tied = (O == sn[:, None]).sum(1)
    return np.where(above, 0.0, 1.0 / (1.0 + tied))
