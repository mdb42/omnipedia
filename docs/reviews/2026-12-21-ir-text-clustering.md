# Information Retrieval, part 8: Text Clustering under the revised guide (2026-12-21)

The eighth part of the Information Retrieval collection, the part's page and its eight articles, revised after part 7
([2026-12-21-ir-text-classification.md](2026-12-21-ir-text-classification.md), #396). Merged part by part, as the
owner approved.

## Method

As in parts 3 to 7, every writer and reviewer was a Claude Opus 5.5 subagent, one writer and one reviewer per page,
with a fix round by the same writer. The brief added part 7's lessons: compute sums and differences from unrounded
values, make the opening agree with the body, never change a random seed, mark an untested cause as the site's reading
and list it for a later pass instead of running the experiment, and mark works not consulted "Cited from". The review
instructions added one step: state the page's opening (and closing) claims and find the body sentence that supports
each.

- **Scripts run first.** Before any writer started, the main session ran every script the part's pages name, from
  copies outside the repository. Every tracked JSON file came out byte-identical (`cluster_hypothesis_more.json`,
  `mixture_em.json`, `reuters_hac_samples.json`, `reuters_labels.json`, `reuters_restarts.json`,
  `reuters_spherical.json`). Writers and reviewers read the printed output instead of rerunning the long runs
  (`reuters_kmeans.py` takes about 20 minutes, `cluster_hypothesis_more.py` about 13).
- **Pages' own scripts.** Each writer added asserts to its page's own scripts in the fix round, and the scripts were
  rerun from copies with their JSON unchanged: `cluster_hypothesis_worked.py` (54 to 80 asserts),
  `mixture_em.py` (83 to 90), `reuters_hac_samples.py` (15 to 19, in its `--check` path) and `textbook_eval.py` (15,
  from none). A rerun of `mixture_em.py --reuters` changed the last digit of 7 of 30 stored NMI values; the tracked
  file was kept and every printed figure is unchanged.
- **Shared scripts.** Five scripts used by more than one page were left to one agent at the end: `eval_worked.py`
  (84 to 131 asserts), `lloyd_worked.py` (67 to 115), `hac_toy.py` (65 to 89), `reuters_kmeans.py` (36, from none) and
  `reuters_labels.py` (34 to 53). They now assert the new worked problems (three copies in Evaluating Clusterings,
  points 0, 3, 4 and 6.5 in Hierarchical Clustering), and `reuters_labels.py` computes the 150-run seeding comparison
  from the stored runs. Asserting K-means in Practice's table of RSS by K found its K = 15 entry rounded twice
  (6,283.48 printed as 6,283.5, then 6,284); with 6,283 the problem built on the table has the breakpoints 16.8 and 23.2
  (were 17 and 23) and the bound 27.33 (was 27.22), and the scripts assert the exact values.
- **Sources first.** Writers read Manning, Raghavan and Schütze (online edition) and the papers each page cites, and
  reviewers checked every new quotation against them. Works read only through another work say "Cited from":
  Rousseeuw (1987, download refused), Hubert and Arabie (1985, paywalled), Lloyd (1982), MacQueen (1967) and Kaufman
  and Rousseeuw (1990); Lance and Williams (1967) and Milligan were read in abstract only. Wu (1983) and Schwarz (1978)
  were behind a bot check and were not reread; the sentences that cite them are unchanged and agree with the EM
  Algorithm page.

The part page was written alongside the articles, synced to their final text, and reviewed last.

Memos, reviews and diffs are kept in `vault-claude/ir-text-clustering-2026-12-21/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Text Clustering | 960 | 2,970 |
| Clustering and the Cluster Hypothesis | 6,349 | 8,625 |
| The k-means Algorithm | 6,956 | 8,565 |
| K-means in Practice | 7,552 | 9,554 |
| Model-Based Clustering and the EM Algorithm | 7,050 | 8,593 |
| Evaluating Clusterings | 6,119 | 7,978 |
| Clustering Measures Corrected for Chance | 3,541 | 5,276 |
| Hierarchical Clustering | 5,806 | 7,527 |
| Linkage Properties of Agglomerative Clustering | 5,710 | 7,646 |
| Total | 50,043 | 66,734 |

Every results paragraph is within 130 words. Coursework is gone from the pages ("the course text", the part page's
course materials section) and from script comments, and the old `/wiki/` routes from the figure scripts' docstrings.
Worked problems that reused a textbook exercise's numbers now use new numbers, credited, and the scripts assert them:
Evaluating Clusterings works its copies problem for three copies (the exercise asks for two), and Hierarchical
Clustering shows complete linkage's non-optimal two-cluster level on points 0, 3, 4 and 6.5 (the textbook's own
counterexample uses 1, 4, 5 and 8). Model-Based Clustering answers the textbook's Exercises 16.15 to 16.19 in its
body, as analysis of the textbook's Table 16.3, and credits them, as Learning to Rank does with Table 15.3.

## What the reviews found

Statistical claims made on too little were the weightiest class of error this time:

- K-means in Practice said k-means++ found clusterings closer to the Reuters categories than random seeding, on the
  medians of 30 seeds, and argued from overlapping interquartile ranges. Over all 150 stored runs of each seeding the
  NMI medians are 0.461 and 0.464 (Mann-Whitney p = 0.49); the 30-seed p-values (0.08 for NMI, 0.04 for the adjusted
  Rand index) are now given with them. Its "lowest-RSS clustering" was the lowest of ten k-means++ runs: the 150-run
  sets went lower.
- The Cluster Hypothesis said cluster pruning kept "less than half" of exhaustive precision at 10; that holds for the
  median over 30 leader draws, and the interquartile range reaches both sides of half.
- Evaluating Clusterings said purity charges the Reuters clustering for neither of its two departures from the
  categories; purity charges one cluster for 1,400 of its 1,913 errors, and misses only how those stories spread and the
  split of `earn`.

- K-means in Practice's table of RSS by K had one entry rounded twice (above, under Method); the problem that uses
  the table changed with it.

Sources read against the pages:

- The Cluster Hypothesis had Croft, Metzler and Strohman reporting "the same pattern" as Voorhees; their TREC results
  disagree with her INSPEC result the other way. It gave one of Hearst and Pedersen's two conjectured reasons and
  overstated Voorhees's "seemed to have little effect".
- Model-Based Clustering gave Dempster, Laird and Rubin a priority their own paper disclaims (Baum et al. had proved
  the monotone likelihood for their case; Hasselblad observed it), said k-means from the textbook's seeds misses what EM
  finds (true of smoothed EM, not exact EM), and left RAPTOR undated.
- The k-means Algorithm overstated the flaw Aloise et al. found in Drineas et al.'s hardness proof, and gave Sculley's
  sparse-centre figures without their mini-batch settings.
- Hierarchical Clustering explained chaining by "a merge is never undone"; chaining comes from single linkage's
  criterion, which the worked problem shows is optimal at each level by its own measure.
- Linkage Properties gave the inversion without its centroid scope, the wrong mechanism for single linkage's
  properties in the closing, and Gower and Ross a connection their own paper credits to earlier work.
- Clustering Measures Corrected for Chance dropped the condition on Vinh et al.'s recommendation and stated
  scikit-learn's current default with no version or date.
- Closings and openings stating results without the body's conditions were caught by the new review step on four
  pages, among them the part page's Bernoulli-against-k-means comparison (binary against TF-IDF vectors, 30 runs) and
  its claim that neither RSS nor likelihood rose with agreement (RSS did, at ρ = +0.30 over 300 runs).

Bibliography: the part page no longer cites Jain (2010), which nothing on the site cited and which could not be
consulted; the old id is an alias of Manning, Raghavan and Schütze (2008), the work the page now relies on for the same
overview. The undated scikit-learn `KMeans` entry became a dated one, and its old id is an alias of the new one.

## Left for later

- Sixteen causes the pages mark as the site's reading are listed, with the experiment that would test each, for one
  pass after the collection, as the owner decided for part 7's.
- A locked bibliography id can only be redirected to another work; a work the site stops citing has nowhere better to
  go. A "removed" state answering 410 would be more honest. For the owner.
- How This Search Works gives page counts for its examples (a split suggestion, a stemmed term, two phrases). Part 8
  made its "kmeans" example false (the clustering pages now name `reuters_kmeans.py` in their text), and three other
  counts had drifted as the library grew (45 to 67, 3 to 7, 145 to 375). All are corrected in this PR; a test that
  checks the page's table against the index, or counts the page computes, would keep them true.
- The items left by parts 5 to 7.
