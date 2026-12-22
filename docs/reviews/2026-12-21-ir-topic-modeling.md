# Information Retrieval, part 10: Topic Modeling under the revised guide (2026-12-21)

Part 10 of the Information Retrieval collection, the last part of its classical core, covers the part's page and its
seven articles, revised after part 9 ([2026-12-21-ir-web-crawling.md](2026-12-21-ir-web-crawling.md), #400). Parts are
merged one at a time, as the owner approved.

## Method

The method was the one used in parts 3 to 9. Every writer and reviewer was a Claude Opus 5.5 subagent, with one writer
and one reviewer per page, and the same writer made the fix round.

The brief added part 9's lessons:
- run what the page describes (an algorithm on the page's own example, a demo's generator) and compare;
- check a claim about a collection or a file against the whole of it, not a part;
- a general sentence about runs is checked on every seed or setting stored;
- say what each count counts.

- **Scripts run first.** The main session ran all fifteen scripts in `tools/experiments/topics/` from copies before
  any writer started. All exited 0 (the five Reuters scripts once given the NLTK data path), and the three tracked
  files they write (`cranfield_singular_values.csv`, `plsa_curves.csv`, `reuters_lda20_topics.json`) came out
  byte-identical to the committed ones.
- **Scripts owned by one page.** Each writer added asserts to its own page's scripts in the fix round: the four LSI
  scripts (`cranfield_lsi.py`, `cranfield_spectrum.py` and `iir_lsi.py` had none), `lda_gibbs_toy.py` and
  `dirichlet_demo.py`, `variational-inference-for-lda.py`, the two perplexity scripts (none before), `beyond_toy.py`
  and `reuters_nmf.py` (none before), and the pLSA figure script.
- **Shared scripts.** One agent at the end added asserts to `plsa_toy.py`, `plsa_trace.py`, `reuters_lda.py` and
  `reuters_coherence_hand.py` (the two Reuters scripts had none). A count the LDA page stated with no script behind it
  (43 training stories contain *usair*, 42 of them labeled acquisitions) is now computed and asserted in an appended
  block of `reuters_lda.py`. Across the fifteen scripts, assert lines went from 186 to 420. Every changed script was
  run from a fresh copy: existing output unchanged, new lines only appended, tracked files byte-identical.
- **Sources first.** Writers read the papers each page cites; where text extraction lost digits or glyphs (Hofmann
  1999a, Furnas et al. 1987, Deerwester et al. 1990, Wei and Croft 2006, the TopicGPT tables), writers and reviewers
  read the rendered page images. Works read only through another work are marked "Cited from"; works read only as an
  abstract (Gaussier and Goutte 2005, Girolami and Kabán 2003) are marked "Abstract only."

The part page was written alongside the articles, synced to their final text and reviewed last. Memos, reviews and
diffs are kept in `vault-claude/ir-topic-modeling-2026-12-21/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Topic Modeling | 1,143 | 3,386 |
| What Is Topic Modeling | 2,736 | 5,742 |
| Latent Semantic Indexing | 8,111 | 9,923 |
| Probabilistic Latent Semantic Analysis | 5,604 | 7,843 |
| Latent Dirichlet Allocation | 7,341 | 8,754 |
| Variational Inference for LDA | 3,707 | 6,132 |
| Evaluating Topic Models | 5,598 | 8,062 |
| Topic Models Beyond LDA | 3,982 | 7,505 |
| Total | 38,222 | 57,347 |

(Counted with `wc -w` over the whole file.)

- Every results paragraph is within 130 words.
- Coursework is gone from the pages ("the course had no assignment", "the last article of the course", the part
  page's course-materials section), and from the README and figure docstrings, with the old `/wiki/` routes.
- One sentence of SVD in Statistics credited Latent Semantic Indexing with a cause the revised page no longer states;
  it now gives what that page states.

## What the reviews found

Statements about this site's own experiments that were not true as written:

- **Latent Dirichlet Allocation:** the live demo's caption said raising alpha makes the sea/travel split less
  dominant. On the demo's model the split's exact probability rises from 0.2105 (alpha 0.05) to about 0.25 near alpha
  0.15 and falls to 0.1673 at alpha 1. A reviewer confirmed the values by enumerating all 1,024 assignments
  independently; `lda_gibbs_toy.py` now asserts them.
- **Latent Semantic Indexing:** the Cranfield MAP of 0.354 is for the unscaled projection; the textbook's scaled query
  map, which the page presents, gives 0.327, and with scaling two "every k" claims fail (MAP 0.222 at k = 500 and
  0.170 at k = 800, below cosine's 0.265). "Every column has unit length" holds for 1,398 of Cranfield's 1,400. The
  Reuters coherence of LSI's top terms (0.097) depends on scikit-learn's arbitrary sign; the more coherent end of each
  dimension gives 0.162.
- **Variational Inference for LDA:** the fitted topics hold no exact zeros (the smallest value is about 1e-188), and
  "the preference is the prior's" was limited to the unsmoothed comparison it was computed on.
- **Topic Models Beyond LDA:** NMF's and LDA's acquisition counts had been made two different ways (top words
  against news categories); both now count top words.

Sources stated beyond what they say:

- **Probabilistic Latent Semantic Analysis:** Hofmann's retrieval results are now given with their setup (the starred
  variants combine five models; every score is combined with cosine matching; no variance or test reported), and his
  Fig. 4 caption's K = 256 against the text's "128 factor model" is stated as the paper's own discrepancy. The
  parameter count credited to Blei, Ng and Jordan was the site's; theirs is now given. The claim that pLSA and NMF
  reach the same solution rested on Gaussier and Goutte, reachable only as an abstract; Ding, Li and Peng (2006) show
  the shared objective and dispute the same-solution proof.
- **Latent Dirichlet Allocation:** Geman and Geman proved one convergence theorem and only stated the other;
  Griffiths and Steyvers's single sample belongs to one analysis; Wallach et al.'s result holds at 50 topics, and
  their symmetric-behaviour claim rests on the patent abstracts only. "The most widely used topic model" had no source.
- **Latent Semantic Indexing:** Deerwester et al.'s best MED result at 100 factors was the largest number they tried.
- **What Is Topic Modeling:** Blei (2012) reports uses in political science, bibliometrics and psychology and only
  imagines history and literature; "collections usually need their own stop words" is contradicted by Schofield,
  Magnusson and Mimno (2017); Wei and Croft's qualification, cited through the textbook, was restored.
- **Evaluating Topic Models:** Chang et al.'s finding now carries its models and collections, and their author order
  is the proceedings' (Chang, Gerrish, Wang, Boyd-Graber, Blei); scikit-learn's perplexity is no longer said to have
  "nothing to do with prediction".
- **Topic Models Beyond LDA:** TopicGPT's LDA-over-BERTopic comparison has one exception in its own table; its
  run-to-run differences are the authors' suggestion, not their finding; Wei and Croft's LDA estimate alone hurt only
  in their preliminary experiments; the 8 to 22 percent range is computed from their tables (their printed 7.54 to
  21.64 includes a misprint).

Bibliography: two locked ids would have been lost. Golub and Van Loan (2013) and Horn and Johnson (2013), cited only
by Latent Semantic Indexing and never consulted, are recorded as removed. The lock now holds 3,239 works, against
3,234 before the part.

## Left for later

- **Untested causes.** Thirteen causes the pages mark as the site's reading are listed in the open-causes table, with
  the experiment that would test each, for one pass after the collection. One of them is already half done: the
  Evaluating writer's split of scikit-learn's bound into its parts.
- **The items left by parts 5 to 9.**
