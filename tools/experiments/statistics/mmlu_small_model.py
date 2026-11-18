"""A small open language model's answer probabilities on a sample of MMLU test questions, for the unit
Statistics of Model Evaluation (articles calibration-and-proper-scoring-rules and
estimating-rare-event-rates). Needs the repository .venv (PyTorch, transformers, huggingface_hub);
NumPy only to load the saved result, so `load()` also works under the system Python.

    python tools/experiments/statistics/mmlu_small_model.py        # run once (about 30 min, 4 threads)

What it computes
----------------
The model is Qwen/Qwen2.5-0.5B (the base model, not the instruct one), pinned at revision
060db6499f32faf8b98477b0a26969ef7d8b9987 (Apache-2.0, not gated). The questions are a simple random
sample of 4,000 of the 14,042 questions of the MMLU test split (Hendrycks et al. 2021; sample_index()
below, seed 20261118), read from the authors' original archive
https://people.eecs.berkeley.edu/~hendrycks/data.tar (SHA-256 pinned below), kept in subject order and
file order. Each question is put to the model zero-shot in the format of the MMLU paper's own code:

    The following are multiple choice questions (with answers) about <subject>.

    <question>
    A. <option>
    B. <option>
    C. <option>
    D. <option>
    Answer:

One forward pass gives the model's next-token distribution over its whole vocabulary after
"Answer:". From it we keep, per question, the natural-log probabilities of the tokens " A", " B",
" C", " D" (the four valid answers) and " E" (a letter that is not an option), and the log of the
total probability of every token that is not one of the four valid letters. Nothing is sampled:
these are exact probabilities of the model's next token (computed in float32), so the probability
that one sampled answer is "E", or is not a valid letter at all, is known for every question.

Output: data/mmlu-qwen2.5-0.5b.npz (float32 log-probabilities, under 200 KB), with arrays (n = 4,000)
    logp      (n, 4)      log P(" A"), ..., log P(" D")
    logp_e    (n,)       log P(" E")
    logp_bad  (n,)       log P(next token is none of " A", " B", " C", " D")
    answer    (n,)       index 0-3 of the correct option
    subject   (n,)       index into SUBJECTS
    ntok      (n,)       prompt length in tokens
"""
import csv
import hashlib
import io
import os
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

import numpy as np

MODEL = 'Qwen/Qwen2.5-0.5B'
REVISION = '060db6499f32faf8b98477b0a26969ef7d8b9987'
MMLU_URL = 'https://people.eecs.berkeley.edu/~hendrycks/data.tar'
MMLU_SHA256 = 'bec563ba4bac1d6aaf04141cd7d1605d7a5ca833e38f994051e818489592989b'
CACHE = Path(tempfile.gettempdir()) / 'mmlu-small-model'
HERE = Path(__file__).resolve().parent
OUT = HERE / 'data' / 'mmlu-qwen2.5-0.5b.npz'
THREADS = 4
LETTERS = ['A', 'B', 'C', 'D']


def _log(*a):
    print(*a, file=sys.stderr, flush=True)


def mmlu_test():
    """[(subject, question, [four options], answer index)] for the 14,042 test questions, subjects
    sorted by name and questions in file order."""
    tar = CACHE / 'data.tar'
    if not tar.exists():
        CACHE.mkdir(exist_ok=True)
        _log('downloading MMLU archive (166 MB)')
        req = urllib.request.Request(MMLU_URL, headers={'User-Agent': 'python-urllib'})
        with urllib.request.urlopen(req, timeout=600) as r:
            tar.write_bytes(r.read())
    h = hashlib.sha256(tar.read_bytes()).hexdigest()
    if h != MMLU_SHA256:
        raise RuntimeError(f'{tar}: SHA-256 {h} does not match {MMLU_SHA256}')
    rows = []
    with tarfile.open(tar) as t:
        names = sorted(m.name for m in t.getmembers()
                       if m.name.startswith('data/test/') and m.name.endswith('_test.csv'))
        for name in names:
            subject = name[len('data/test/'):-len('_test.csv')]
            text = t.extractfile(name).read().decode('utf-8')
            for rec in csv.reader(io.StringIO(text)):
                q, a, b, c, d, ans = rec
                rows.append((subject, q, [a, b, c, d], LETTERS.index(ans.strip())))
    return rows


N_SAMPLE = 4000
SAMPLE_SEED = 20261118


def sample_index(n_all):
    """The questions run: a simple random sample of N_SAMPLE of the 14,042 (without replacement,
    NumPy default_rng(SAMPLE_SEED)), kept in subject and file order. The whole test split would take
    about two hours on four shared CPU threads; the sample keeps one run near half an hour."""
    rng = np.random.default_rng(SAMPLE_SEED)
    return np.sort(rng.choice(n_all, size=N_SAMPLE, replace=False)).tolist()


