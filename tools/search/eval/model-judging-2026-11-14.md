# Model judging run, 2026-11-14

Provisional. These grades are not yet validated against a person's judgments.

- **Skim judge** (`claude-sonnet-5-5-skim`): all 1,199 pooled topical pairs, 12 agents of 5 queries each.
  The judging guide asks for the full page; the judges instead read frontmatter, headings and the
  sections bearing on the need, so the run is recorded as a separate protocol. Order shuffled per query
  for most agents (the T06-T10 agent graded in pool order). `goodreads-rating-prediction` (T44) left
  for the owner.
- **Full-read judge** (`claude-sonnet-5-5-full`): the owner's 150 checklist pairs (25 queries), every
  page read in full, blind to ranks and to the skim grades. One agent (T55, T60) read pages in batch order
  rather than its shuffled order.
- **Agreement, full vs skim** (150 pairs): exact 0.85, quadratic-weighted kappa 0.94.
- **Baseline topical nDCG@10 (skim grades)**: all 0.762 [0.713, 0.805]; tune 0.748 [0.677, 0.810];
  held 0.775 [0.713, 0.830]; J@10 0.998.

Next: the owner judges the same 150 pairs (checklist in the vault) without seeing these grades; then
`evaluate.py --agreement` gives owner vs full and owner vs skim. If skim agrees with the owner about as
well as full does, skim judging is adequate for future pools.

## Owner's judgments (2026-11-14)

The owner graded the 150 calibration pairs (judge `mdb`): 50 threes, 37 twos, 32 ones, 31 zeros, no notes.

| Pair of judges | Exact agreement | Quadratic-weighted kappa |
|---|---|---|
| full-read vs owner | 0.71 | 0.88 |
| skim vs owner | 0.68 | 0.85 |
| full-read vs skim | 0.85 | 0.94 |

- Disagreements are almost all one grade apart; one pair differs by two (T10
  `testing-and-mitigating-elections-related-risks`: owner 2, both model judges 0).
- The owner grades higher than the models more often than lower (against full-read: 29 pairs one grade
  higher, 13 one grade lower), mostly 3 versus 2 and 2 versus 1: the model judges are the stricter.
- Reading every page in full buys little over skimming (kappa 0.88 against 0.85), so skim judging is
  adequate for future pools, with a person spot-checking rather than grading everything.

## Refresh after the library units (2026-11-18)

The library units added in #275 and #276 put 95 new pages into the baseline's top 20 for 37 topical queries
(re-pooled 2026-11-17). They were graded by `claude-sonnet-5-5-refresh` (protocol in `judgment-sets.tsv`): 31
zeros, 37 ones, 23 twos, 4 threes. A quicker skim of the same pairs agreed with it at exact 0.78 and
quadratic-weighted kappa 0.83. With every pooled pair judged again, baseline topical nDCG@10 is all 0.754
[0.707, 0.796], tune 0.739 [0.670, 0.799], held 0.769 [0.709, 0.822]; J@10 1.000.

