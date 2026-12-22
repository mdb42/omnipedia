# Retrieval-augmented generation experiments

Scripts behind the numbers in the part Retrieval-Augmented Generation (`retrieval-augmented-generation`, collection
`information-retrieval`) and its nine pages, one script each.
Run with the repository environment, `.venv/Scripts/python.exe` (Python 3.11), which has the pinned
`anthropic` SDK (see `requirements-dev.txt`). Replaying a run needs no SDK: the scripts that only read recorded
runs use the standard library and run under the system Python as well. (On 2026-11-18 importing the SDK from the
Dropbox-hosted `.venv` stalled; the live runs used a local Python 3.11 environment with the same two pins,
`anthropic==2.4.0` and `python-dotenv==1.1.1`.)

## Model calls: `llm.py`

Every request to a language model goes through `llm.py`, which records each request and response in
`data/runs/<run-name>.jsonl.gz`, replays those files instead of calling the API (a script calls the API only
with `--live`), prices every response from its `usage`, keeps the part's ledger in `data/spend.json`, and
refuses any request that could take the part past its cap ($40). The recorded runs are the experiments'
data: current models accept no sampling temperature, so a live rerun is a new observation, not a check of
the old one. `python llm.py --spend` prints the ledger. The module docstring gives the calling conventions.

- `llm.py` - the harness (recording, replay, pricing, ledger, Message Batches at half price, one pending file per
  submitted batch, `digit()` for a judge's 0/1 verdict).
- `data/runs/smoke-haiku.jsonl.gz` - one-request smoke test of the harness (`python llm.py --smoke`).
- `data/runs/probe-opus.jsonl.gz` - five requests made while choosing the short-answer system prompt of
  `context_runs.py`; not used by any page.
- `data/spend.json` - the part's ledger (every run's cost from its usage; the cap is $40).

## Scripts

<!-- one line per script: name - what it computes - which page it serves -->

Where a page shows a number that another page's script computes, that script also checks the string on the other
page and prints one line before its summary, `cross-page checks passed: N` (rag-sequence-and-rag-token.py and
open-domain-question-answering.py for fusion-in-decoder, assembling-the-context.py for attribution-and-citation,
attribution-and-citation.py for evaluating-retrieval-augmented-systems).

- `knnlm.py` - (module) a small character-level GPT of the language-models-from-scratch design, trained on
  tiny-shakespeare (hash-pinned), its keys over every training position, and exact nearest-neighbor search.
- `nearest-neighbor-language-models.py` - kNN-LM on that GPT, 30 seeds: `--run A B` trains and searches seeds
  A..B-1 (cached in `<temp>/knnlm-cache/`), then the script alone computes every number of
  `nearest-neighbor-language-models`, among them paired t-tests over the 30 seeds (SciPy) and a split-half choice
  of the interpolation weight, and writes `data/nearest-neighbor-language-models.json`.
- `passages-and-chunking.py` - the site's frozen snapshot re-cut into pages, sections, warehouse passages,
  TextTiling segments and fixed windows; BM25 and the pinned MiniLM encoder over each; topical and known-item
  measures with judgments pinned at commit 3dcfc7e; `--encode` fills the vector cache; writes
  `data/passages-and-chunking.json` for `passages-and-chunking`.
- `retrieval-in-a-loop.py` - the site's JSON API at commit 817b13a through Flask's test client (`trace`),
  HyDE on the known-item queries (`hyde`), two models answering three questions with the two API operations
  as tools (`tools`); the script alone checks `retrieval-in-a-loop` against the recorded data. Its runs:
  `loop-tools-opus` and `loop-tools-haiku` (tools); `loop-hyde-haiku-1024` (676 KB, the largest run file: 800
  requests and replies) and `loop-hyde-opus-1024` (HyDE, reported); `loop-hyde-haiku` and `loop-hyde-opus`
  (SUPERSEDED: the first HyDE runs, at max_tokens 400, where the models' thinking left many replies empty;
  kept as recorded, not used on the page except to say so).
