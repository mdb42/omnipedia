# Long Context and Context Management experiments

Scripts behind the numbers on the library pages of Long Context and Context Management
(`app/content/library/long-context-and-context-management.md`). Local only; `tools/` is not deployed.

The GPU runners need a CUDA environment outside Dropbox (Dropbox locks `__pycache__` files): Python 3.11 with
torch 2.11.0+cu128, transformers 5.23.0, accelerate, sentence-transformers, datasets, numpy and scipy, written
`<venv>` below. They were run on one RTX 5060 Ti (16 GB). Every model is pinned by Hugging Face revision; no paid
API is called. `gpulock.py` serializes GPU work across runners with a byte-range lock on a file beside the venv, so
several experiments can share one card; each runner takes the lock for one block at a time. The analysis scripts
read only the recorded data in `data/<slug>/`, need no GPU, and assert every number their page shows. Figures are
drawn by `tools/figures/<slug>.py` with the system Python.


## long-context-versus-retrieval

Article: `app/content/library/long-context-versus-retrieval.md`. Figures: `tools/figures/long-context-versus-retrieval.py`.

| File | What it does |
|---|---|
| `long_context_versus_retrieval_run.py` | GPU runs. `accuracy --model M`: 30 runs of 40 questions (run for `qwen2.5-3b` only; the 1.5B model enters the timing alone) from Liu et al.'s NQ-Open data (via `../rag/ragdata.py`), each asked of collections of 20, 40, 80 and 160 passages, answered by long-context reading (shared prefix computed once per collection), BM25 top 5, dense top 5 (bge-small-en-v1.5), and Self-Route (dense top 5 with an "unanswerable" option, falling back to the long-context answer); closed-book and oracle once per question. `timing --model M`: prefill time for 512 to 32,000 tokens, a 32-token question after a cached prefix, and time per decoded token, 30 repetitions per length. `tokens`: LC prompt lengths only (no GPU). Resumable; each GPU block holds `gpulock.py` for at most 25 minutes. |
| `long-context-versus-retrieval.py` | Every number on the page: reads `data/long-context-versus-retrieval/`, prints, and checks each shown value against the page (`LCVR_DRAFT=1` reports instead of failing). Also the arithmetic on Xu et al.'s and Li et al.'s tables and the worked problems, asserted. System Python with numpy. |
| `data/long-context-versus-retrieval/runs-<model>.jsonl.gz` | One record per run, collection size and question: answers, correctness, tokens read, retrieved ids, gold position, route decision. |
| `data/long-context-versus-retrieval/perq-<model>.jsonl.gz` | Closed-book and oracle answers, once per question. |
| `data/long-context-versus-retrieval/timing-<model>.jsonl.gz` | One record per repetition and length. |

Models (Hugging Face, pinned): `Qwen/Qwen2.5-3B-Instruct` at `aa8e72537993ba99e69dfaafa59ed015b17504d1` (Qwen Research License, non-commercial research use), `Qwen/Qwen2.5-1.5B-Instruct` at `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` (Apache 2.0), `BAAI/bge-small-en-v1.5` at `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` (MIT). bfloat16, SDPA attention, greedy decoding of at most 32 tokens.

**Attention kernel (applies to every script on this GPU).** With torch 2.11 on the RTX 5060 Ti (sm 12.0), transformers passes `enable_gqa=True` to SDPA for grouped-query models (Qwen2.5: 16 query heads, 2 key-value heads) when there is no mask; the fused flash and memory-efficient kernels refuse unequal head counts, so SDPA falls back to the math kernel, which materializes the n-by-n score matrix. At 8,192 tokens that took 18.3 s and 15.8 GiB, and past that the GPU pages into system memory (Windows does not fail, it slows down). The runner patches `transformers.integrations.sdpa_attention.use_gqa_in_sdpa` to return False, so the keys and values are repeated to 16 heads and the fused kernels run; `check_fused_attention` compares logits on 1,024 tokens with and without the patch at load time (same argmax, maximum difference 0.0938 in bfloat16 logits) and stores the difference in each record's `env`. The runner also empties the allocator's cache before each long-context prefill, because a fragmented cache made one block page to system memory, and it prints peak memory per run (8.7 GiB for the 3B model).

