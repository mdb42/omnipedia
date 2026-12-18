# vLLM in WSL

A local inference server for experiments that only need generated text: many prompts, batched, with prefix caching.
Experiments that need token probabilities, attention, cache reuse under our control or exact per-token timing keep
their pinned transformers scripts (as in `tools/experiments/long-context/`). Owner decision 2026-12-17.

## Use

From Windows, with any Python that has the repository's `tools/` on disk:

    python tools/vllm/run.py serve qwen3-4b-instruct-2507 -- --max-model-len 16384 --gpu-memory-utilization 0.88
    python tools/vllm/check.py                       # one request, then 64 concurrent ones
    python tools/vllm/run.py script my_sweep.py ...  # offline batch: vllm.LLM inside WSL
    python tools/vllm/run.py path qwen2.5-1.5b-instruct

- Clients use `http://127.0.0.1:8000/v1` (OpenAI-compatible: `/chat/completions`, `/completions`, `/models`).
  Not `localhost`: from Windows it tries IPv6 first and adds about 2 s to every request.
- `run.py` takes the GPU lock of `tools/experiments/long-context/gpulock.py` before starting and releases it when
  vLLM exits, so vLLM and the transformers scripts take turns on the 16 GB card. Stop the server with Ctrl+C.
- Models are the pinned revisions in `models.json`, loaded by snapshot path with `HF_HUB_OFFLINE=1`; nothing is
  downloaded. A script run with `script` passes `LLM(model=<path>)`, with the path from `run.py path`, since a
  copied cache has no `refs/main`. Record the model, revision, vLLM version and sampling settings with any result.
- `Qwen/Qwen2.5-3B-Instruct` is under the Qwen Research License (non-commercial research); the others are
  Apache-2.0.
- Greedy decoding (`temperature 0`) is the default for experiments. vLLM batches requests, and batching can change
  floating-point results slightly, so a greedy answer can differ from the transformers scripts' answer or between
  runs at different load. Where exact repeatability matters, run the sweep as one offline `LLM` batch with a fixed
  seed and record the batch size.

## Measured (2026-12-18, RTX 5060 Ti 16 GB, bf16)

| Model | Test | Throughput |
|---|---|---:|
| Qwen2.5-0.5B-Instruct | offline batch, 192 prompts × up to 64 tokens | about 13,300 tokens/s |
| Qwen3-4B-Instruct-2507 | server, 1 request | 46 tokens/s |
| Qwen3-4B-Instruct-2507 | server, 64 concurrent requests | 916 tokens/s |

The first start of a model compiles and captures CUDA graphs (about 2 minutes); later starts reuse the cache in
`~/.cache/vllm` (about 1 minute). With 16k context Qwen3-4B leaves about 4.5 GiB for the KV cache; 32k does not fit
at 0.85 of the card.

## Setup (done 2026-12-18; to repeat on a new machine)

WSL 2 with Ubuntu 26.04 (its Python 3.14 is too new for vLLM, so the environment uses Python 3.12 through `uv`):

    python3 -m venv ~/venvs/tools && ~/venvs/tools/bin/pip install uv
    cd ~/venvs && ~/venvs/tools/bin/uv venv --python 3.12 vllm
    VIRTUAL_ENV=~/venvs/vllm ~/venvs/tools/bin/uv pip install vllm==0.35.0 --torch-backend=auto
    # as root (wsl -u root): Triton compiles small launchers and needs a C compiler
    apt-get install -y build-essential python3-dev

That gave vLLM 0.35.0, torch 2.14.0+cu132, transformers 5.25.1. Models are copied from the Windows cache
(`%USERPROFILE%\.cache\huggingface\hub\models--Qwen--*`) into `~/.cache/huggingface/hub/` in WSL, since reading
from `/mnt/c` is slow. FlashInfer kernels are not installed (vLLM falls back to FlashAttention and its own sampler).
