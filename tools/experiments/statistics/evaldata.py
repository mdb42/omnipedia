"""Per-question results of real language models on an open benchmark, for the unit
Statistics of Model Evaluation (`statistics-of-model-evaluation`). Shared module, not run
except to pin (see below). Works under the system Python and the repository .venv (NumPy only).

Source
------
Stanford CRFM's HELM (Holistic Evaluation of Language Models) publishes every raw result in the
public Google Cloud Storage bucket `crfm-helm-public`, which "allows public unauthenticated
access" (HELM docs, docs/downloading_raw_results.md). HELM's code is Apache-2.0; the questions
are MMLU (Hendrycks et al. 2021, repository hendrycks/test, MIT licence). Nothing here needs an
account. The Open LLM Leaderboard's per-sample "details" datasets were checked first and are
not used: the current ones are gated on Hugging Face (`gated: auto`; downloads return 401
without a logged-in account), and the older ungated ones are Parquet only, which neither of
the site's Python environments can read.

Two sets are loaded, each per model and per question, with the MMLU subject as the cluster:

- mmlu(): the HELM MMLU project, releases v1.0.0 and v1.1.0: all 57 subjects of the MMLU test
  split (14,042 questions), 28 models (`MMLU_MODELS`), five-shot, answer letter generated
  ("multiple_choice_joint"), scored by exact match. Correctness only: these runs record no
  usable probabilities (HELM's `max_prob` is 1.0 throughout).
- classic(): HELM Classic v0.3.0, MMLU's five Classic subjects (abstract algebra, college
  chemistry, computer security, econometrics, US foreign policy; 514 test questions), for 8
  models served with token log-probabilities (`CLASSIC_MODELS`). Each question was asked under
  three different draws of the five in-context examples ("train trials" 0, 1, 2). Gives
  correctness and `max_prob`, the probability the model gave to the answer letter it chose
  (HELM's per-instance statistic), the confidence used for calibration. Unperturbed inputs only.

Pinning and cache
-----------------
data/evaldata-manifest.json (committed; pinned 2026-11-18) lists every file used, keyed
'<project> <model> <subject>', with its GCS object generation and the SHA-256 of the stored
(gzip) bytes. _fetch() downloads that exact generation (`?generation=`) into
<system temp>/helm-evaldata/ and refuses a file whose hash differs. `python evaldata.py --pin`
rebuilds the manifest from the bucket (only to add models; it checks each download's MD5 against
the bucket's). First load: 1,636 files, 57 MB, about two minutes; the parsed arrays are then
cached as .npz in the same folder and later loads take about a second.

API
---
    r = mmlu()            # or classic()
    r.models              # list of HELM model names, e.g. 'meta_llama-2-7b'
    r.subjects            # cluster names (MMLU subjects), sorted
    r.qid                 # list of (subject, HELM instance id), one per question, grouped by subject
    r.cluster             # int array, subject index of each question
    r.correct             # uint8 array (models x questions); classic(): (models x 3 trials x questions)
    r.confidence          # classic() only: float array like correct (max_prob); mmlu(): None
    r.score(model)        # row of correct for one model (classic: trial 0)
"""
import base64
import gzip
import hashlib
import json
import sys
import tempfile
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

BUCKET = 'crfm-helm-public'
DATA = Path(__file__).resolve().parent / 'data'
MANIFEST = DATA / 'evaldata-manifest.json'
CACHE = Path(tempfile.gettempdir()) / 'helm-evaldata'
UA = {'User-Agent': 'python-urllib'}

MMLU_SUBJECTS = [
    'abstract_algebra', 'anatomy', 'astronomy', 'business_ethics', 'clinical_knowledge',
    'college_biology', 'college_chemistry', 'college_computer_science', 'college_mathematics',
    'college_medicine', 'college_physics', 'computer_security', 'conceptual_physics', 'econometrics',
    'electrical_engineering', 'elementary_mathematics', 'formal_logic', 'global_facts',
    'high_school_biology', 'high_school_chemistry', 'high_school_computer_science',
    'high_school_european_history', 'high_school_geography', 'high_school_government_and_politics',
    'high_school_macroeconomics', 'high_school_mathematics', 'high_school_microeconomics',
    'high_school_physics', 'high_school_psychology', 'high_school_statistics',
    'high_school_us_history', 'high_school_world_history', 'human_aging', 'human_sexuality',
    'international_law', 'jurisprudence', 'logical_fallacies', 'machine_learning', 'management',
    'marketing', 'medical_genetics', 'miscellaneous', 'moral_disputes', 'moral_scenarios',
    'nutrition', 'philosophy', 'prehistory', 'professional_accounting', 'professional_law',
    'professional_medicine', 'professional_psychology', 'public_relations', 'security_studies',
    'sociology', 'us_foreign_policy', 'virology', 'world_religions']