- `qaeval.py` - (module) SQuAD's exact match and token F1 (official v2.0 normalization), TREC-8's
  answer-pattern rule (`pp_eval.pl`), answer containment under the same normalization, exact half-up rounding
  and the page checker used by the three scripts below (`RAG_DRAFT=1` reports mismatches while drafting).
- `open-domain-question-answering.py` - TREC-8 QA public files from NIST (hash-pinned, cached in
  `<temp>/rag-trec8-cache/`): EM, F1 and patterns on worked examples, the three scorings of all 37,927 judged
  strings, writers' answers the patterns reject, the approximate top-k containment of the ranked list (documents
  that came with a correct string), a seeded check of the normalization lemma, arithmetic on published tables;
  writes `data/open-domain-question-answering.json`.
- `rag-sequence-and-rag-token.py` - exact arithmetic for `rag-sequence-and-rag-token`: the two-passage,
  three-token example, posteriors, retrieval gradients (checked by finite differences), the two-token covariance
  identity, seeded random three-token cases, collapse, Thorough and Fast decoding; writes
  `data/rag-sequence-and-rag-token.json`.
- `fusion-in-decoder.py` - multiply-add counts for FiD and concatenation at T5-Base and T5-Large shapes, decoder
  share, bytes per decoding step, operational intensity, a seeded numerical check of order invariance and
  duplicates, arithmetic on published results; writes `data/fusion-in-decoder.json` for `fusion-in-decoder`.
- `ragdata.py` - (module) Liu et al.'s NQ-Open 20-passage data (repository nelson-liu/lost-in-the-middle at
  29b8a6d0, MIT; NQ-Open CC BY-SA 3.0), hash-checked cache in `<temp>/rag-cache/litm/`; their prompt templates and
  first-line substring scorer; the 50,769-passage corpus of every gold and distractor passage, and BM25 over it.
- `context_runs.py` - the recorded QA runs (`context-position-*`, `context-bm25-*`): 300 questions (seed 20261118),
  Haiku 5.5 on all and Opus 5.5 on the first 150; closed-book, oracle, answer at position 1/5/10/15/20 of 20, BM25
  top 1/5/20; writes `data/bm25-top20.json`. `--live` sends what is missing.
- `answer_judge_runs.py` - model judgments of answer correctness for those runs (`answerjudge-*`): Haiku 5.5 on every
  response, Opus 5.5 on Opus's closed-book, position-10 and BM25-top-5 responses; replies without a verdict asked
  again (`*-retry`).
- `citation_runs.py` - 50 questions answered with citations in Gao et al.'s VANILLA format by both models
  (`citation-answers-*`), the statement splitter, and every entailment check of citation recall and precision judged
  by both models (`citation-judge-*`).
- `hand_samples.py` - draws the stratified samples for the reading judgments (seed 20261118) and reads the labels in
  `data/hand-answers.tsv`, `data/hand-support.tsv`; `data/hand-example.tsv` holds the worked example's labels.
- `site_judges.py` - exact agreement statistics of the site's calibration judges and the judge's effect on the
  baseline's nDCG@10 (qrels and pool at commit 817b13a, read through git).
- `pagecheck.py` - (module) exact half-up rounding and the check that every shown value is on the page.
- `assembling-the-context.py` - every number of `assembling-the-context`, with McNemar's exact tests between
  positions and of the oracle against each position; writes `data/assembling-the-context.json`
  (read by `tools/figures/assembling-the-context.py`).
- `attribution-and-citation.py` - every number of `attribution-and-citation`, with a replay of ALCE's first-line
  scoring on both runs and one context run's answer (`context-bm25-opus`, question nq0663).
- `evaluating-retrieval-augmented-systems.py` - every number of `evaluating-retrieval-augmented-systems`, with
  McNemar's exact tests of retrieval gains against losses and of the two judges against the reading.
