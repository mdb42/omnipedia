# Data Science part 1, Introduction to Data Science, under the revised guide (2026-12-26)

The first part of the Data Science collection's wording pass. Pages: `introduction-to-data-science` (the part's page),
`why-data-science`, `history-of-data-science`, `data-science-lifecycle`, `careers-in-data-science` and
`ethics-in-data-science`. The collection page `data-science.md` changed only in one link text; it is rewritten after the
last part.

## Framing (owner, 2026-12-26)

The pages came from course notes written without regard to AI assistants, which are now ordinary in the field. The owner
agreed to four changes for the collection: checking and verification across many steps as its running thread; the Python
part may be restructured toward silent failures; a new article, Verifying a Multi-Step Analysis (listed as planned on
the part's page, written after its experiment); and a seeded experiment in which models write analysis code for
wrangling tasks with planted traps, counting silent errors and the checks that catch them (`tools/experiments/
assistant-code/`, on its own branch, designed so that other models, frontier ones included, can be added later). In this
part each article gained one worked silent error and the check that finds it, and a statement of what the evidence on AI
assistants shows at its own strength.

## Method

As in the Machine Learning parts: one writer per page under a shared brief, an independent reviewer (fact diff against
the live page, scripts rerun from a separate checkout, sources checked), a fix round by the writer and a re-check by the
same reviewer. The part's page was written last from the final articles and reviewed the same way. Scripts ran under the
system Python 3.13 and reproduced their committed output before the pass; each gained an appended block asserting the
numbers the page credits to it, and the earlier output lines are unchanged (the history script's timeline line changed
with the Naur date, below).

Overlap: the Stack Overflow 2025 developer survey is reported in full on Careers in Data Science; Why Data Science and
the History keep one sentence with its population, linking there.

## New results

- Why Data Science: a seeded simulation in which an exposure lowers an outcome by 0.5 and a confounder raises both gives
  a coefficient of +1.631 without the confounder; adding a variable that raises $R^2$ to 0.956 cuts the estimate to a
  fifth of the true effect, worse than the adjusted model with the lower $R^2$.
- Data Science Lifecycle: the misread NHANES fasting weight. Treating the zero weights as ordinary admits 123 adults whose
  fast was outside the required 8 to 24 hours, without an error, and sensitivity moves from 0.470 to 0.445; a row count
  against the codebook catches it.
- Ethics in Data Science: with fields drawn independently and uniformly, whenever the combinations at least match the
  people in number, more than a share $e^{-1} \approx 0.37$ of them is expected to be unique (derived on the page and
  checked against a simulated town for 30 seeds).

## Errors fixed in the old pages, and in the drafts

- Why Data Science: the old page said every number in its prediction paragraph was measured on held-out data; three were
  training figures or an exact Bayes error. The training $R^2$ 0.518 now stands beside its cross-validated 0.484. The
  claim that no fit statistic separates the simulated models was false for that table and is now the closing's narrower
  reading. The unequal false positive rates (0.363 and 0.062) hold for one common threshold, now stated. Hernán, Hsu and
  Healy's teaching passage restated with their words and pages.
- History of Data Science (retitled from "A Historical Overview of Data Science"): the closing claimed more than the body
  for Graunt and Nightingale; Donoho §8.2 had been made causal; Naur's 1966 "datalogy" item could not be read (ACM
  refused the download) and no consulted work cites it, so the claim and entry were removed, "datalogy" is dated 1968
  from Cao, and the timeline figure was regenerated. Nightingale's "near 90 per cent" is 89.6% of the deaths from disease,
  not of all deaths (83.3%).
- Data Science Lifecycle: Mason and Wiggins's "Validation does not necessarily mean the model is 'right'" belongs to their
  modeling step, not the last; Ouyang et al. measured one OpenAI model on code-generation benchmarks (contest, interview
  and short function problems), not contest problems alone; "had not fasted" was stronger than the NCHS criterion in
  five places.
- Careers in Data Science: the page no longer calls figures it does not evaluate "right" or "correct"; the skills core is
  named in part by each of three sources, not agreed by four. The Anthropic Economic Index figures carry the condition in
  Handa et al.'s Appendix C that the feedback sample "likely differs from regular Claude.ai usage".
- Ethics in Data Science: the HIPAA sentences now name protected health information and limit "minimum necessary" to the
  disclosures it covers; the ASA principles keep their conditions ("when applicable", "to the extent legally required");
  the NHANES income ratio's cap is coded for disclosure concerns, as DEMO_J says; a field called harmless alone is now
  the computed figure (date of birth alone leaves an expected 22.3% of the town unique).
- Part page: "unit" and course wording removed; the false "every number comes from a script" and the old claim that each
  article ends with open questions removed. Six references are copied character for character from the articles that
  consulted them, and each claim restates its article at no greater strength (checked by the reviewer).

## Sources not rechecked

- The Bureau of Labor Statistics answered 403 to automated requests during the pass; Careers Worked problem 2 compares
  retired editions of the Occupational Outlook Handbook through archive copies, which the reviewer kept. The BLS figures
  were not rechecked against bls.gov.
- EUR-Lex refused the download; the GDPR paragraph in Ethics is unchanged in substance and not rechecked.
- Tukey (1962) and Breiman (2001) on Project Euclid, the CRISP-DM foreword and Davenport and Patil (2012) were refused or
  behind bot checks; their claims are unchanged.
- The Belmont Report was read in the Federal Register on govinfo (official). Donoho (2015) was read in the author's
  version on an MIT course page, the first copy tried.

Openings over the guide's soft 150 words (Ethics 182, Careers 175, Lifecycle 157, Why 156, History 152) and the part
page's results paragraph (181) carry conditions, not inflation; each was judged so by its reviewer. The lifecycle page's
diabetes cut-offs are uncited, as before the pass.

## Scripts, figure and bibliography

Each article's script asserts the numbers its page credits to it. The history timeline (1966 to 1968) was regenerated and
synced to blob storage (manifest updated). Bibliography: Naur (1966) recorded as removed; the eCFR entry for 45 CFR
rewritten, with the old id aliased to the new; a title override for Brynjolfsson et al. (2026), whose title the parser
cut at the question mark. Lock refreshed.

## Records

Ledger: six `guide-rewrite-1` rows. Briefs, memos, reviews and fact diffs are archived in the owner's private notes.
