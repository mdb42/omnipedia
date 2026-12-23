# Preregistration: completing this site's titles from its own links (for `query-autocompletion`)

Written 2026-12-23, before any run of the experiment. Numbers seen before writing the predictions: at commit
4cc2c63735273e7ea428c979b6ab41162db560ff the library holds 896 page files; a raw grep found 18,704 `[[...]]` link
occurrences, 17,177 of them with custom text, and 8,589 lines starting `## ` (before any filtering, resolution or
deduplication). Nothing else about the data was computed. The script may be run on small subsets (the first 50
events) to debug code; those numbers choose nothing. Nothing below changes after this file is frozen; any change is
listed in the article's memo and marked on the page as made after the run.

Script: `tools/experiments/queries-and-conversations/query-autocompletion.py`, run from a checkout of the commit
above with the article copied in; output `data/query-autocompletion.json`.

## Data

- Pages: every `app/content/library/*.md` at the commit, except `query-autocompletion.md` itself (so writing the
  article does not change its data). Candidates: their titles from the frontmatter.
- Events (an anchor log in the sense of Dang and Croft 2010, §2): every `[[slug]]` or `[[slug|text]]` in a page body,
  outside fenced code blocks and inline code, whose slug is an existing page (other than the source page and the
  excluded page). Typed text = the custom text, or the target's title for a bare link; `*` and backticks removed,
  whitespace collapsed, folded as `search-core.js` folds (NFKD, its letter map, combining marks removed, lowercase).
  One event per (source page, target, folded text); empty texts dropped.
- The anchors were written by the site's writers (models and the owner's edits), not typed by searchers into a box.
  They stand in for queries as anchor text does in Dang and Croft (2010); claims stay within that proxy.
- No temporal split: links were added and rewritten after their pages were created, often in bulk, so page dates
  do not date links; the article cites the published time-sensitive results instead (the planned P4 is dropped).

## Methods (lists of 8 unless stated)

Typed input $x_i$ = the first $i$ characters of the folded text $s$, $i = 1..|s|$.

- M1 alphabetical: titles (folded) that start with $x_i$, in alphabetical order (folded title, then slug).
- M2 MPC prefix: the same eligible titles ordered by the prior (descending), ties alphabetical.
- M3 MPC word-start: tokens are maximal runs of `[a-z0-9]` in folded text. A title is eligible when each finished
  token of $x_i$ (one followed by another character in $x_i$) equals some title token and the open last token (if
  $x_i$ ends in `[a-z0-9]`) is a prefix of some title token; no tokens, every title. Ordered as M2.
- M5 the site's instant search: `app/static/js/search-core.js` at the commit, run under Node, over the index of
  `SearchIndex(pages).export()` built from the same pages (library only, excluding the article); input the folded
  $x_i$; nothing shown when `search-ui.js` would hide the list (empty after trimming, or matching its regex for
  quotes, parentheses, operators, a leading plus or minus, a field or a star); the target's position in
  `search(x, 8)` (the raw ranking; grouping does not change it).
- Variant (labelled, no test): M2h and M3h with titles and `##` headings as candidates; a heading is a hit when its
  page is the target; a heading inherits its page's prior and sorts after the title on ties (key: −prior, heading
  flag, folded string, slug).
- Prior: the number of training events whose target is the page.

## Splits and seeds

Random split, seeds 1-30: the sorted page slugs shuffled with `random.Random(seed)`; the first ⌊n/2⌋ are training
sources, the rest test sources. Events from training sources give the prior; events from test sources are evaluated.

## Measures (per event)

RR@8 at prefix lengths 1-5 (at length L > |s|, the value at |s|); mean RR@8 over i = 1..|s|; success@8 at $x_{|s|}$;
keystrokes to first success (first $i$ whose list holds the target) and saved fraction $1 - i/|s|$ (0 if never
listed); for M5, whether the target's position ever worsens on a keystroke (moves down or leaves the list after being
listed). Subgroups: bare-link events; custom-text events whose folded text is a prefix of the folded target title
("begins the title"); custom-text events that do not.

## Tests

Comparisons M2−M1, M3−M2, M5−M3 on the same test events. Per seed: the mean over test events of each method and of
the difference; reported as the median over the 30 seeds with quartiles (numpy's linear rule). Pooled: each event's
difference averaged over the seeds in which it is a test event, then averaged per target page; two-sided Wilcoxon
signed-rank (scipy, zero differences dropped) and one-sample t-test over target pages; Holm over the three comparisons
per measure (primary: mean RR; secondary: saved fraction). P3's extra comparisons (M5−M3 on success@8 at the full
text, RR@8 at lengths 1 and 2): Holm over those three. Subgroup "begins the title": M3−M2 reported with its counts.

## Oracle (Propositions 2-3)

Readers type a title from its start; $\pi$ = the in-link distribution over all events (titles with no in-link
excluded); keystrokes = first prefix length at which the title is listed, else its length. Policies: MPC (top $k$ by
$\pi$ among titles starting with the prefix), greedy-fresh (top $k$ by $\pi$ among eligible titles not listed at a
shorter prefix of the same path), and the optimum by min-cost assignment of titles to $k$ slots per prefix node
(scipy `min_weight_full_bipartite_matching`), for $k = 1$ and $k = 8$. Exact, no sampling. The three-word
counterexample (cat 0.36, cobble 0.34, cobalt 0.30, $k = 1$) is enumerated over every policy.

## Checks of the propositions over all data

Every event and seed: M3's eligible set contains M2's for every prefix of an event that begins the title (Prop. 5);
M1-M3 positions never worsen on a keystroke (nesting with a fixed score); the assignment optimum is at most MPC's and
greedy-fresh's cost; best-first top-k on a max-score trie equals sorting (checked on every prefix of seed 1).

## Predictions

- P1. M2 > M1 on mean RR@8: median seed difference positive and Holm-adjusted p < 0.05 (Wilcoxon).
- P2. At least 40% of custom-text events do not begin their target's title. M3 > M2 on saved fraction overall
  (Holm p < 0.05); on events that begin the title M3 ≤ M2 (guaranteed by Proposition 5).
- P3. M5 > M3 on success@8 at the full text, and M5 < M3 on RR@8 at prefix lengths 1 and 2 (each Holm p < 0.05 in
  that direction); and M5's position worsens on a keystroke for at least one event.
- P5. Keystroke-optimal lists save under 5% of MPC's expected keystrokes at k = 8 and more than that at k = 1;
  greedy-fresh lies between MPC and the optimum at both.

## Running example (rule fixed here)

The target page with the most custom-text events among seed 1's test events (ties: alphabetical slug); its typed
text is the folded custom text occurring most often among that page's events in all data (ties: shorter, then
alphabetical). The article shows each method's list after the first two, four and six characters of that text, with
the seed 1 prior.
