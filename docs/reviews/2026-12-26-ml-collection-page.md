# The Machine Learning collection page under the revised guide (2026-12-26)

The collection's landing page, `machine-learning`, rewritten after all six parts (Supervised Learning, Evaluating Model
Performance, Decision Trees, Ensemble Techniques, Artificial Neural Networks, Unsupervised Learning) were revised. One
writer under the shared brief with a section for this page, an independent reviewer (fact diff against the live page;
every claim about a part checked against the part page or article), a fix round, and a final check by the main session.

## What changed

- Each part's entry now says what the part establishes, from its revised part page, with conditions; each article in
  the lists carries a clause saying what it establishes. The lists match the part pages (same slugs, same order).
- The opening gives one concrete case from the parts (training error against cross-validated error on the diabetes
  regression, and a 65-column model's training RMSE of 47.32 against 61.27 on 148 held-out patients, from Evaluating
  Model Performance; the wine clusters before and after standardizing, from Unsupervised Learning).
- The old section on how the articles are written said every number comes from a script; parts 5 and 6 report sources'
  numbers too, so it now says what the articles share without that claim.
- A closing, marked as the site's reading: errors measured on the cases behind a decision flatter it on average, with
  the exceptions the parts report.

## Old claims removed

Not supported by the revised parts: "combining many models often beats the best single one, provided the members are
better than chance and their errors differ" (Introduction to Ensemble Models constructs three 60% voters whose majority
is worse than each); regression as "the oldest supervised method"; trees as "the building block of the strongest
ensemble methods" (on both real datasets a linear model scored best and no ensemble beat it significantly); Random
Forests described as part of Decision Trees (it moved to Ensemble Techniques).

## For the owner

- The Decision Trees heading keeps the link text "Decision Trees" while the part page's title, "Tree Models in
  Practice", is an open question.
- The scope paragraph is 187 words (lint warns above 150): it lists what each part leaves out, which the parts also
  state.

## Records

Ledger: one `guide-rewrite-1` row. Brief, memo and review archived in the owner's private notes.
