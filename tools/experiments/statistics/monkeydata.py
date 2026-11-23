"""Repeated-sampling data for `pass-at-k`: the GSM8K part of Brown et al.'s (2024) "Monkey Business".
Shared module, not run on its own (python monkeydata.py rebuilds the cache and prints a summary).
Standard library only; runs under either Python.

Source: Hugging Face dataset ScalingIntelligence/monkey_business (MIT licence), pinned at revision
a9f8f73bcd6948a57ed922cba4e48062ef95f553. Three files, checked by SHA-256 (the hashes are the files'
Git LFS object ids at that revision):
    GSM8K_Llama-3-8B-Instruct.json   367,281,014 bytes  0e334c70...ed65
    GSM8K_Llama-3-70B-Instruct.json  333,467,388 bytes  22ff8a36...b62c
    MATH_Llama-3-8B-Instruct.json    686,824,939 bytes  e2ebc4e3...04b3
Each GSM8K file holds 127 GSM8K test problems (the dataset card: 128 sampled, one with a wrong reference
answer omitted) and, per problem, 10,000 samples drawn at temperature 0.6 with five few-shot examples
drawn per problem, the sample texts and a published correctness flag per sample (`is_corrects`). The MATH
file holds 128 MATH test problems with 10,000 samples each (temperature 0.6, a fixed five-shot prompt);
only its correctness flags are used (key 'MATH-8B': n and c per problem, no answer groups, because MATH's
answers need symbolic comparison to be grouped).

The raw files (1.4 GB) are downloaded once into <system temp>/monkey-business and are never committed.
What the articles need is reduced to counts and saved in data/gsm8k-monkey-counts.json (committed,
small), so later runs do not need the raw files:
  for each model and problem: n (10,000), c = the number of samples flagged correct, `none` = the
  number of samples with no extractable final answer, and `wrong` = the sizes of the groups of
  identical wrong final answers, largest first.

Answer extraction for the vote: the text after '#### ' (an optional '$' allowed), the regular expression
   #### \\$?\\s*(-?[0-9][0-9.,]*)
with commas removed, a trailing period dropped and the result read as a number. A sample flagged
correct is a vote for the correct answer, whatever its text. With this rule the extracted answer equals
the reference answer exactly when the published flag says correct, for all 2,540,000 samples but one
(an 8B sample flagged correct whose answer reads 25.01 against a reference of 25; it is counted as
correct, following the flag).

    import monkeydata
    d = monkeydata.load()          # {'8B': [problem, ...], '70B': [...]}; problem = dict(n, c, none, wrong)
"""
import hashlib
import json
import os
import re
import tempfile
import urllib.request
from pathlib import Path

REVISION = 'a9f8f73bcd6948a57ed922cba4e48062ef95f553'
FILES = {
    '8B': ('GSM8K_Llama-3-8B-Instruct.json', 367281014,
           '0e334c7010a2eb39ab0aaf38cdd196da0b6219a95fd69f82d35b8f51e46ed765'),
    '70B': ('GSM8K_Llama-3-70B-Instruct.json', 333467388,
            '22ff8a363d5a5b8ea5a6c299285d8f615ec32b9c1fe08e8253cc1a6c9c7c323f'),
    'MATH-8B': ('MATH_Llama-3-8B-Instruct.json', 686824939,
                'e2ebc4e3ff3fa3ae2c58274f839b63447aafca157c70482352a6ae279bad04b3'),
}
URL = 'https://huggingface.co/datasets/ScalingIntelligence/monkey_business/resolve/{rev}/{name}'
CACHE = Path(tempfile.gettempdir()) / 'monkey-business'
COUNTS = Path(__file__).resolve().parent / 'data' / 'gsm8k-monkey-counts.json'

ANSWER = re.compile(r'#### \$?\s*(-?[0-9][0-9.,]*)')
REFERENCE = re.compile(r'#### (-?[0-9.,]+)')


def norm(text):
    """The numeric value of an extracted answer string, as a canonical string, or None."""
    t = text.replace(',', '').rstrip('.')
    try:
        return repr(float(t))
    except ValueError:
        return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def raw_path(model):
    name, size, digest = FILES[model]
    path = CACHE / name
    if not path.exists() or path.stat().st_size != size:
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(URL.format(rev=REVISION, name=name),
                                     headers={'User-Agent': 'research-client'})
        with urllib.request.urlopen(req) as r, open(path, 'wb') as f:
            while True:
                block = r.read(1 << 20)
                if not block:
                    break
                f.write(block)
    got = sha256(path)
    assert got == digest, f'{name}: SHA-256 {got} does not match the pinned {digest}'
    return path


def reduce_model(model):
    """Counts per problem from the raw file, and the number of samples whose extracted answer disagrees
    with the published flag."""
    with open(raw_path(model), encoding='utf-8') as f:
        problems = json.load(f)
    out, conflicts = [], 0
    for p in problems:
        ref = norm(REFERENCE.search(p['gt_answer']).group(1))
        assert len(p['samples']) == len(p['is_corrects']) == 10000
        c = none = 0
        groups = {}
        for s, ok in zip(p['samples'], p['is_corrects']):
            m = ANSWER.search(s)
            a = norm(m.group(1)) if m else None
            if (a == ref) != bool(ok):
                conflicts += 1
            if ok:
                c += 1
            elif a is None:
                none += 1
            else:
                groups[a] = groups.get(a, 0) + 1
        out.append({'n': 10000, 'c': c, 'none': none,
                    'wrong': sorted(groups.values(), reverse=True)})
    return out, conflicts


def build():
    data = {'source': f'huggingface.co/datasets/ScalingIntelligence/monkey_business@{REVISION}',
            'files': {m: FILES[m][0] for m in FILES}, 'conflicts': {}}
    for model in FILES:
        if model == 'MATH-8B':
            with open(raw_path(model), encoding='utf-8') as f:
                problems = json.load(f)
            assert all(len(p['is_corrects']) == 10000 for p in problems)
            data[model] = [{'n': 10000, 'c': sum(bool(x) for x in p['is_corrects'])} for p in problems]
            continue
        probs, conflicts = reduce_model(model)
        data[model] = probs
        data['conflicts'][model] = conflicts
    COUNTS.parent.mkdir(exist_ok=True)
    with open(COUNTS, 'w', encoding='utf-8') as f:
        json.dump(data, f, separators=(',', ':'))
    return data


def load():
    if not COUNTS.exists():
        build()
    with open(COUNTS, encoding='utf-8') as f:
        data = json.load(f)
    assert data['conflicts'] == {'8B': 1, '70B': 0}, data['conflicts']
    assert len(data['MATH-8B']) == 128
    for model in ('8B', '70B'):
        assert len(data[model]) == 127
        for p in data[model]:
            assert p['c'] + p['none'] + sum(p['wrong']) == p['n'] == 10000
    return data


if __name__ == '__main__':
    d = build()
    for model in FILES:
        cs = [p['c'] for p in d[model]]
        print(model, 'problems', len(cs), 'unsolved in 10,000:', sum(c == 0 for c in cs),
              'mean c/n', sum(cs) / (10000 * len(cs)), 'conflicts', d['conflicts'].get(model),
              'distinct wrong groups', sum(len(p.get('wrong', [])) for p in d[model]))
    print('counts file bytes', COUNTS.stat().st_size)
