# The Data Science collection page under the revised guide (2026-12-28)

The collection's landing page, `data-science`, rewritten after all four parts (Introduction to Data Science, Python for
Data Science, Data Wrangling, Data Exploration) were revised. One writer under the shared brief with a section for this
page, an independent reviewer (fact diff against the live page; every claim about a part checked against the part page
or article, every number found on a part page, an article or a neighbour page), a fix round, a re-check by the same
reviewer, and a final read by the main session.

## What changed

- The opening says what the four parts cover, what belongs to Machine Learning, Databases and Statistics, and, once,
  what the parts have in common: most of their failures raise no error, and each is paired with the check that catches
  it, where one does, and with what that check misses.
- One case from two parts shows both halves: the NHANES zero that pandas' SAS reader returns as $5.4 \times 10^{-79}$.
  In the glucose file a count against the codebook (2,711 positive weights) catches it, because it changes how many
  records a filter keeps (The Data Science Lifecycle); in the blood pressure file the codebook's count of 6,302 first
  systolic readings passes it, because it changes only values, and the documented rule that readings are even flags
  all 385 (Introduction to Data Wrangling).
- Paragraphs on the data, on scripts and library versions, and on reading order replace the old "How these articles
  are written" section. Each part's entry now says what the part establishes, with its limits, from the revised part
  page; each list matches its part page (slugs and order, including the planned Verifying a Multi-Step Analysis) and
  each item says what its article establishes. A section on the same subjects in other collections, and a closing
  marked as the site's reading: a result can be trusted as far as its steps can be redone and checked against
  something they did not produce, and only for the faults that move what those checks compare.

## Old claims removed

Not supported by the revised parts: examples drawn from "the datasets shipped with scikit-learn or the UCI Machine
Learning Repository" (the parts run on NHANES, Census and NCHS files, with Old Faithful and the wine data); "every
number in an article is produced by a script" (the articles also report their sources' numbers); James et al. as the
chief text, and the references to it, to Hastie et al. and to Gelman et al., which nothing on the page now cites.

## Corrections to part pages

Found by the writer and the reviewer, checked by the main session:

- **introduction-to-data-science:** quoted Nightingale's "near 90 per cent" without a reference entry; the entry from
  history-of-data-science is added.
- **data-wrangling** and **enriching-data:** "confirmed the repaired join to within 0.3%" and "agreed to within 0.3%";
  869.7 against 867.0 is 0.31%, so both now say the rates differ by 0.3%. data-wrangling's "6,302 first readings" now
  says "first systolic readings", which is what the codebook counts (`BPXSY1`).
- **data-exploration:** said each article ends with its terms; Best Practices for Visualizing Data and Tools for
  Visualizing Data have no terms block, so it now says four of the six define their terms before the worked problems.

## Review findings fixed

Two must-fixes: the 385 zeros were placed among the 5,247 adults (83 of them are; the rest are elsewhere in the file),
and "the same check" caught and missed the fault, when the two checks are different counts against the codebook. Nine
should-fixes, among them the 325 zero-weight records named as 145 without a blood specimen and 180 who did not meet the
fasting criterion, the lifecycle's deployment called simulated, and seaborn and plotly taken out of the list of runs
made because behavior depends on the version.

## For the owner

- The scope paragraph is 170 words (lint warns above 150); its exclusions take the room, and the reviewer found no
  inflation.
- The planned Verifying a Multi-Step Analysis is listed without a description, as on its part page; it is written after
  the assistant-code experiment has results.

## Records

Ledger: one `guide-rewrite-1` row for data-science and one `changes-1` row for each corrected part page. Brief, memo and
review archived in the owner's private notes.
