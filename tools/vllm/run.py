"""Run vLLM in WSL from Windows, holding the shared GPU lock for as long as it runs.

    python tools/vllm/run.py serve qwen3-4b-instruct-2507 [--port 8000] [-- extra vllm serve args]
    python tools/vllm/run.py script path/to/script.py [script args]
    python tools/vllm/run.py path qwen2.5-1.5b-instruct      # print the model's pinned snapshot path in WSL

`serve` starts vLLM's OpenAI-compatible server on 127.0.0.1 (WSL forwards it to Windows, so clients use
http://127.0.0.1:PORT/v1; `localhost` costs about 2 s a request in IPv6 fallback) with the model's pinned snapshot, served under its short name. `script` runs a Python file
with the vLLM environment; inside, give `LLM(model=...)` the path from `path` (or `snapshot()` below). Both run with
HF_HUB_OFFLINE=1: models come only from the WSL cache, never the network. The GPU lock (`gpulock.py` of the
long-context experiments) is taken first and released when vLLM exits, so vLLM and the transformers scripts take
turns on the 16 GB card. Setup: README.md here.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'experiments' / 'long-context'))
from gpulock import gpu  # noqa: E402

DISTRO = os.environ.get('VLLM_WSL_DISTRO', 'Ubuntu')
MODELS = json.loads((HERE / 'models.json').read_text(encoding='utf-8'))


def wsl_home(_cache=[]):
    """The WSL user's home folder, asked of WSL once (kept out of the code, which is public)."""
    if not _cache:
        out = subprocess.run(['wsl.exe', '-d', DISTRO, '-e', 'sh', '-c', 'printf %s "$HOME"'],
                             capture_output=True, text=True, check=True).stdout.strip()
        _cache.append(out)
    return _cache[0]


def python_path():
    return os.environ.get('VLLM_WSL_PYTHON') or wsl_home() + '/venvs/vllm/bin/python'


def hf_hub():
    return os.environ.get('VLLM_WSL_HF_HUB') or wsl_home() + '/.cache/huggingface/hub'


def snapshot(name):
    m = MODELS[name]
    return f"{hf_hub()}/models--{m['repo'].replace('/', '--')}/snapshots/{m['revision']}"


def wsl_path(p):
    p = Path(p).resolve()
    return f'/mnt/{p.drive[0].lower()}' + p.as_posix()[2:]


def wsl(args, who):
    cmd = ['wsl.exe', '-d', DISTRO, '--cd', '~', '-e', 'env', 'HF_HUB_OFFLINE=1', 'TRANSFORMERS_OFFLINE=1',
           'VLLM_NO_USAGE_STATS=1', 'DO_NOT_TRACK=1', *args]
    with gpu(who):
        return subprocess.call(cmd)


def main(argv):
    if len(argv) < 2 or argv[0] not in ('serve', 'script', 'path'):
        print(__doc__)
        return 2
    if argv[0] == 'path':
        print(snapshot(argv[1]))
        return 0
    if argv[0] == 'script':
        return wsl([python_path(), wsl_path(argv[1]), *argv[2:]], f'vllm script {Path(argv[1]).name}')
    name, rest = argv[1], argv[2:]
    if name not in MODELS:
        print(f'unknown model {name}; known: {", ".join(MODELS)}')
        return 2
    port = '8000'
    if rest[:1] == ['--port']:
        port, rest = rest[1], rest[2:]
    if rest[:1] == ['--']:
        rest = rest[1:]
    vllm = python_path().rsplit('/', 1)[0] + '/vllm'
    return wsl([vllm, 'serve', snapshot(name), '--served-model-name', name, '--host', '127.0.0.1', '--port', port,
                '--seed', '0', '--enable-prefix-caching', *rest], f'vllm serve {name}')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