Environment: `C:/Users/mdelb/venvs/long-context/Scripts/python.exe`: Python 3.11.0, torch 2.11.0+cu128, transformers 5.23.0, sentence-transformers 6.3.0, numpy 2.4.6; GPU NVIDIA GeForce RTX 5060 Ti (16 GB). Data: Liu et al.'s repository at commit `29b8a6d0` (downloaded and hash-checked by `../rag/ragdata.py`).

Seeds: run r draws its 40 questions and shuffles each collection with `random.Random(20261216 + r)`; timing lengths are shuffled per repetition with `random.Random(20261216 * 7 + rep)`.

Runtime (RTX 5060 Ti 16 GB, shared with three other writers through `gpulock.py`): accuracy for Qwen2.5-3B, 30 runs at about 6 minutes each (3.3 GPU-hours, plus about 10 minutes for the closed-book and oracle pass); timing, about 1 minute per repetition (30 minutes per model). With diagnosis of the attention kernel, about 5 GPU-hours in all; the wall-clock time was about 14 hours because blocks waited for the lock. The analysis script and the figures take seconds on the CPU.

## measuring-long-context-use

Article: `app/content/library/measuring-long-context-use.md`. Figures: `tools/figures/measuring-long-context-use.py`.

| File | What it does |
|---|---|
| `measuring_long_context_use_tasks.py` | Seeded generators for seven RULER-style tasks of our own construction (single needle, multi-key, multi-value, multi-query, variable tracking, common words, SQuAD QA) plus closed-book QA, each built to a target prompt length in Qwen2.5 tokens, chat template included; RULER's recall-based scoring and a strict first-number rule. An example is fixed by (seed, task, length, index); prompts are never stored. |
| `measuring_long_context_use_run.py` | GPU run: `--model {0.5b,1.5b,3b} --seeds 1-30`. One example per seed, task and length (1k, 2k, 4k, 8k, 16k, 32k tokens), greedy decoding. Resumable; each GPU block holds `gpulock.py` for at most 25 minutes and logs its duration to `gpu-time.jsonl`. Forces the cuDNN or memory-efficient SDPA kernel (this Windows torch has no flash kernel, and the default dispatch for grouped-query attention falls back to the math kernel, which runs out of memory at 16k). |
| `measuring_long_context_use_budget.py` | Counts, per model and task, the first run's answers that reached their generation budget (re-tokenized output at least the budget less one token) and how many of those scored below 1; writes `budget1-truncation.json`. Experiment environment (needs the tokenizer), no GPU. |
| `measuring-long-context-use.py` | Every number on the page: reads the runs, prints the tables, writes `summary.json` for the figures, and asserts the numbers the page states, including RULER's Table 3 recomputed and the worked problems. System Python with numpy. |
| `data/measuring-long-context-use/runs-<model>.jsonl.gz` | One record per example: seed, task, length, prompt tokens, reference answers, output, score, strict score (needle tasks), needle depths or gold position, timing, and (second run) the budget, the number of tokens generated and whether the model stopped by itself. The single-needle records are the first run's (budget 16, unchanged); every other task is from the second run. |
| `data/measuring-long-context-use/runs-<model>-budget1.jsonl.gz` | The first run, all tasks, with the smaller budgets `MAX_NEW_FIRST`. Kept because the article reports what those budgets did. |
| `data/measuring-long-context-use/summary.json`, `gpu-time.jsonl` | Derived summary; GPU time per block. |

Models (Hugging Face, pinned): `Qwen/Qwen2.5-0.5B-Instruct` at `7ae557604adf67be50417f59c2c2f167def9a775` (Apache 2.0), `Qwen/Qwen2.5-1.5B-Instruct` at `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` (Apache 2.0), `Qwen/Qwen2.5-3B-Instruct` at `aa8e72537993ba99e69dfaafa59ed015b17504d1` (Qwen Research License, non-commercial research use). bfloat16, SDPA attention, greedy decoding, new-token budgets by task in `MAX_NEW` (16 for the single needle, 32 multi-key, 128 multi-value and multi-query, 64 variable tracking, 160 common words, 64 QA). The first run used `MAX_NEW_FIRST` (16, 16, 48, 48, 32, 48, 24, 24), which cut off most multi-value and multi-query answers and many common-words answers; all tasks but the single needle were rerun.

Inputs (not committed; cached in `C:/Users/mdelb/venvs/long-context/cache/`): the 49 Paul Graham essays of Kamradt's needle repository at commit `7ffcec17ea` (the haystack; its SHA-256 over the sorted files is recorded in every run record), and SQuAD v1.1 dev (`dev-v1.1.json` from the SQuAD explorer site, CC BY-SA 4.0, SHA-256 `95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9`).

