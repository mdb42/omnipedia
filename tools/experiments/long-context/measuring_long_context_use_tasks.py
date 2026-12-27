"""Seeded generators for the long-context tasks of measuring-long-context-use.

Seven tasks, each built to a target prompt length in tokens (counted with the Qwen2.5 tokenizer, chat template
included). They follow the task families of RULER (Hsieh et al., 2024, Section 3 and Appendix B, D) in our own
construction; where a parameter differs from RULER's it is said below.

    niah     single needle in Paul Graham essays (Kamradt, 2023; RULER's "vanilla NIAH"): one key, one 7-digit value
    mk_niah  multi-key: four needles with different keys in the essays, one asked for (three hard distractors)
    mv_niah  multi-value: four needles with the same key, all four values asked for
    mq_niah  multi-query: four needles with different keys, all four asked for
    vt       variable tracking: one chain of four hops (five names) in repeated noise sentences, one demonstration
    cwe      common words extraction: ten words 12 times each among words that appear 3 times (RULER: 30 and 3)
    qa       SQuAD v1.1 question with its paragraph among paragraphs of other articles (RULER's single-hop QA)

Every random choice is drawn from numpy.random.default_rng((seed, task_id, length, index)), so an example is fixed by
those four numbers and can be rebuilt. The prompt text is never stored; the run records the recipe and the output.
"""
import json
import re
import string
from pathlib import Path

import numpy as np

CACHE = Path.home() / 'venvs' / 'long-context' / 'cache'
PG_DIR = CACHE / 'pg'                  # Paul Graham essays from Kamradt's repository at commit 7ffcec17ea (6 Dec 2023)
SQUAD_FILE = CACHE / 'squad_v1.1_validation.json'

TASKS = ['niah', 'mk_niah', 'mv_niah', 'mq_niah', 'vt', 'cwe', 'qa']
TASK_ID = {t: i for i, t in enumerate(TASKS)}
# Generation budgets (new tokens). The first run used 16/16/48/48/32/48/24/24; those budgets cut off many multi-value,
# multi-query and common-words answers (see README), so every task but the single needle was rerun with these. The first
# run's answers are kept as runs-<model>-budget1.jsonl.gz and compared by the analysis script.
MAX_NEW_FIRST = {'niah': 16, 'mk_niah': 16, 'mv_niah': 48, 'mq_niah': 48, 'vt': 32, 'cwe': 48, 'qa': 24, 'qa_closed': 24}
MAX_NEW = {'niah': 16, 'mk_niah': 32, 'mv_niah': 128, 'mq_niah': 128, 'vt': 64, 'cwe': 160, 'qa': 64, 'qa_closed': 64}

NOISE = 'The grass is green. The sky is blue. The sun is yellow. Here we go. There and back again.'
NUM_TEMPLATE = 'One of the special magic numbers for {key} is: {value}.'
INTRO = ('Some special magic numbers are hidden within the following text. Make sure to memorize it. '
         'I will quiz you about the numbers afterwards.')


def rng_for(seed, task, length, index):
    return np.random.default_rng([seed, TASK_ID.get(task, 99), length, index])


# ---------------------------------------------------------------- shared resources

_essay_sentences = None
_vocab = None
_squad = None


def essay_sentences():
    """The essays split into sentences, in file order (sorted names), as a fixed list."""
    global _essay_sentences
    if _essay_sentences is None:
        text = ' '.join(p.read_text(encoding='utf-8', errors='replace') for p in sorted(PG_DIR.glob('*.txt'))
                        if p.name != 'list.txt')
        text = re.sub(r'\s+', ' ', text)
        _essay_sentences = [s for s in re.split(r'(?<=[.!?])\s', text) if s]
    return _essay_sentences


def vocab():
    """Lowercase alphabetic words of 4 to 9 letters from the essays, sorted: the word list for keys and CWE."""
    global _vocab
    if _vocab is None:
        words = set()
        for s in essay_sentences():
            for w in re.findall(r'[A-Za-z]+', s):
                if 4 <= len(w) <= 9 and w.islower():
                    words.add(w)
        _vocab = sorted(words)
    return _vocab


