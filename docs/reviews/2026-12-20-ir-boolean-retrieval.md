# Information Retrieval, part 3: Boolean Retrieval under the revised guide (2026-12-20)

The third part of the Information Retrieval collection, the part's page and its seven articles, revised after part 2
([2026-12-20-ir-text-processing.md](2026-12-20-ir-text-processing.md)). Merged part by part, as the owner approved.

## Method

As in part 2, every writer and reviewer was a Claude Opus 5.5 subagent, and the writer brief added part 2's
lessons. Those were: textbook exercises in worked problems take new numbers; a number a page says its script
checks must be asserted; estimates are kept apart from measurements; library versions are stated; and the closing
principle is stated in full only in the closing.

Two steps were new in this part:

- **Reviewers ran a script check.** `vault-claude/assert-coverage/coverage.py --results` lists the results paragraph's
  numbers that no script assert contains. Reviewers also listed every number a page attributes to a script that the
  script only printed.
- **Writers updated their own scripts in the fix round:** new worked-problem data, the asserts the review listed, and
  coursework wording in comments. Each script had to exit 0 under the project's Python 3.11 (NLTK 3.10) and the
  system Python 3.13 (NLTK 3.9). So when a page was committed, its claim that a script checks its numbers was
  already true.

The part page was written alongside the articles, then synced to their final text before its own review.

Memos, reviews and diffs are kept in `vault-claude/ir-boolean-retrieval-2026-12-20/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Boolean Retrieval | 851 | 2,790 |
| The Boolean Retrieval Model | 5,245 | 6,804 |
| Intersecting Postings Lists | 7,716 | 9,614 |
| Skip Pointers | 4,216 | 6,287 |
| Phrase and Proximity Queries | 5,667 | 7,621 |
| Parsing and Evaluating Boolean Queries | 5,166 | 6,550 |
| Optimizing Boolean Queries | 3,716 | 5,307 |
| Boolean Search in Practice | 4,218 | 6,956 |
| Total | 36,795 | 51,929 |

Every results paragraph is within 130 words. The part's last coursework traces are gone: an assignment section, its
homework links and "HW01".

## What the reviews found

Strength and scope were again the largest class of error. Examples:

- "lower the cost" for methods that only can;
- a p-norm gain claimed for all settings when it held for two of five;
- a stop word "in almost every document" when that held only for the commonest;
- an independence note quoted under the wrong formula (Selinger et al., AND, not OR).

Writers' closing principles were stated too broadly three times, once contradicting the page's own example (phrase
cost; list interleaving; when skipping pays).

The writers also found errors in the live pages and fixed them. In the old pages:

- an example was described as an indexing method when it is a query parse (phrase queries);
- the old wording of a paper's contribution did not match the paper (Demaine et al.; Moffat and Zobel);
- block-max indexes were said to store "the highest score any document can receive";
- the De Morgan rewrite was credited with avoiding a complement;
- the site's search was described as ranked by BM25F alone, when free-text results fuse BM25F with a dense ranking.

Worked problems from the textbook's exercises now use new data (Cassius and Portia; a new Shakespeare query; new
lists, phrases and frequencies), and every script asserts them. Blair and Maron (1985), previously cited on trust,
was read and is cited with pages. A sibling page, Search in Professional Domains, was corrected: Turtle's experiments
used Westlaw's own data, two collections, not one test collection.

Bibliography: three dropped references keep their ids as aliases to the works that replaced them on their pages.
Aho et al. (2006) maps to Wirth (1996), Cooper (1988) to Mooers (1961), and Kraft and Buell (1983) to Salton, Fox
and Wu (1983).

## Left for later

- The two part pages place their sources differently: Text Processing and Indexing in the results paragraph,
  Boolean Retrieval in paragraph 4, because its results paragraph is at the limit. For the owner, if it matters.
- `coverage.py` misses asserts spread over several lines or written as ranges; parsing with `ast` would fix it.
