# Information Retrieval, part 7: Text Classification under the revised guide (2026-12-21)

The seventh part of the Information Retrieval collection, the part's page and its seven articles, revised after part 6
([2026-12-21-ir-probabilistic-retrieval.md](2026-12-21-ir-probabilistic-retrieval.md), #395). Merged part by part, as
the owner approved.

## Method

As in parts 3 to 6, every writer and reviewer was a Claude Opus 5.5 subagent, one writer and one reviewer per page,
with a fix round by the same writer. The brief added part 6's lessons: compute every printed number from unrounded
values, look at a source's page image before reporting that it contradicts itself, check a claim "for every case" on
every case, and leave shared scripts to one agent.

- **Scripts run first.** Before any writer started, the main session ran every script the part's pages name, from
  copies outside the repository: `reuters_more.json`, `toy2d.json` and `ltr.json` came out byte-identical, and
  `china_japan.json` and `reuters_knn.json` equal to the tracked files except in float digits below 1e-9. Writers and
  reviewers read the printed output instead of rerunning (the Learning to Rank experiment takes about 23 minutes).
- **Pages' own scripts.** Each writer added asserts to its page's own scripts in the fix round, and the scripts were
  rerun from copies with their JSON unchanged: `fs_worked.py` (39 asserts), `toy2d.py` (37), `reuters_knn.py` (21,
  from none), `resubstitution.py` (6, from none) and `ltr_example.py` (43 checks of the page's experiment, from none in
  that section).
- **Two shared scripts.** `reuters_more.py` (three pages) and `china_japan.py` (two pages) were left to one agent at the
  end: 29 to 168 and 47 to 122 asserts. They now print the numbers the pages stated but no script printed (the *grain*
  top-ten lists, the median document frequency of 178.5, the counts of positively associated terms, the lookup
  table's duplicate counts), and `china_japan.py` asserts the new Problem 1 shared by Naive Bayes and the Bernoulli
  model as exact fractions.
- **Sources first.** Writers read Manning, Raghavan and Schütze (online edition, page images where text extraction was
  unclear), Sebastiani (2002, arXiv preprint), Sahami et al. (1998), Lewis (1998), Chen and Goodman (1998), McCallum and
  Nigam (1998), Domingos and Pazzani (1997), Rennie et al. (2003), Niculescu-Mizil and Caruana (2005), Yang and
  Pedersen (1997), Forman (2003), Yang and Liu (1999), Fan and Lin (2007), Joachims (1998, 2002), Cortes and Vapnik
  (1995), Ng and Jordan (2002), Chapelle and Chang (2011), Burges, Ragno and Le (2006), Cao et al. (2007), Liu (2009)
  and Nogueira and Cho (2019). Works read only through another work say "Cited from".

The part page was written alongside the articles, synced to their final text, and reviewed last.

Memos, reviews and diffs are kept in `vault-claude/ir-text-classification-2026-12-21/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Text Classification | 945 | 2,841 |
| The Text Classification Problem | 3,013 | 6,109 |
| Naive Bayes Classification | 7,198 | 9,443 |
| The Bernoulli Model and Why Naive Bayes Works | 5,417 | 8,226 |
| Feature Selection | 7,247 | 9,899 |
| Evaluating Classifiers | 4,820 | 7,179 |
| Vector Space Classification | 7,319 | 9,642 |
| Learning to Rank | 6,099 | 8,401 |
| Total | 42,058 | 61,740 |

Every results paragraph is within 130 words. Coursework is gone from the pages ("the course text", "this unit", the
part page's course materials section) and from script comments. Worked problems that reused a textbook exercise's
numbers (Naive Bayes Problems 1 and 5, the Bernoulli model's Problem 1, Feature Selection Problem 1, Vector Space
Classification Problems 1 and 4, Learning to Rank Problems 1 and 2) now use new numbers, credited, and the scripts
assert them. Naive Bayes and the Bernoulli model share one Problem 1, on which the two models decide differently.

## What the reviews found

Strength and scope were again the largest class of error:

- Feature Selection gave Yang and Pedersen's five-measure comparison for two collections (it was run on Reuters-22173
  only), presented the page's own point about term absence as their finding, and said the order of the measures'
  peaks reversed on Reuters-21578 (it does not). Its "mutual information peaked at 10 features" holds for macro-F1;
  its best micro-F1 comes at 10,000.
- The Bernoulli model's old page said the model "falls behind everywhere"; it leads on WebKB in McCallum and Nigam.
  Its opening said overcounted evidence always pushes probabilities toward 0 or 1; the page's own derivation shows
  that holds only where that evidence does not conflict with the rest (the part page's writer caught it).
- Naive Bayes lost "for micro-F1" from the development split's choice of smoothing constant and Lewis's
  qualification that the problem is "somewhat less extreme for classification tasks".
- The Text Classification Problem's lookup table recognizes no *grain* test story only when keyed on exact text: keyed
  on bags of terms without numbers it recognizes 31 test stories, 9 about grain. The writer's count, checked by the
  main session, corrected the reviewer's (1, which is the count with only spacing ignored).
- Learning to Rank gave the Yahoo! sets 700 features (519 and 596), dropped Cao et al.'s "appears to be" and set
  BERT's relative MS MARCO gain beside Cranfield's absolute gains.
- Vector Space Classification said Rocchio's simulated error could not be told from the best possible; on the same
  test points the best rule errs on 0.1245 against Rocchio's 0.129.

The reviews also corrected the old pages against their sources and scripts:

- Learning to Rank's MAP gain was 0.007 to 0.009, not 0.008 at most, and its account of query 185 contradicted the
  script's own features: abstract 864 rises above 856 through query likelihood, coverage and TF-IDF, against BM25 and
  title BM25.
- Evaluating Classifiers called 2,787 positive test labels "positive test decisions" (the classifier made 3,584), and
  its training-minus-test gap is 0.025 from unrounded values, not 0.026.
- Vector Space Classification's k "from 10 to 100" is 50 to 100 in the textbook.
- Naive Bayes's top ten *grain* weights do not include *rice*, and the textbook's reading of Example 13.1 holds only
  once the prior is added.
- Writing asserts found two more misrounded numbers, both from summing rounded values: Vector Space Classification's
  per-category sums (+0.390 and +0.031), and the reviewer's query 185 contributions in Learning to Rank, taken from the
  rounded JSON, which the page never printed.
- Bibliography: Naive Bayes no longer cites Manning and Schütze (1999), which it had not consulted; the old id is an
  alias of Chen and Goodman (1998), the work that now carries the same claim.

## Left for later

- Seeds that match course numbers: 790 in `china_japan.py`, `fs_worked.py`, `reuters_more.py`, `toy2d.py` and
  `infnet_example.py`, and 742 in `reuters_more.py`. `ltr_example.py`'s reference-pass seed, which feeds no page number, was changed to 20261221 by its writer.
  Changing the others would change the numbers on their pages. For the owner.
- Learning to Rank's running example on the textbook's Table 15.3 is in effect the answer to Exercise 15.8; it is kept
  as a credited example, with the figure that plots it. For the owner.
- The Bernoulli model's writer asked whether to run an experiment that separates the causes of the Bernoulli model's
  decline and of Naive Bayes's miscalibration; the page says both are untested.
- The items left by parts 5 and 6.