def squad():
    """SQuAD v1.1 validation as a list of (title, context, question, answers), and the list of contexts."""
    global _squad
    if _squad is None:
        d = json.loads(SQUAD_FILE.read_text(encoding='utf-8'))
        qs, ctxs = [], []
        for art in d['data']:
            for para in art['paragraphs']:
                ci = len(ctxs)
                ctxs.append((art['title'], para['context']))
                for qa in para['qas']:
                    answers = sorted({a['text'] for a in qa['answers']})
                    qs.append((ci, qa['question'], answers))
        _squad = (qs, ctxs)
    return _squad


def magic_number(rng):
    return str(int(rng.integers(1_000_000, 10_000_000)))


def distinct_keys(rng, n):
    v = vocab()
    idx = rng.choice(len(v), size=n, replace=False)
    return [v[i] for i in idx]


# ---------------------------------------------------------------- prompt assembly

class Builder:
    """Turns a task body into the chat prompt and measures it in tokens."""

    def __init__(self, tokenizer):
        self.tok = tokenizer

    def prompt(self, user, prefix):
        chat = self.tok.apply_chat_template([{'role': 'user', 'content': user}], tokenize=False,
                                            add_generation_prompt=True)
        return chat + prefix

    def ntok(self, text):
        return len(self.tok(text, add_special_tokens=False)['input_ids'])


_sent_tok = {}


def fill_sentences(builder, sentences_source, budget_tokens, rng=None, start=None):
    """Consecutive sentences from the source, starting at a seeded offset, whose summed token counts (each sentence
    with its leading space) stay within the budget. The exact prompt length is checked afterwards by fit()."""
    src = sentences_source
    key = id(src)
    if key not in _sent_tok:
        enc = builder.tok([' ' + s for s in src], add_special_tokens=False)['input_ids']
        _sent_tok[key] = np.array([len(e) for e in enc])
    counts = _sent_tok[key]
    if start is None:
        start = int(rng.integers(0, len(src)))
    out, used, i = [], 0, start
    while True:
        n = int(counts[i % len(src)])
        if used + n > budget_tokens:
            break
        out.append(src[i % len(src)])
        used += n
        i += 1
    return out


def insert_at_depths(sentences, needles, depths):
    """Insert each needle at a sentence boundary: before sentence round(depth * n) of the n haystack sentences,
    as Kamradt's tester backs up to the previous period. Returns the new list and each needle's depth as that
    boundary's fraction of n (0 = first, 1 = last)."""
    n0 = len(sentences)
    pos = [int(round(d * n0)) for d in depths]
    out = []
    for i in range(n0 + 1):
        for j in range(len(needles)):
            if pos[j] == i:
                out.append(needles[j])
        if i < n0:
            out.append(sentences[i])
    return out, [p / max(1, n0) for p in pos]


def fit(builder, make, target, lo=0, hi=None):
    """Find the largest size parameter s with ntok(make(s)) <= target by bisection; make(s) returns (prompt, meta)."""
    if hi is None:
        hi = 4 * target
    best = make(lo)
    if builder.ntok(best[0]) > target:
        return best
    while lo < hi:
        mid = (lo + hi + 1) // 2
        cand = make(mid)
        if builder.ntok(cand[0]) <= target:
            lo, best = mid, cand
        else:
            hi = mid - 1
    return best


# ---------------------------------------------------------------- the tasks

def build(task, builder, seed, length, index):
    """Return dict(prompt, answers, scoring, meta). scoring: 'all' (fraction of answers present) or 'part' (any)."""
    # the closed-book QA example uses the QA example's generator, so it asks the same question (a paired baseline)
    rng = rng_for(seed, 'qa' if task == 'qa_closed' else task, length, index)
    if task in ('niah', 'mk_niah', 'mv_niah', 'mq_niah'):
        return _niah(task, builder, rng, length)
    if task == 'vt':
        return _vt(builder, rng, length)
    if task == 'cwe':
        return _cwe(builder, rng, length)
    if task in ('qa', 'qa_closed'):
        return _qa(task, builder, rng, length)
    raise ValueError(task)


