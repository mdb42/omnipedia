# Data Science part 3, Data Wrangling, under the revised guide (2026-12-27)

The third part of the Data Science collection's wording pass. Pages: `data-wrangling` (the part's page),
`introduction-to-data-wrangling`, `grouping-and-pivot-tables`, `structuring-data`, `cleaning-data`, `enriching-data`
and `data-engineering`.

## Framing

The collection's thread (owner, 2026-12-26) is checking work across many steps, and wrangling is where it is most
direct: every step changes the table, and most wrong results come without an error. As in part 2, each silent failure a
page shows is paired with the check that catches it, run on the failure in the page's script and asserted to fire, and
with what that check cannot see, tested where it could be (a range check that passes weights 20 kg from the measured
value; a Saturday check that misses 12 of 112 swapped dates; a table digest that covers 5 of the weekly file's 30
columns, unchanged when every septicemia count is raised by 1).

## A source file changed during the pass

The weekly deaths file (NCHS, data.cdc.gov dataset 3yf8-kanr) changed form while the part was being prepared. Its
classic CSV export was found answering 410 Gone on 26 December 2026; the response gives the export as deprecated on 7
October 2026 and shut off on 22 December 2026, and the dataset's rows were last updated on 21 January 2021. The v3
export quotes every non-empty field and writes counts with thousands separators ("3,381"): read with no options, 12 of
its 13 count columns are text, and a grouped sum joins the strings without an error (under pandas 3.1.1 the dtype is
`str`, so a test for `object` misses them; `is_numeric_dtype` catches them under both versions). Parsed with
`thousands=','`, the five pinned columns give the SHA-256 the scripts pinned before the change, so no derived number on
the site moved. The loader fix (`distdata.weekly_path()` and `weekly_raw()`) shipped first, in #12. Cleaning Data
carries the full case; Data Engineering the file's bytes against the table digest and a SQLite load that gives 24 of 52
state totals too low without an error; Structuring Data and Enriching Data keep a few sentences specific to them.

## Method

As in parts 1 and 2: one writer per page under a shared brief, an independent reviewer (fact diff against the live
page, scripts rerun from a separate checkout, sources checked), a fix round by the writer and a re-check by the same
reviewer; the part's page was written last from the final articles. Scripts ran under the system Python 3.13.5 with
pandas 2.2.3 and NumPy 2.2.5; behaviour under other versions was run in scratch environments built for the pass from
PyPI (pandas 3.1.1 and 3.1.2 with NumPy 2.5.5), whose versions the pages state. Each script gained appended blocks
asserting every number its page gives; earlier output lines are unchanged, except that `data-engineering.py` now reads the
v3 export (its file-level numbers changed with the file: 2,441,167 bytes before, 3,030,630 now; compressed by rows
375,208 then 397,260, by columns 237,857 then 240,096) and stores the minimally quoted row size for the figure's new bar.

## Corrections to the old pages

Among them: the NHANES blood pressure file has a fourth reading column (BPXSY4/BPXDI4, present for 451 of the 5,247
adults), so counts are now scoped to the first three columns (283, not 286, adults have no reading in all four); a join
of integer to text codes raises an error, and only the `astype(str)` repair drops states silently; pregnancy status is
withheld outside ages 20 to 44, not inapplicable; summing the Census rows counts each resident three times, not twice;
a claim that every join on the site uses `validate` was false within its own script; the 80% share of time spent
wrangling is traced to Dasu and Johnson (2003) by two of the three sources that state it, and the third gives none; the
grouping page's within-band gaps are 1.1 to 6.1 mm Hg (its opening said 1.8, found by the part page's reviewer).

## For the owner

- **The fourth reading column.** Using BPXSY4 would change the 5,247 adults and every blood pressure mean built on
  them (Confidence Intervals and Coverage, The pandas Package and this part use them); the overall systolic mean would be
  126.349 against 126.360 (a reviewer's computation, not asserted). This pass scoped the wording instead.
- **Types of Numerical Data** classifies the 15 adults without a diastolic reading by systolic alone (816 elevated and
  1,097 stage 1, against 815 and 1,095 over the 5,232 with both readings); that page is outside this pass.
- **Terms blocks.** None of the six articles has one; a decision for the collection.

## Lesson

A range in an opening was copied from a draft and not recomputed from the values the body and script assert; writer and
reviewer both passed it. Openings' ranges are now checked against the asserted values (added to the brief).
