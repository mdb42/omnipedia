# Online evaluation experiments

The worked examples of the wiki article *Online Evaluation* (`/wiki/online-evaluation`). Local only;
`tools/` is not deployed. Needs numpy and scipy (`requirements-dev.txt`).

    python online_examples.py   # run from this directory

1. A/B sample sizes for a difference in click rate: the normal-approximation formula, Kohavi et al.'s rule
   of thumb, and a seeded simulation of the power achieved (30 runs).
2. Team-draft interleaving of two short rankings: every coin-flip sequence, the teams and the credit for
   several click patterns.
3. Chapelle et al.'s (2012) ambiguous-query example, in which team-draft interleaving prefers the worse ranking.

It writes `online.json` next to itself, which `tools/figures/online-evaluation.py` reads.