def _niah(task, builder, rng, length):
    nkeys = {'niah': 1, 'mk_niah': 4, 'mv_niah': 1, 'mq_niah': 4}[task]
    nvals = 4 if task == 'mv_niah' else nkeys
    keys = distinct_keys(rng, nkeys)
    values = []
    while len(values) < nvals:
        v = magic_number(rng)
        if v not in values:
            values.append(v)
    if task == 'mv_niah':
        needle_keys = keys * 4
    else:
        needle_keys = keys
    needles = [NUM_TEMPLATE.format(key=k, value=v) for k, v in zip(needle_keys, values)]
    depths = [float(rng.uniform(0, 1)) for _ in needles]
    if task == 'niah':
        asked, answers = keys[0], [values[0]]
        q = f'What is the special magic number for {asked} mentioned in the provided text?'
        prefix = f'The special magic number for {asked} mentioned in the provided text is'
    elif task == 'mk_niah':
        target = int(rng.integers(0, 4))
        asked, answers = keys[target], [values[target]]
        q = f'What is the special magic number for {asked} mentioned in the provided text?'
        prefix = f'The special magic number for {asked} mentioned in the provided text is'
    elif task == 'mv_niah':
        asked, answers = keys[0], list(values)
        q = f'What are all the special magic numbers for {asked} mentioned in the provided text?'
        prefix = f'The special magic numbers for {asked} mentioned in the provided text are'
    else:
        asked, answers = ', '.join(keys[:3]) + ', and ' + keys[3], list(values)
        q = f'What are all the special magic numbers for {asked} mentioned in the provided text?'
        prefix = f'The special magic numbers for {asked} mentioned in the provided text are'
    start = int(rng.integers(0, len(essay_sentences())))

    def make(budget):
        hay = fill_sentences(builder, essay_sentences(), budget, start=start)
        body, actual = insert_at_depths(hay, needles, depths)
        user = INTRO + '\n' + ' '.join(body) + '\n' + q
        return builder.prompt(user, prefix), {'depths': actual}

    p, meta = fit(builder, make, length, hi=length)
    meta.update(keys=keys, asked=asked)
    return {'prompt': p, 'answers': answers, 'scoring': 'all', 'meta': meta}


def _var_name(rng):
    return ''.join(rng.choice(list(string.ascii_uppercase), size=5))


def _vt_chain(rng, hops=4):
    names = []
    while len(names) < hops + 1:
        n = _var_name(rng)
        if n not in names:
            names.append(n)
    value = str(int(rng.integers(10000, 100000)))
    stmts = [f'VAR {names[0]} = {value}'] + [f'VAR {names[i + 1]} = {names[i]}' for i in range(hops)]
    return names, value, stmts


def _vt_body(stmts, n_noise, positions):
    """Noise sentences with the statements inserted at the given (sorted) noise indices, in chain order."""
    parts = []
    k = 0
    for i in range(n_noise):
        while k < len(stmts) and positions[k] == i:
            parts.append(stmts[k] + '.')
            k += 1
        parts.append(NOISE)
    while k < len(stmts):
        parts.append(stmts[k] + '.')
        k += 1
    return ' '.join(parts)


