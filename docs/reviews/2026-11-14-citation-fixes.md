# Citation fixes from the bibliography lookup (14 November 2026)

Pass `bib-1` (recorded in `docs/review-ledger.tsv`). Source: the lookup report of 14 November 2026
(`tools/bibliography/out/lookup-report.md`). Every change was checked against the original source; the
sources are in `app/content/bibliography/overrides.json`.

## Library pages changed (the alignment list)

Only References entries changed. No prose, number or quote was touched.

- `how-australia-uses-claude`: the McCrory (2026) entry no longer gives the citation block's URL
  (`/research/australia-brief-economic-index-march-2026`, HTTP 404, never archived) as a link; it now
  names that address as dead and keeps the working one (`/research/how-australia-uses-claude`).
- `claude-shaped-science`: the forest-model preprint's entry now lists the authors in bioRxiv's order,
  Schwartz, M. D., & O'Dwyer, J. P. (2026). The Ecology bullet in the body now says "a bioRxiv preprint by
  Schwartz and O'Dwyer" to match (changed after the freeze was lifted, 2026-11-14; nothing else in the
  prose changed).

`written-principles-and-model-behavior` and `claudes-constitution` were not edited, and none of the works
they cite had a lookup problem.

## Library pages whose work records changed, with no change to the page

The page text is the same; only the bibliography's record of a cited work changed (it now shows as
verified, with the source named).

- `relational-databases`: Chamberlin and Boyce (1974), SEQUEL. The page's 1974 is right (IBM Research
  dates the paper 1 May 1974, SIGFIDET 1974); the DOI's registered metadata gives 1976 in error.
- `privileged-bases-in-the-transformer-residual-stream`: He et al. (2024). The title as cited is the
  NeurIPS 2024 version of record ("...in Transformer Training"); both arXiv versions are titled
  "...in Neural Network Training". The record now says it is a NeurIPS paper, not a preprint.
- `matplotlib`: Hunter and Droettboom (2012) is chapter 11 of *The Architecture of Open Source
  Applications, Volume II*, as cited; the index had matched an unrelated 2025 book chapter.
- `how-ai-is-transforming-work-at-anthropic`: the sentence on the METR study is now read as a note,
  not a work (a parser rule); its old work id redirects to Becker et al. (2025), the METR study.
- Also marked verified, with nothing wrong on the page: `data-engineering` (Armbrust et al. 2021;
  Dean and Ghemawat 2004), `classification-trees`, `introduction-to-decision-trees`, `regression-trees`
  (Breiman et al. 1984), `how-the-content-analysis-tools-work` (Broder 1997),
  `visualizing-multiple-features` (Chambers et al. 1983; Tufte 1983), `dbscan-outlier-detection`
  (Härdle 1991), the 23 pages citing Hastie et al. (2009), `detecting-outliers` (Iglewicz and Hoaglin
  1993), `machine-learning-overview` (Mitchell 1997; Sutton and Barto 2018),
  `introduction-to-artificial-intelligence` (Russell and Norvig 2020),
  `economic-index-geographic-and-enterprise-adoption` (Strauss 2026), `data-visualization-best-practices`
  (Tufte 1983), `exploratory-data-analysis` and `history-of-data-science` (Tukey 1977), `cleaning-data`
  (van Buuren 2018).
