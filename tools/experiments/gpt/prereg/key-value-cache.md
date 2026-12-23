# Preregistration: The Key-Value Cache (`key-value-cache`)

Frozen 2026-12-23T18:02:14Z by the main session, before any experiment was run. The design below is the writer's phase-1 design,
copied unchanged, followed by the main session's decisions on it. Any change after this point is listed in the
article's record and marked on the page as decided after seeing data. The script asserts this file's SHA-256.

## Experiment design (to be frozen as `tools/experiments/gpt/prereg/key-value-cache.md`)

Script `tools/experiments/gpt/key-value-cache.py`; JSON `tools/experiments/gpt/data/key-value-cache.json`. CPU only,
repository venv (torch 2.15.0+cpu), `torch.set_num_threads(8)`, float32 unless stated; the script records torch version,
thread count, CPU name, Python version, the checkpoint and `train_gpt.py` SHA-256s, the text SHA-256, and the
1-minute machine load before and after each timed block (via `psutil.cpu_percent`, if available in the venv; else
`os.getloadavg` is not on Windows, so I will check psutil and otherwise record "not measured"). Arguments: paths to
the checkpoint, `train_gpt.py` (GitHub `2ae9305`), and the text. The model classes used for the cached path are the
script's own (written in the file's style so the page diff is short), and are checked against the file's own classes
(ast-loaded) before anything else: same state dict, logits on 4 fixed 256-character validation windows, max abs
difference must be exactly 0 for the uncached path (same code) and reported for the cached path.

**E1, exactness.** Prompts: the three of `generate_text` ("A", "The", "To be, or not to be, that is the ") and three
validation-text prefixes of 1, 64 and 200 characters (fixed offsets 0, 10,000, 50,000 into the validation split).
Each generated to total length 256 (inside the window). Measures: (i) max absolute difference of the logits at every
step, cached against uncached, teacher-forced on the uncached path's sequence, in float32 and in float64 (model cast to
double); (ii) greedy (argmax) continuations compared character for character; (iii) seeded sampling with
`torch.multinomial` and a `torch.Generator` seeded 0..29 per prompt (180 runs), the same seed for both paths, strings
compared. Predictions: P1a float32 max abs logit difference ≤ 1e-3 over every step of every prompt; P1b float64 ≤ 1e-9;
P1c greedy identical for 6 of 6 prompts; P1d sampled identical in at least 179 of 180 runs in float32 and 180 of 180 in
float64 (any float32 mismatch must disappear in float64, else the exactness claim fails). Support = each bound met. No
test (exact comparisons).

**E2, cost per step.** Exact operation counts (Proposition 3) for every context length 1..256 (printed for a set,
asserted). Wall-clock per step at context lengths $n \in \{1, 32, 64, 128, 192, 255\}$: uncached = the file's forward on
$n$ characters plus taking the last row; cached = one-position step with a cache of $n - 1$ positions (prefilled
beforehand, not timed). Validation text window at offset 0. 3 warm-up calls, then 30 repetitions, the two paths
interleaved (ABAB, order alternating by repetition) with `torch.inference_mode()`; median and quartiles. Also the whole
generation of 255 new characters from "A" (both paths, 30 repetitions, greedy). Paired test at each $n$: Wilcoxon
signed-rank on the 30 paired (uncached, cached) times, Holm over the 6 lengths (family E2). Predictions: P2a the cached
step's median at $n = 255$ is within a factor 2 of its median at $n = 1$; P2b the uncached median at $n = 255$ is at
least 4 times its median at $n = 32$; P2c at $n = 255$ the uncached/cached time ratio is above 10 and below the exact
operation ratio (about 243 by a hand count: 5.75e9 against 2.36e7; the script computes it exactly; the gap is per-call overhead and memory traffic, which the CPU timer cannot separate, so the
page reports it without a cause); P2d cached faster than uncached at every $n \ge 32$ after Holm ($p < 0.05$); at
$n = 1$ no prediction. Support = each inequality.

**E3, the window's edge.** Validation split (last 10%, 111,540 characters) cut into non-overlapping segments of 384
characters (290 segments, all used, no sampling, no seed). In each, score the next-character loss (nats, teacher
forced) for the 128 characters at text positions 256..383 of the segment, under:
- **A, crop and recompute** (the walkthrough): the uncached model on the last 256 characters (reference);
- **B, stale rolling cache, query at 255**: a cache filled exactly for the first 256 characters, then each step drops
  the oldest entry, keeps the others as computed, and computes the new token at position 255;
- **B-mod, the file's modulo**: as B but the new token at text index $i$ gets position $i \bmod 256$, the position the
  file's `% block_size` would give if the cache simply continued;
- **C_k, refill**: whenever the cache reaches 256, recompute it from the last $k$ characters at positions $0..k-1$,
  then continue cached; $k \in \{64, 128, 192, 240\}$.
