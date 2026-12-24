# Language models from scratch: scripts

Scripts behind the numbers and code blocks in the library collection
`language-models-from-scratch` (the character-level GPT of github.com/mdb42/ml-demos,
`gpt_text_model/`). Local only; `tools/` is not deployed. No neural model is trained here. The scripts
need numpy only (`bpe_check.py` also needs the `tokenizers` package), except `key-value-cache.py`, which runs the
trained checkpoint with torch.

Run from this directory. `input.txt` is tiny-shakespeare; without it the scripts download it
from Karpathy's char-rnn repository. `ROOT` is a clone's `gpt_text_model` directory.

    python dataset_stats.py [input.txt]   # vocabulary, split sizes, example chunks and batches, reference losses
    python initial_loss.py [input.txt]    # loss of an untrained bigram table (30 seeded tables, median and IQR)
    python attention_example.py           # the masked attention worked example; variance of q.k; softmax sharpness
    python param_counts.py [ROOT]         # exact parameter counts per step, checked against the files' hyperparameters
    python sample_check.py [input.txt]    # which words of the walkthrough's samples occur in the training text
    python snippets.py ROOT check ../../../app/content/library/*.md    # every code block still matches the files
                                         # (except key-value-cache.md, whose diff blocks key-value-cache.py checks itself)
    python snippets.py ROOT diff train_gpt_3_1.py train_gpt_3_2.py 1   # print a diff for an article
    python bpe_check.py [input.txt] [OUT_DIR]   # the BPE tokenizer: vocabulary reached, token count, special tokens after reloading

Figures: `tools/figures/building-self-attention.py` and `tools/figures/assembling-the-transformer-block.py`
(the latter imports `param_counts.py`).


## key-value-cache.py

Article: `app/content/library/key-value-cache.md`. The walkthrough's character-level GPT with a key-value cache: its
model classes mirror `train_gpt.py` at commit 2ae9305 line for line, so the page's three diff blocks are generated from
the two files and checked. `--run` (CPU, about 2 hours on 8 threads of an i9-9900K) runs E0 (checkpoint validation
loss), E1 (cached against uncached logits, greedy and 30 seeded samples, float32 and float64, six prompts), E2 (time
per step at six lengths, 30 interleaved repetitions, CPU load recorded) and E3 (four rules past the window's edge on
290 validation segments, key drift) and writes `data/key-value-cache.json`; without `--run` it reads the JSON, prints
and checks every number on the page (`KVC_DRAFT=1` lists misses). Needs the final checkpoint
`checkpoints_v1/model_epoch_10000.pth` of the ml-demos clone (not committed, 139 MB; path as an argument), `train_gpt.py`
at 2ae9305 (`--train-gpt`) and tiny-shakespeare, each checked by SHA-256, plus torch (the repository venv, 2.15.0 CPU),
numpy, scipy and psutil. Preregistration: `prereg/key-value-cache.md` (frozen 2026-12-23T18:02:14Z, SHA-256 asserted
by the script); departures from it are listed in the review record.