# HELM MMLU project: model -> release folder
MMLU_MODELS = {m: 'v1.0.0' for m in [
    '01-ai_yi-34b', '01-ai_yi-6b', 'anthropic_claude-2.1', 'anthropic_claude-3-haiku-20240307',
    'anthropic_claude-3-opus-20240229', 'anthropic_claude-3-sonnet-20240229',
    'anthropic_claude-instant-1.2', 'google_gemini-1.0-pro-001', 'google_text-bison@001',
    'google_text-unicorn@001', 'meta_llama-2-13b', 'meta_llama-2-70b', 'meta_llama-2-7b',
    'microsoft_phi-2', 'mistralai_mistral-7b-v0.1', 'mistralai_mixtral-8x7b-32kseqlen',
    'openai_gpt-3.5-turbo-0613', 'openai_gpt-4-0613', 'openai_gpt-4-1106-preview',
    'qwen_qwen1.5-14b', 'qwen_qwen1.5-72b', 'qwen_qwen1.5-7b']}
MMLU_MODELS.update({m: 'v1.1.0' for m in [
    'allenai_olmo-7b', 'google_gemma-7b', 'meta_llama-3-70b', 'meta_llama-3-8b',
    'mistralai_mixtral-8x22b', 'qwen_qwen1.5-32b']})

CLASSIC_SUBJECTS = ['abstract_algebra', 'college_chemistry', 'computer_security', 'econometrics',
                    'us_foreign_policy']
CLASSIC_MODELS = ['openai_davinci', 'openai_curie', 'openai_text-davinci-002',
                  'openai_text-davinci-003', 'together_gpt-j-6b', 'together_gpt-neox-20b',
                  'together_opt-175b', 'together_bloom']
CLASSIC_VERSION = 'v0.3.0'


def _mmlu_path(model, subject):
    v = MMLU_MODELS[model]
    return (f'mmlu/benchmark_output/runs/{v}/mmlu:subject={subject},method=multiple_choice_joint,'
            f'model={model},eval_split=test,groups=mmlu_{subject}/per_instance_stats.json')


def _classic_path(model, subject):
    return (f'classic/benchmark_output/runs/{CLASSIC_VERSION}/mmlu:subject={subject},'
            f'method=multiple_choice_joint,model={model},data_augmentation=canonical/per_instance_stats.json')


def _all_paths():
    return ([_mmlu_path(m, s) for m in MMLU_MODELS for s in MMLU_SUBJECTS]
            + [_classic_path(m, s) for m in CLASSIC_MODELS for s in CLASSIC_SUBJECTS])


def _key(path):
    """Manifest key 'mmlu <model> <subject>' or 'classic <model> <subject>' of a bucket path."""
    proj = path.split('/', 1)[0]
    model = path.split('model=', 1)[1].split(',', 1)[0].split('/', 1)[0]
    subject = path.split('subject=', 1)[1].split(',', 1)[0]
    return f'{proj} {model} {subject}'


def _url(path, generation=None):
    u = f'https://storage.googleapis.com/{BUCKET}/' + urllib.parse.quote(path, safe='/:,=@')
    return u + (f'?generation={generation}' if generation else '')


