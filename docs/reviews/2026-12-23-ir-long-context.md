# Information Retrieval part 19, Long Context and Context Management (2026-12-23)

Part 19 has a part page and four articles, and one new article was written with it in another collection.

- **Revised under the revised style guide:** Long Context versus Retrieval, Measuring What a Model Reads in a Long
  Context, Compressing Retrieved Context and Compacting Conversation History.
- **Written for the first time, at the owner's request:** The Key-Value Cache (`key-value-cache`). It was planned for
  the Decoding and Inference part of the language-models expansion (`docs/course-plans/language-models-collection-plan.md`).
  The owner placed it in Language Models from Scratch ("if anyone were searching for KVC they'd be expecting it in the
  language model collection and not as extended IR content", 2026-12-23), where it is article 7. It moves into Decoding
  and Inference when that part exists; the review hash ignores `parent:`, so the move needs no re-review.
- **Pointers approved by the owner:** one sentence in Building Self-Attention (after the crop of the context) and a line
  on the collection page link to the new article. Before this, no page in the collection mentioned a cache, so a search
  for "KV cache" could not find the walkthrough. The owner had noticed the gap.

## Method

1. **Baseline.** The main session ran the four analysis scripts from a detached checkout of main (d07b9d98). Each
   passed its page check. The only change to a tracked file was a last-digit floating-point difference in
   `data/compressing-retrieved-context/summary.json`, not committed. The GPU runners were not run; their records are
   committed.
2. **Revisions.** Each article went through these steps, as in parts 2 to 18:
   - a writer under the shared brief;
   - a fact diff against the live page and a spot check by the main session;
   - an independent reviewer, who reran the page's script from its own checkout and checked the sources;
   - a fix round by the writer;
   - a re-check by the same reviewer wherever the fix round added a result.
3. **The new article** followed the new-article process of part 18:
   - a design memo: sources, outline, proofs, and an experiment with predictions;
   - a review of the design by the main session;
   - the design frozen as `tools/experiments/gpt/prereg/key-value-cache.md` (2026-12-23T18:02:14Z, SHA-256
     `6401a1f00add97deead7104edc32f7b8b3c4a0bf1fa67061f94f11dc4d412c54`, asserted by the script), with six decisions
     of the main session appended before anything ran;
   - the run (CPU, about two hours), the page, an independent review, a fix round and a re-check.
4. **The part page** was rewritten last, against the final articles, and reviewed.

## The trained model

The experiment runs on a saved checkpoint of the walkthrough's final character-level program,
`checkpoints_v1/model_epoch_10000.pth` in the owner's ml-demos clone. It holds 10,788,929 parameters plus 2,359,296
stored mask values. Its optimizer's step counter reads 10,006, so it did not come from one uninterrupted 10,000-step
run, and nothing ties it to the run behind the losses the walkthrough reports (2.07 to 1.48). The page says so and
reports the checkpoint's own validation loss (1.50 nats) as the site's measurement. The page's diff blocks are generated
against `train_gpt.py` at GitHub commit 2ae9305, fetched into a scratch folder; the local clone, which is behind GitHub,
was not changed.

## What the reviews found

- **Comparisons without tests.** Three of the four revised pages stated comparisons with no test. The writers added
  paired tests with Holm's correction within stated families. Several claims weakened as a result:
  - Long Context versus Retrieval: Self-Route was not separated from dense retrieval at 20 passages and fell behind at
    160; the "unanswerable" option's harm, p = 0.085; BM25's gain with collection size not separated.
  - Compacting Conversation History: four claims became directions. Of eight Proposition 2 splits, tested over the 30
    conversations, one survives.
  - Compressing Retrieved Context: Bonferroni replaced by Holm over 32 tests, 8 separated.
- **Claims the data or sources contradicted.**
  - BM25's recall rose with k, against "R(k) cannot rise".
  - Closed-book accuracy was the same on retriever misses as on the rest (19.9% against 20.1%).
  - "Every model lost accuracy as the length grew" was false for one row of RULER's Table 3.
  - Li et al.'s own Table 1 shows GPT-4O beating retrieval on contexts longer than its window.
  - Haiku 5.5 charges more for output above 100,000 tokens.
- **Corrections that overshot** (now a lesson in the writers' brief: a claim about a whole table is replaced only by a
  count over the whole table, and a test names its unit of independence):
  - "a little better than random tokens" rewritten as "about as well as random" on two counterexamples, when 10 of 12
    conditions were better;
  - a wrong reason replaced by another wrong reason (the needle's certainty under the bootstrap);
  - McNemar tests over facts that share a conversation.
  
  Each was caught by the reviewer and corrected in the fix round.
- **Scripts that did not read the page.** Compacting Conversation History's script asserted values from the data but
  never checked the page; it now checks 93 values. The other scripts gained 11 to 39 checked values each.
- **The new article.** The review found seven must-fixes, none needing a rerun:
  - the checkpoint's provenance overstated;
  - a fixed per-step cost claimed for the cached step, whose time rose 2.3 ms;
  - another page's timings misdescribed;
  - H2O's figures merged;
  - a stale-cache context labelled 255 instead of 256 by hand in the script;
  - a worked problem's conclusion reversed;
  - three choices made after the run left unmarked.
  
  Two of thirteen registered predictions failed (the growth of the uncached step's time, and the time ratio); the page
  reports them as failed.
- **Registration departures**, all listed on the page or in the writer's memo:
  - the run took two hours, not twenty minutes;
  - E2 ran first;
  - the loss-by-context curve is not shown (confounded by which characters sit at each position);
  - the whole-generation comparison has a test outside the registered family;
  - E1 seeds with `torch.manual_seed`, since the file's `generate` takes no generator;
  - causes are given for the timing gap where none was planned, marked as the site's untested reading.

## Found on the site

- The bibliography parsed the old part page's note above its reading list as a work, as on the part 18 page. The id is
  recorded as removed in `overrides.json`, and the rewritten page has no lead-in line; the brief no longer allows one.
- `tools/experiments/gpt/snippets.py` looks for files by name in the ml-demos tree and cannot see
  `key-value-cache.py`, so the new page is excluded from its check. The page's own script checks its three diff
  blocks. The README says so.

## Left for later

- Asserts the reviewers listed and the writers added are in the scripts; nothing is left open there.
- The untested causes named in the five memos go to `vault-claude/open-causes.md`, as for earlier parts.
- When Decoding and Inference exists, The Key-Value Cache moves there (a parent change), and Long Context versus
  Retrieval's derivation of the cache size per token can link to it.
