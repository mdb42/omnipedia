"""Check a running vLLM server from Windows: one request, then N concurrent ones for throughput.

    python tools/vllm/check.py [--port 8000] [--n 64]

Standard library only, so any Python works.
"""
import argparse
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', default='8000')
    ap.add_argument('--n', type=int, default=64)
    a = ap.parse_args()
    base = f'http://127.0.0.1:{a.port}/v1'
    with urllib.request.urlopen(base + '/models', timeout=10) as r:
        model = json.load(r)['data'][0]['id']
    print('model', model)

    def ask(q):
        return post(base + '/chat/completions', {
            'model': model, 'temperature': 0, 'max_tokens': 128, 'seed': 0,
            'messages': [{'role': 'user', 'content': q}]})

    r = ask('In two sentences, what does reciprocal rank fusion do?')
    print(r['choices'][0]['message']['content'].strip())
    qs = [f'Give one fact about the number {i}.' for i in range(a.n)]
    t0 = time.time()
    with ThreadPoolExecutor(a.n) as ex:
        rs = list(ex.map(ask, qs))
    dt = time.time() - t0
    toks = sum(x['usage']['completion_tokens'] for x in rs)
    print(f'{a.n} concurrent requests: {toks} tokens in {dt:.1f} s = {toks / dt:.0f} tok/s')


if __name__ == '__main__':
    main()