def prompt(subject, q, opts):
    """The zero-shot prompt of the MMLU paper's evaluation code (hendrycks/test, evaluate.py:
    gen_prompt with no examples, format_subject, format_example). format_subject puts a space before
    every word, so the header has two spaces after "about"; we keep that. The options are used as the
    CSV's text (the original code reads them with pandas, which turns a few numeric options into numbers)."""
    head = 'The following are multiple choice questions (with answers) about {}.\n\n'.format(
        ''.join(' ' + w for w in subject.split('_')))
    body = q + ''.join(f'\n{L}. {o}' for L, o in zip(LETTERS, opts)) + '\nAnswer:'
    return head + body


def run():
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')
    os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(THREADS)
    path = snapshot_download(repo_id=MODEL, revision=REVISION, cache_dir=str(CACHE / 'models'), token=False,
                             allow_patterns=['config.json', 'generation_config.json', 'model.safetensors',
                                             'tokenizer.json', 'tokenizer_config.json', 'vocab.json', 'merges.txt'])
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float32)
    model.eval()
    ids = [tok.encode(' ' + L, add_special_tokens=False) for L in LETTERS + ['E']]
    assert all(len(i) == 1 for i in ids), ids
    ids = [i[0] for i in ids]
    allrows = mmlu_test()
    subjects = sorted({r[0] for r in allrows})
    qidx = sample_index(len(allrows))
    rows = [allrows[i] for i in qidx]
    n = len(rows)
    logp = np.zeros((n, 4), np.float32)
    logp_e = np.zeros(n, np.float32)
    logp_bad = np.zeros(n, np.float32)
    ntok = np.zeros(n, np.int32)
    t0 = time.time()
    # Prompts are processed in batches of similar length, padded on the RIGHT with an attention
    # mask. In a causal model a real token attends only to earlier positions, so padding placed after
    # the last real token cannot change any real token's output; we read the logits at each
    # prompt's own last token. (Checked against one-at-a-time evaluation on the first batch.)
    enc_all = [tok(prompt(s, q, opts), add_special_tokens=False)['input_ids'] for s, q, opts, _ in rows]
    for k, e in enumerate(enc_all):
        ntok[k] = len(e)
    order = np.argsort(ntok, kind='stable')
    BATCH = 16
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    mask4 = torch.ones(model.config.vocab_size, dtype=torch.bool)
    mask4[ids[:4]] = False
    done = 0
    with torch.inference_mode():
        for b0 in range(0, n, BATCH):
            ks = order[b0:b0 + BATCH]
            L = int(ntok[ks].max())
            inp = torch.full((len(ks), L), pad, dtype=torch.long)
            att = torch.zeros((len(ks), L), dtype=torch.long)
            for j, k in enumerate(ks):
                inp[j, :ntok[k]] = torch.tensor(enc_all[k])
                att[j, :ntok[k]] = 1
            logits = model(input_ids=inp, attention_mask=att).logits
            for j, k in enumerate(ks):
                z = logits[j, ntok[k] - 1].float()
                lp = torch.log_softmax(z, dim=-1).double()
                logp[k] = lp[ids[:4]].numpy()
                logp_e[k] = float(lp[ids[4]])
                # log of the total probability of every other token (logsumexp, for accuracy)
                logp_bad[k] = float(torch.logsumexp(lp[mask4[:lp.shape[0]]], dim=0))
                if b0 == 0:      # check the padding argument on the first batch
                    z1 = model(input_ids=torch.tensor([enc_all[k]])).logits[0, -1].float()
                    lp1 = torch.log_softmax(z1, dim=-1).double()
                    assert float((lp1[ids] - lp[ids]).abs().max()) < 1e-3, 'padding changed the output'
            done += len(ks)
            if (b0 // BATCH) % 25 == 0:
                _log(f'{done}/{n}  {time.time() - t0:.0f} s  (length {L})')
    np.savez_compressed(OUT, logp=logp, logp_e=logp_e, logp_bad=logp_bad,
                        answer=np.array([r[3] for r in rows], np.int8),
                        subject=np.array([subjects.index(r[0]) for r in rows], np.int16),
                        ntok=ntok, subjects=np.array(subjects), qidx=np.array(qidx, np.int32))
    _log(f'wrote {OUT} in {time.time() - t0:.0f} s')


class Run:
    """The saved run: r.p (n x 4 probabilities of the four letters, renormalized over the four),
    r.p_raw (unnormalized), r.p_e, r.p_bad, r.answer, r.subject, r.subjects, r.n."""
    def __init__(self, f):
        self.logp = f['logp'].astype(np.float64)
        self.logp_e = f['logp_e'].astype(np.float64)
        self.logp_bad = f['logp_bad'].astype(np.float64)
        self.answer = f['answer'].astype(np.int64)
        self.subject = f['subject'].astype(np.int64)
        self.subjects = [str(s) for s in f['subjects']]
        self.ntok = f['ntok']
        self.n = len(self.answer)
        self.p_raw = np.exp(self.logp)
        self.p = self.p_raw / self.p_raw.sum(axis=1, keepdims=True)
        self.p_e = np.exp(self.logp_e)
        self.p_bad = np.exp(self.logp_bad)


def load():
    with np.load(OUT) as f:
        return Run(f)


if __name__ == '__main__':
    run()
