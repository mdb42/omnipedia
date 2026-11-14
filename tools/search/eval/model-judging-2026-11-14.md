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