Environment: `C:/Users/mdelb/venvs/long-context/Scripts/python.exe`: torch 2.11.0+cu128, transformers 5.23.0, accelerate 1.16.0, huggingface_hub 2.7.0, tokenizers 0.23.3, numpy 2.4.6; GPU NVIDIA GeForce RTX 5060 Ti (16 GB). Analysis and figures: system Python 3.11 with numpy 2.2.5 and matplotlib 3.10.1.

Seeds: example (s, t, L, i) uses `numpy.random.default_rng([s, task_id, L, i])`, seeds 1 to 30. The bootstrap draws 2,000 resamples of the seeds with generator seed 20261216 and recomputes the threshold (the 0.5B suite at 1k) from each resample's seeds; the shares with the threshold held fixed are also written to `summary.json` (`boot_fixed_share`). The per-seed analysis holds the threshold at its pooled value.

Runtime (from `gpu-time.jsonl`, time holding the GPU including model loading): first run 26.6, 43.2 and 71.3 minutes for the 0.5B, 1.5B and 3B models (2.35 GPU-hours); second run, all tasks but the single needle, 31.0, 46.3 and 72.6 minutes (2.50 GPU-hours); 4.85 GPU-hours in all, between 16 and 17 December 2026. Wall-clock time was much longer because four writers shared the GPU lock. The analysis script runs in a few seconds and `measuring_long_context_use_budget.py` in under a minute.

Order to reproduce: `measuring_long_context_use_run.py` for each model (the needle records in `runs-<model>.jsonl.gz` came from the first run with the same budget), `measuring_long_context_use_budget.py`, `measuring-long-context-use.py`, then `tools/figures/measuring-long-context-use.py`.

## compressing-retrieved-context

Scripts and data for the library article `compressing-retrieved-context` (part page `long-context-and-context-management`).

- `compressing_retrieved_context_run.py` - the GPU runs, in the long-context CUDA environment
  (`C:/Users/mdelb/venvs/long-context/Scripts/python.exe`, run from this folder). Steps, each resumable and each GPU
  block under `gpulock.gpu('compressing-retrieved-context')` for at most 25 minutes:
  `prep` (300 questions, seed 20261216, from the 2,345 clean examples of Liu et al.'s 20-passage NQ-Open data, read
  through `../rag/ragdata.py`; gold passage at a seeded uniform position), `compress` (one-pass surprisal, iterative
  surprisal in 100-token segments, question-aware conditional PMI, cross-encoder sentence selection at rates 0.5,
  0.25, 0.1 and 0.05, and an abstractive summary of at most 64 tokens; compressed texts cached in
  `%TEMP%/crc-cache/`, not committed), `read` (the reader on every condition, random baselines with seeds 1 to 30 at rates 0.1 and 0.05 and 1 to 5 at 0.5 and 0.25, `SEEDS_AT`; the reader stops each response at the end of its first line, the only part scored or recorded),
  `timing` (batch-size-1 wall-clock times of every compressor and of the reader, and prefill curves), `example`
  (the running example nq0298, gold at position 10), `extras` (example and timing under one lock). The reader gets
  the system prompt "Answer with a short phrase or a single sentence, with no explanation." through its chat template
  (as in `assembling-the-context`), because the first-line scoring rule otherwise misreads long answers. The timing
  step measures 20 questions at batch size 1; prefill is timed with `logits_to_keep=1` (only the last position's
  logits, as generation needs).
- `compressing-retrieved-context.py` - every number of the article from the recorded data, checked against the page
  (`../rag/pagecheck.py`) and asserted under "Worked problems"; writes `data/compressing-retrieved-context/summary.json`
  for `tools/figures/compressing-retrieved-context.py`. Needs numpy and scipy.
- `data/compressing-retrieved-context/` - `questions.json` (the sample), `compress.jsonl.gz` (per-question token counts
  and surprisal sums), `reads.jsonl.gz` (every reading: condition, question, input tokens, kept tokens, answer
  survival, first line of the response, correctness), `timing.json`, `example.jsonl.gz`, `summary.json`.

Models (Hugging Face, pinned by revision): `Qwen/Qwen2.5-0.5B` 060db649 (surprisal), `Qwen/Qwen2.5-1.5B-Instruct`
989aa798 (reader), `Qwen/Qwen2.5-0.5B-Instruct` 7ae55760 (abstractive compressor),
`cross-encoder/ms-marco-MiniLM-L6-v2` 233902d2 (sentence scorer); all Apache-2.0.