def _download(path, generation=None):
    """Stored bytes of the object (gzip if the bucket stores it gzipped) and its generation."""
    req = urllib.request.Request(_url(path, generation), headers={**UA, 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.headers.get('x-goog-generation'), r.headers.get_all('x-goog-hash') or []


def _md5_b64(b):
    return base64.b64encode(hashlib.md5(b).digest()).decode()


def _cache_file(path):
    return CACHE / (hashlib.sha256(path.encode()).hexdigest()[:24] + '.bin')


def _fetch(path, pin):
    gen, sha = pin.split()
    f = _cache_file(path)
    if not f.exists():
        b, _, _ = _download(path, gen)
        CACHE.mkdir(exist_ok=True)
        f.write_bytes(b)
    b = f.read_bytes()
    if hashlib.sha256(b).hexdigest() != sha:
        raise RuntimeError(f'{path}: SHA-256 does not match the manifest (delete {f} and retry)')
    if b[:2] == b'\x1f\x8b':
        b = gzip.decompress(b)
    return json.loads(b)


def _manifest():
    return json.loads(MANIFEST.read_text())


def _load_all(paths):
    man = _manifest()
    missing = [p for p in paths if _key(p) not in man]
    if missing:
        raise KeyError(f'{len(missing)} files not in the manifest, e.g. {missing[0]}')
    with ThreadPoolExecutor(8) as ex:
        return dict(zip(paths, ex.map(lambda p: _fetch(p, man[_key(p)]), paths)))


def pin():
    """Download every file in _all_paths() at its current generation and write the manifest
    (the download's MD5 is checked against the bucket's before its SHA-256 is recorded)."""
    def one(p):
        b, gen, hashes = _download(p)
        md5 = [h[4:] for h in hashes if h.startswith('md5=')]
        if not md5 or md5[0] != _md5_b64(b):
            raise RuntimeError(f'{p}: MD5 of the download does not match the bucket')
        CACHE.mkdir(exist_ok=True)
        _cache_file(p).write_bytes(b)
        return _key(p), f'{gen} {hashlib.sha256(b).hexdigest()}'
    with ThreadPoolExecutor(8) as ex:
        man = dict(ex.map(one, _all_paths()))
    text = '{\n' + ',\n'.join(f'"{k}": "{v}"' for k, v in sorted(man.items())) + '\n}\n'
    MANIFEST.write_bytes(text.encode())
    print(f'pinned {len(man)} files')


def _derived(name, models, build):
    """Parsed results are cached as .npz beside the downloads, keyed by the manifest and the
    model list, so that later loads take a second instead of a minute."""
    tag = hashlib.sha256((MANIFEST.read_text() + name + '|'.join(models)).encode()).hexdigest()[:16]
    f = CACHE / f'{name}-{tag}.npz'
    if f.exists():
        z = np.load(f, allow_pickle=False)
        qid = [tuple(x.split('\t')) for x in z['qid']]
        conf = z['confidence'] if 'confidence' in z.files else None
        return Results(list(z['models']), list(z['subjects']), qid, z['correct'], conf)
    r = build()
    arrays = dict(models=np.array(r.models), subjects=np.array(r.subjects),
                  qid=np.array(['\t'.join(q) for q in r.qid]), correct=r.correct)
    if r.confidence is not None:
        arrays['confidence'] = r.confidence
    CACHE.mkdir(exist_ok=True)
    np.savez_compressed(f, **arrays)
    return r


def _stat(entry, name):
    """Mean of HELM statistic `name` for one per-instance entry, unperturbed inputs only."""
    for s in entry['stats']:
        n = s['name']
        if n['name'] == name and not n.get('perturbation'):
            return n['split'], s['mean']
    return None, None


class Results:
    def __init__(self, models, subjects, qid, correct, confidence=None):
        self.models, self.subjects, self.qid = models, subjects, qid
        self.cluster = np.array([subjects.index(s) for s, _ in qid])
        self.correct, self.confidence = correct, confidence

    def score(self, model):
        row = self.correct[self.models.index(model)]
        return row if row.ndim == 1 else row[0]


def _instance_key(iid):
    return int(iid[2:]) if iid.startswith('id') and iid[2:].isdigit() else iid


def mmlu(models=None):
    models = list(models or MMLU_MODELS)
    return _derived('mmlu', models, lambda: _mmlu(models))


def classic(models=None):
    models = list(models or CLASSIC_MODELS)
    return _derived('classic', models, lambda: _classic(models))


def _mmlu(models):
    files = _load_all([_mmlu_path(m, s) for m in models for s in MMLU_SUBJECTS])
    qid, rows = [], {m: [] for m in models}
    for s in MMLU_SUBJECTS:
        per = {}
        for m in models:
            d = {}
            for e in files[_mmlu_path(m, s)]:
                split, v = _stat(e, 'exact_match')
                if split == 'test' and e['train_trial_index'] == 0:
                    d[e['instance_id']] = v
            per[m] = d
        ids = sorted(per[models[0]], key=_instance_key)
        for m in models:
            if set(per[m]) != set(ids):
                raise RuntimeError(f'{m} {s}: question set differs from {models[0]}')
            rows[m].extend(per[m][i] for i in ids)
        qid.extend((s, i) for i in ids)
    correct = np.array([rows[m] for m in models], dtype=np.uint8)
    return Results(models, list(MMLU_SUBJECTS), qid, correct)


def _classic(models):
    files = _load_all([_classic_path(m, s) for m in models for s in CLASSIC_SUBJECTS])
    qid = []
    cor = {m: [[], [], []] for m in models}
    conf = {m: [[], [], []] for m in models}
    for s in CLASSIC_SUBJECTS:
        per = {}
        for m in models:
            d = {}
            for e in files[_classic_path(m, s)]:
                split, v = _stat(e, 'exact_match')
                _, p = _stat(e, 'max_prob')
                if split == 'test':
                    d[(e['instance_id'], e['train_trial_index'])] = (v, p)
            per[m] = d
        ids = sorted({i for i, _ in per[models[0]]}, key=_instance_key)
        for m in models:
            for t in range(3):
                for i in ids:
                    v, p = per[m][(i, t)]
                    cor[m][t].append(v)
                    conf[m][t].append(p)
        qid.extend((s, i) for i in ids)
    correct = np.array([cor[m] for m in models], dtype=np.uint8)
    confidence = np.array([conf[m] for m in models], dtype=float)
    return Results(models, list(CLASSIC_SUBJECTS), qid, correct, confidence)


if __name__ == '__main__':
    if '--pin' in sys.argv:
        pin()
    r = mmlu()
    print('mmlu', r.correct.shape, 'clusters', len(r.subjects))
    for m, row in zip(r.models, r.correct):
        print(f'  {m:40s} {row.mean():.4f}')
    c = classic()
    print('classic', c.correct.shape)
    for m, row, p in zip(c.models, c.correct, c.confidence):
        print(f'  {m:40s} acc {row[0].mean():.4f}  mean max_prob {p[0].mean():.4f}')
