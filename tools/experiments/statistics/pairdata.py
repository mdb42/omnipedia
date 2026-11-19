"""Pairwise preference data for `rating-models-from-pairwise-comparisons` (unit Statistics of Model
Evaluation). Shared module, not run except to fetch. Standard library only; either Python.

Source
------
MT-bench human judgments (Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot
Arena", arXiv:2306.05685): Hugging Face dataset `lmsys/mt_bench_human_judgments`, licence CC BY 4.0,
not gated. Answers of six models (GPT-4, GPT-3.5, Claude-v1, Vicuna-13B, Alpaca-13B, LLaMA-13B) to
the 80 MT-bench questions, compared in pairs. Split `human`: 3,355 votes by expert judges (mostly
graduate students, per the paper); split `gpt4_pair`: 2,400 votes by GPT-4 as a pairwise judge.

The dataset is stored as Parquet, which neither of the site's Python environments can read, so the
rows are fetched as JSON from the Hugging Face datasets-server (`/rows`, 100 rows per request) and
only the six fields used here are kept: question_id, model_a, model_b, winner, judge, turn. The
conversations themselves are not stored. Pinning: the fetch first checks that the dataset's current
revision is REVISION (Hugging Face API), and the kept rows, written as sorted tab-separated text,
must have the SHA-256 in SHA256 (both recorded on the first fetch, 2026-11-18). The cache lives in
<system temp>/mt-bench-judgments/<split>.tsv; nothing is committed.

API
---
    votes('human')      # list of Vote(question_id, model_a, model_b, winner, judge, turn)
    MODELS              # the six model names as the dataset spells them
"""
import hashlib
import json
import tempfile
import time
import urllib.parse
import urllib.request
from collections import namedtuple
from pathlib import Path

DATASET = 'lmsys/mt_bench_human_judgments'
REVISION = 'f7d2896d2cc5d80f8b55c2bbc722613555233c25'
ROWS = {'human': 3355, 'gpt4_pair': 2400}
SHA256 = {
    'human': '2b0dc43cadcf11ffffdc7bb87355a7a4b0df58ce428de2fd318dcc31320735ed',
    'gpt4_pair': 'e4bfa7145b3f7741d21211e4cbacf58dd7489a211387c0364322ba638431ffcc',
}
FIELDS = ('question_id', 'model_a', 'model_b', 'winner', 'judge', 'turn')
CACHE = Path(tempfile.gettempdir()) / 'mt-bench-judgments'
UA = {'User-Agent': 'python-urllib'}
MODELS = ['gpt-4', 'claude-v1', 'gpt-3.5-turbo', 'vicuna-13b-v1.2', 'alpaca-13b', 'llama-13b']

Vote = namedtuple('Vote', FIELDS)


def _get(url):
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:
            if attempt == 7:
                raise
            time.sleep(10 * (attempt + 1))


def _check_revision():
    sha = _get(f'https://huggingface.co/api/datasets/{DATASET}')['sha']
    if sha != REVISION:
        raise RuntimeError(f'{DATASET} is now at revision {sha}, not the pinned {REVISION}')


def _fetch(split):
    _check_revision()
    lines = []
    for off in range(0, ROWS[split], 100):
        q = urllib.parse.urlencode({'dataset': DATASET, 'config': 'default', 'split': split,
                                    'offset': off, 'length': 100})
        d = _get(f'https://datasets-server.huggingface.co/rows?{q}')
        for r in d['rows']:
            row = r['row']
            lines.append('\t'.join(str(row[f]) for f in FIELDS))
        time.sleep(3)
    if len(lines) != ROWS[split]:
        raise RuntimeError(f'{split}: fetched {len(lines)} rows, expected {ROWS[split]}')
    return '\n'.join(sorted(lines)) + '\n'


def votes(split='human'):
    path = CACHE / f'{split}.tsv'
    if not path.exists():
        text = _fetch(split)
        CACHE.mkdir(exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
    text = path.read_text(encoding='utf-8')
    got = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if SHA256[split] is not None and got != SHA256[split]:
        raise RuntimeError(f'{path}: SHA-256 {got} differs from the pinned {SHA256[split]}; delete it and retry')
    out = []
    for line in text.splitlines():
        q, a, b, w, j, t = line.split('\t')
        out.append(Vote(int(q), a, b, w, j, int(t)))
    return out


if __name__ == '__main__':
    for split in ROWS:
        v = votes(split)
        text = (CACHE / f'{split}.tsv').read_text(encoding='utf-8')
        print(split, len(v), hashlib.sha256(text.encode('utf-8')).hexdigest())
        print('  winners', sorted({x.winner for x in v}), 'models', sorted({x.model_a for x in v} | {x.model_b for x in v}))