def _vt(builder, rng, length):
    # one demonstration, short and fixed in size (RULER puts one task example before the input, Appendix D)
    d_names, d_value, d_stmts = _vt_chain(rng)
    d_pos = sorted(int(x) for x in rng.integers(0, 6, size=5))
    demo = ('Memorize and track the chain(s) of variable assignment hidden in the following text.\n\n'
            + _vt_body(d_stmts, 6, d_pos)
            + f'\nQuestion: Find all variables that are assigned the value {d_value} in the text above. '
            + f'Answer: According to the chain(s) of variable assignment in the text above, 5 variables are '
            + f'assigned the value {d_value}, they are: ' + ' '.join(d_names))
    names, value, stmts = _vt_chain(rng)
    fracs = sorted(float(x) for x in rng.uniform(0, 1, size=5))
    q = f'Question: Find all variables that are assigned the value {value} in the text above.'
    prefix = (f'Answer: According to the chain(s) of variable assignment in the text above, 5 variables are '
              f'assigned the value {value}, they are:')

    def make(n_noise):
        pos = [min(n_noise, int(f * n_noise)) for f in fracs]
        user = (demo + '\n\nMemorize and track the chain(s) of variable assignment hidden in the following text.\n\n'
                + _vt_body(stmts, n_noise, pos) + '\n' + q)
        return builder.prompt(user, prefix), {'depths': fracs}

    p, meta = fit(builder, make, length, hi=length // 10 + 10)
    meta.update(value=value)
    return {'prompt': p, 'answers': names, 'scoring': 'all', 'meta': meta}


def _cwe(builder, rng, length, n_common=10, f_common=12, f_rare=3):
    v = vocab()
    perm = rng.permutation(len(v))
    common = [v[i] for i in perm[:n_common]]
    rare_pool = [v[i] for i in perm[n_common:]]
    # demonstration: 3 common words x 4 among 6 rare words x 1 (RULER also gives one example, Appendix D)
    d_words = rare_pool[-9:]              # the pool's last words, never reached by the list itself
    d_common, d_rare = d_words[:3], d_words[3:]
    d_list = d_common * 4 + d_rare
    rng.shuffle(d_list)
    demo = ('Below is a numbered list of words. In these words, some appear more often than others. '
            'Memorize the ones that appear most often.\n'
            + ' '.join(f'{i + 1}. {w}' for i, w in enumerate(d_list))
            + '\nQuestion: What are the 3 most common words in the above list? '
            + 'Answer: The top 3 words that appear most often in the list are: ' + ', '.join(d_common))
    order_seed = int(rng.integers(0, 2**31))
    q = f'Question: What are the {n_common} most common words in the above list?'
    prefix = f'Answer: The top {n_common} words that appear most often in the list are:'

    def make(n_rare):
        words = common * f_common + rare_pool[:n_rare] * f_rare
        r = np.random.default_rng(order_seed)
        r.shuffle(words)
        user = (demo + '\n\nBelow is a numbered list of words. In these words, some appear more often than others. '
                'Memorize the ones that appear most often.\n'
                + ' '.join(f'{i + 1}. {w}' for i, w in enumerate(words)) + '\n' + q)
        return builder.prompt(user, prefix), {'n_rare': n_rare}

    p, meta = fit(builder, make, length, hi=length // 6 + 10)
    return {'prompt': p, 'answers': common, 'scoring': 'all', 'meta': meta}


QA_INTRO = ('Answer the question based on the given documents. Only give me the answer and do not output any '
            'other words.')


def _qa(task, builder, rng, length):
    qs, ctxs = squad()
    qi = int(rng.integers(0, len(qs)))
    ci, question, answers = qs[qi]
    gold_title = ctxs[ci][0]
    others = [j for j in rng.permutation(len(ctxs)) if ctxs[j][0] != gold_title][:400]
    prefix = 'Answer:'
    if task == 'qa_closed':
        user = QA_INTRO + '\n\nQuestion: ' + question
        return {'prompt': builder.prompt(user, prefix), 'answers': answers, 'scoring': 'part',
                'meta': {'qi': qi}}
    frac = float(rng.uniform(0, 1))

    def make(n_dist):
        docs = [ctxs[j][1] for j in others[:n_dist]]
        pos = int(round(frac * n_dist))
        docs.insert(pos, ctxs[ci][1])
        body = '\n\n'.join(f'Document {i + 1}:\n{d}' for i, d in enumerate(docs))
        user = (QA_INTRO + '\n\nThe following are given documents.\n\n' + body + '\n\n' + QA_INTRO
                + '\n\nQuestion: ' + question)
        return builder.prompt(user, prefix), {'gold_pos': pos, 'n_docs': n_dist + 1}

    p, meta = fit(builder, make, length, hi=min(len(others), length // 60 + 5))
    meta.update(qi=qi)
    return {'prompt': p, 'answers': answers, 'scoring': 'part', 'meta': meta}


# ---------------------------------------------------------------- scoring (RULER's string match)

def score(output, answers, scoring):
    """RULER's recall-based rule: 'all' = share of references that occur in the output (lowercased);
    'part' = 1 if any reference occurs. Returns a float in [0, 1]."""
    o = output.lower()
    hits = [a.lower() in o for a in answers]
    if scoring == 'all':
        return sum(hits) / len(hits)
    return float(any(hits))


def strict_first_number(output, answer):
    """A stricter rule for single-answer needle tasks: the first 7-digit number in the output is the answer."""
    m = re.search(r'\d{7}', output)
    return float(bool(m) and m.group(0) == answer)
