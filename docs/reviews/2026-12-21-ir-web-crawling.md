# Information Retrieval, part 9: Web Crawling under the revised guide (2026-12-21)

Part 9 of the Information Retrieval collection covers the part's page and its ten articles, revised after part 8
([2026-12-21-ir-text-clustering.md](2026-12-21-ir-text-clustering.md), #397). Parts are merged one at a time, as the owner approved.

## Method

The method was the one used in parts 3 to 8. Every writer and reviewer was a Claude Opus 5.5 subagent, with one writer and one reviewer per page, and the same writer made the fix round.

The brief added part 8's lessons:
- a seeded comparison needs a test and the largest sample;
- "lowest", "best" and "every" claims are checked against all runs;
- a result is credited to the page that computes it;
- script copies need their sibling files.

It added two rules for this part:
- never fetch from an outside server with a crawler or a monitor;
- the site-crawl examples use a new crawl of a local copy of the site, dated.

- **Scripts run first.** The main session ran every script the pages name, from copies, before any writer started. All ten exited 0; the part has no tracked JSON results.
- **A new crawl of this site.** The main session ran `sitecrawl.py` against a local copy of the site at commit `a436370c`, served on 127.0.0.1. The crawl fetched 900 pages and found 57,309 links; robots.txt kept it from 3,220 URLs. The earlier 82-page crawl was dropped from every page.
- **Scripts owned by one page.** Each writer added asserts to its own page's scripts in the fix round:
  - `hits_math.py` (54 to 71 assert lines);
  - `monitor_schedule.py` (9 to 16);
  - `monitor_test.py` (new: a five-run test against a local server, then three cases of what a fingerprint of one element misses);
  - `pagerank_math.py`, `freshness_math.py`, `host_assignment.py`, `nearduplicate_math.py` and `deepweb_examples.py`.

  Worked problems that reused a textbook exercise's numbers now use new numbers, and their old asserts were replaced.
- **Shared scripts.** Four scripts used by more than one page were left to one agent at the end:
  - `crawl_trace.py`: 25 new asserts, including the ζ values of the in-degree problems, checked against mpmath.
  - `frontier_sim.py`: 22 new.
  - `examples.py`: 48 new, 23 of them gated to Python 3.11.0's robots.txt parser. These include the robots.txt served at `a436370c`, kept in the script as a dated literal.
  - `sitecrawl.py`: gained `--save` and `--check`. A second crawl at the same commit (again on 127.0.0.1) wrote the dated record `sitecrawl-2026-12-21.json` and reproduced every count the pages use. The run took 115.2 s against the first run's 112.1 s, and the four pages tied at 899 in-links came out in a different order.

  `--check` asserts the pages' figures and the crawl's makeup from that record, with no network:
  - the five pages fetched outside the library;
  - no library page missed;
  - no sitemap, llms.txt or bibliography URL fetched;
  - the 3,220 refused URLs are the bibliography index plus its 3,219 work pages, matched one by one to the bibliography lock at that commit.
- **Sources first.** Writers read Manning, Raghavan and Schütze (online edition) and the papers each page cites; reviewers checked every new quotation against them. Works read only through another work are marked "Cited from": Indyk and Motwani (through Charikar), and He, Patel, Zhang and Chang (2007, through Croft, Metzler and Strohman). Bergman (2001) was read in BrightPlanet's white-paper copy of 24 September 2001, not in the Journal of Electronic Publishing version.

The part page was written alongside the articles, synced to their final text and reviewed last. Memos, reviews and diffs are kept in `vault-claude/ir-web-crawling-2026-12-21/`.

## A finding about this site

While writing What a Web Crawler Does, the writer found that the site's robots.txt rule `Disallow: /bibliography?` misfired. The rule was meant for the bibliography's filtered and paged listing. Python's standard parser (`urllib.robotparser`, 3.11) drops a question mark with nothing after it, so it read the rule as `Disallow: /bibliography`, which blocks every work page. The crawl refused all 3,220 bibliography URLs for that reason. Google and Bing read the rule as written.

The rule was fixed in #399:
- `/bibliography?*` for parsers that read wildcards;
- literal prefixes for the listing's five query parameters;
- a test that reads the served file with Python's own parser.

The pages report the crawl as a record of commit `a436370c`, in the past tense for that rule.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Web Crawling | 1,234 | 3,313 |
| What a Web Crawler Does | 4,297 | 6,919 |
| Politeness and robots.txt | 3,764 | 6,511 |
| Crawler Architecture | 5,427 | 9,390 |
| Near-Duplicate Detection | 7,539 | 10,056 |
| Freshness and Recrawling | 5,209 | 7,516 |
| The Deep Web | 3,766 | 6,917 |
| Distributed Crawling | 4,218 | 6,776 |
| PageRank | 11,379 | 12,678 |
| HITS | 7,022 | 8,997 |
| Monitoring Websites | 2,564 | 5,098 |
| Total | 56,419 | 84,171 |

(Counted with `wc -w` over the whole file.)

- Every results paragraph is within 130 words.
- Coursework is gone from the pages, from script comments and from figure docstrings, along with the old `/wiki/` routes. That covers "the course text", the part page's course-materials section and the map paragraphs.
- The toy web's page `uni.edu/csc790`, a course code, is now `uni.edu/seminar`. The figure was regenerated and synced to blob storage.

## What the reviews found

Statements about this site that were not true as written:

- Several pages said "this site's 900 pages". The crawl fetched 900 pages and was refused 3,220 more.
- Politeness gave this site's robots.txt as a case of the old parser letting `.bib` files through. The same file's `/bibliography?` rule blocked them anyway. The example is now a made-up file, run on Python 3.11.0.
- Monitoring Websites said an unchanged page always costs a bodiless 304. That holds only while the validator is unchanged.
- Crawler Architecture's enforced delay counted 900 gaps; 900 requests have 899.

Sources stated beyond what they say:

- **HITS:**
  - The page said stopping after five rounds ranks the wrong page first. That happens only in one update order: authority first, Kleinberg's order, where the wrong page leads through round 6. Updating hub scores first, as the textbook does, puts the right pages ahead from round 4.
  - PageRank was listed as a repair of HITS.
- **PageRank:**
  - It cited Langville and Meyer (2006), which had never been consulted. The book is removed; its claims were re-sourced to Haveliwala and Kamvar or cut.
  - It stated an eigenvalue result for the raw link matrix instead of the repaired one, and dropped "usually" from a Brin and Page quotation.
- **The Deep Web:**
  - It said Bergman's "400 to 550 times" were both "by data volume". 400 is by bytes and 550 by documents.
  - Bergman's totals were computed for 100,000 sites, though his text multiplies by 200,000 (his notes 39 and 44). His per-site mean rests on a few very large sites.
- **Freshness and Recrawling:** it said Cho and Garcia-Molina found the opposite of the "visit fast pages more" intuition. They found it holds up to a point, and that visiting in proportion to change is never fresher than visiting equally.
- **Distributed Crawling:**
  - Its hashing loads counted hosts, not pages.
  - Its claim that an index divided by host suits every query is now "on many queries", as IIR §20.3 says.
  - Its Link Database figures had lost their conditions.
- **Crawler Architecture:**
  - It dropped RR-173's conditions: the seen-URL test limited the pace only once its table outgrew the file cache, and the batched version's throughput still fell.
  - It dropped the scope and attribution of Olston and Najork's summary of the ordering studies.
  - It dropped the topics and hedges of Chakrabarti et al.'s focused-crawl results.
- **What a Web Crawler Does:**
  - Its closing said any seed in the core reached the same ten pages. A third seed reaches a different set.
  - It gave a lower bound rounded up (77 for 76.6 percent).
- **Near-Duplicate Detection:**
  - MinHash's exact agreement probability now carries its condition, a uniformly random ordering.
  - Henzinger's result is scoped to her sample.

Bibliography: four locked ids would have been lost.
- Two works dropped as not consulted or no longer cited are recorded as removed (#398, 410): Langville and Meyer (2006), and Cho and Garcia-Molina (2003, TODS).
- Two undated entries gained their dates, and their old ids are aliases of the new ones: Google's JavaScript SEO guide (2026) and sitemaps.org (2016).
- The lock now holds 3,234 works, against 3,219 before the part.

## Left for later

- **Untested causes.** Eight causes the pages mark as the site's reading are listed in the open-causes table, with the experiment that would test each, for one pass after the collection.
- **The robots.txt fix in other parsers.** A parser that does not read wildcards may still fetch `/bibliography/<id>.bib`, because that rule cannot be written without a wildcard. The file holds the same record as the work's page.
- **The items left by parts 5 to 8.**
