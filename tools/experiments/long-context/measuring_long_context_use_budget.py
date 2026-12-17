"""Which answers of the first run (runs-<model>-budget1.jsonl.gz) hit their generation budget.

The first run gave each task a small budget of new tokens (MAX_NEW_FIRST in measuring_long_context_use_tasks.py). This
counts, per model and task, the answers whose decoded output re-tokenizes to at least the budget less one token (so the
model was still writing when generation stopped), and how many of those scored below 1. Needs the Qwen tokenizer (the
three models share it), so run it with the experiment's environment; no GPU. Writes budget1-truncation.json.

    python measuring_long_context_use_budget.py
"""
import gzip
import json
from pathlib import Path

from transformers import AutoTokenizer

from measuring_long_context_use_tasks import MAX_NEW_FIRST

DATA = Path(__file__).resolve().parent / 'data' / 'measuring-long-context-use'


def main():
    tok = AutoTokenizer.from_pretrained('Qwen/Qwen2.5-0.5B-Instruct', revision='7ae557604adf67be50417f59c2c2f167def9a775')
    out = {}
    for m in ['0.5b', '1.5b', '3b']:
        res = {}
        with gzip.open(DATA / f'runs-{m}-budget1.jsonl.gz', 'rt', encoding='utf-8') as f:
            for line in f:
                r = json.loads(line)
                if r['index'] != 0:
                    continue
                k = len(tok(r['output'], add_special_tokens=False)['input_ids'])
                c = res.setdefault(r['task'], {'answers': 0, 'at_budget': 0, 'at_budget_and_wrong': 0})
                c['answers'] += 1
                if k >= MAX_NEW_FIRST[r['task']] - 1:
                    c['at_budget'] += 1
                    c['at_budget_and_wrong'] += r['score'] < 1
        out[m] = res
        print(m, {t: (c['at_budget'], c['at_budget_and_wrong'], c['answers']) for t, c in res.items()})
    (DATA / 'budget1-truncation.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