Environment: Python 3.11, torch 2.11.0+cu128, transformers 5.23.0, numpy 2.4.6, scipy 1.17.1 (matplotlib 3.11.2 for
the figure, run with the system Python), on an RTX 5060 Ti 16 GB.

Runtimes (16 and 17 December 2026, GPU shared with three other writers through `gpulock.py`): `compress` about 1 GPU-hour
in 25-minute blocks; `read` (48,000 readings) about 3 GPU-hours in seven blocks, slowed in its early blocks by device
memory held by other processes (the token budget per batch was lowered from 32,000 to 12,000 to stay resident);
`example` and `timing` about 30 minutes, after an earlier timing attempt with lengths up to 16,384 tokens spilled out
of device memory and was stopped. Wall-clock time was about 15 hours, most of it waiting for the lock. The analysis
script runs in under a minute on the CPU.

## compacting-conversation-history

Scripts behind `app/content/library/compacting-conversation-history.md`. Run from this directory.

    python compacting_conversation_history_convos.py            # the 30 synthetic conversations: asserts that every
                                                                 # planted value occurs exactly where it is planted
                                                                 # (standard library, seconds)
    <venv> compacting_conversation_history_run.py tokens q4|q15  # message token counts (CPU, seconds)
    <venv> compacting_conversation_history_run.py all q15 generic,facts,qa
                                                                 # Qwen2.5-1.5B-Instruct: compaction under both prompts,
                                                                 # then the questions, in one GPU block (about 20 minutes)
    <venv> compacting_conversation_history_run.py all q4 generic # Qwen3-4B-Instruct-2507, one GPU block each:
    <venv> compacting_conversation_history_run.py all q4 facts   # about 10 and 16 minutes of compaction,
    <venv> compacting_conversation_history_run.py all q4 qa      # and the questions: about 13 to 30 minutes for the
                                                                 # compacted memories (they are kept in qa-q4.part.jsonl.gz
                                                                 # until the run completes, so a rerun reuses them) and
                                                                 # 6 minutes for the full conversations
    python compacting-conversation-history.py                    # every number on the page, from the recorded files
                                                                 # (standard library, seconds); asserts the worked
                                                                 # problems; writes data/compacting-conversation-history/
                                                                 # summary.json for tools/figures/compacting-conversation-history.py

`<venv>` is the long-context CUDA environment, `C:/Users/mdelb/venvs/long-context/Scripts/python.exe`: Python 3.11,
torch 2.11.0+cu128, transformers 5.23.0, accelerate 1.16.0, huggingface_hub 2.7.0, on an RTX 5060 Ti 16 GB shared
through `gpulock.py` (the `all` command polls the lock every second instead of five). Models, pinned by revision,
both Apache-2.0: `Qwen/Qwen2.5-1.5B-Instruct` at `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` and
`Qwen/Qwen3-4B-Instruct-2507` at `cdbee75f17c01a7cc42f958dc650907174af0554`; bfloat16, greedy decoding. Qwen3-4B's answers
to the full conversations use `generate_shared_prefix`: the conversation is encoded once, in chunks of 512 tokens, and
its cache copied for each of the 16 questions, then decoded greedily token by token. Batched `generate` on ~6,800-token
prompts ran out of memory, and one prompt at a time stalled (the attention scores spilled into system memory). GPU time:
about 1.4 hours for the recorded files, 2.4 with the failed attempts.

Design: 30 seeded conversations of 240 messages (about 6,000 tokens) with 16 planted facts each (8 stated once, 4
updated, 4 corrected); memory budget B = 1,024 tokens; policies: summary only, summary + the last 6 messages, truncation,
full conversation; two summarization prompts (generic, facts); summaries of at most 320 new tokens; each fact asked
once at the end. Scoring and definitions are in the analysis script's docstring.

Recorded files (`data/compacting-conversation-history/`, gzip JSON lines, about 0.5 MB in all): `tokens-<model>.json.gz`,
`compact-<model>-<prompt>.jsonl.gz` (every summary with its pass number, the messages it absorbed and its length),
`qa-<model>.jsonl.gz` (every answer), and `summary.json` (aggregates for the figures). Recorded 16 and 17 December 2026 (the data files are dated 01:35 to 08:03 UTC on 17 December).