Also: (i) the per-position loss curve $L(c)$ of the uncached model on fresh windows, context $c = 1..256$, from the same
290 segments' first 256 characters; (ii) for C_k, the identity check: each C_k prediction equals the uncached model's
prediction on the same last $c$ characters (max abs logit difference, float32), Proposition 5(d); (iii) key drift
under the crop: for tokens retained across one shift, the relative change $\|k_\text{new} - k_\text{old}\| / \|k_\text{old}\|$
of layer-1 and layer-6 keys (median and quartiles over tokens, heads, segments); (iv) exact operations per token for
A, B and each C_k.
Per-segment mean loss differences against A, paired Wilcoxon signed-rank over the 290 segments, Holm within the family
of 6 comparisons (B, B-mod, C64, C128, C192, C240). Predictions: P3a B-mod's mean loss exceeds A's by at least 0.5 nats
per character; P3b B's mean loss exceeds A's by at least 0.05 nats; P3c C_k's loss decreases as k grows (C64 > C128 >
C192 > C240 in mean loss), each within 0.10 nats of A, and C240 within 0.02 nats of A; P3d every C_k prediction matches
the uncached model on the same context to float32 rounding (max abs logit difference ≤ 1e-3); P3e key drift at layer 1
is not small (median relative change ≥ 0.1). Support = each inequality, and for P3a to P3c Holm-adjusted $p < 0.05$ in
the stated direction. Costs: A about 256 times the cached step in operations (from Proposition 3); C_k amortized.

**E0 (optional, Q5): checkpoint validation loss**, all 435 non-overlapping 256-character windows of the validation
split, mean loss over all positions and over the last position only; reported as the site's measurement, not
compared as confirmation.

**Run time estimate** (CPU, 8 threads): E1 ~1 min (float64 doubles it); E2 ~2 min; E3 is dominated by A: 290 × 128
windows of 256 characters ≈ 37,000 window forwards ≈ 2 × 10^14 operations, about 10 to 15 minutes; the rest small.
Total about 20 minutes. One run, no seeds beyond E1's 0..29.

**GPU:** not requested. Every question here (exactness, counts, the crop, memory size) is answered on the CPU model;
the GPU-side timing of decode against cached length is already measured on Qwen2.5 in
[[long-context-versus-retrieval]], which the page links. The CPU model cannot show the cache-dominated regime (its cache
never exceeds 10.9% of its weights inside the window); the page says so rather than measuring it on a GPU.

**Figure (optional):** `tools/figures/key-value-cache.py`, two panels from the JSON: per-step time against context length
(cached and uncached medians with quartile bars, and the exact operation counts on a second axis or as a scaled line);
loss past the window for A, B, C_k (bars with quartile ranges of per-segment means) beside the curve $L(c)$.

## Code shown on the page

A ```diff block from `train_gpt.py` (GitHub `2ae9305`) to `key-value-cache.py`, showing only the hunks of the attention
head, the multi-head and block forward, the model forward and `generate`. The script's model classes are written to
mirror the file's line for line so those hunks are short. `snippets.py check` finds files by name under ROOT (the
`gpt_text_model` folder), so it cannot see `key-value-cache.py` as is; see Q1. As a fallback the script itself
regenerates the diff with `difflib` (same function as `snippets.py`, imported from it) and asserts that each hunk on
the page occurs in it.


## Decisions of the main session (part of the registration)

1. **Code check.** `snippets.py` is not changed. The script checks the page's diff itself: it regenerates the diff from
   `train_gpt.py` to `key-value-cache.py` with `snippets.py`'s own diff function and asserts that every hunk of every
   ```diff block on the page occurs in it. `train_gpt.py` is read from a path argument and must have the SHA-256 of the
   file at GitHub commit `2ae9305` (fetched into a scratch folder; the owner's local clone is not updated or changed).
2. **Order.** The article is listed last in the collection, after `bpe-tokenized-shakespeare-gpt`; the main session
   edits the collection page and adds the one-sentence pointer in `building-self-attention`.
3. **E0 is included**, in one sentence, as the site's own measurement on the stated windows, with the statement that
   the checkpoint cannot be tied to the losses the walkthrough reports.
4. **Adam's step counter** (10,006) goes in the record only, not on the page.
5. **Text.** The validation split is the walkthrough's: the tiny-shakespeare text decoded to 1,115,394 characters
   (universal newlines), last 10% (111,540 characters). The script asserts both counts and the SHA-256 of the decoded
   text's UTF-8 bytes.
6. **Timing conditions.** Other agents may run short scripts on this machine during the run; the recorded CPU load
   before and after each timed block is reported with the timings. If the load before a block exceeds 25%, the
   block waits up to 10 minutes for it to fall below; whether it did is recorded.
