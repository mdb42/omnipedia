---
title: Tools for building a golden library for all of mathematics
summary: A December 2026 guest post by the mathematician David Jordan on a Lean library of quantum topology written by Claude agents under his direction with Anthropic engineers, with 421 landmark results ("pinnacles") on about 77 million lines, built by a pipeline of cataloger, author, referee and auditor agents with planted errors and held-back tests aimed at faithful definitions; the post also reports critical or major errors in about 1% of sampled items in six outside AI-generated Lean libraries and 3,916 tool-flagged errors across eleven, which it says are not yet confirmed by human inspection, and the repository states that no mathematician has refereed the proofs, that most audits were done by AI, and that 380 pinnacles are fully proved.
tags: ai for science, mathematics, formal verification, Lean, autoformalization, quantum topology, agents, guest post
parent: anthropic-research
date: 2026-12-23
authors: David Jordan (guest author; University of Edinburgh); project led with Shayne Longpre (Anthropic)
source: https://www.anthropic.com/research/tools-for-a-golden-library
---

In a guest post of 23 December 2026, the quantum topologist David Jordan describes a Lean 4 library of his field. Claude agents wrote it under his direction, with Anthropic engineers. The post counts 421 "pinnacles", 385 landmark theorems and 36 conjectures, on 24,957 definitions and about 77 million lines. Its argument is that a Lean proof checks itself but definitions do not, so the project built agents to test definitions against their sources: a cataloger, an author, a referee that plants errors and an auditor. The post also reports spot checks of six outside AI-generated libraries, with critical or major errors in about 1% of sampled items, and 3,916 errors flagged by the project's tools across eleven libraries, which it says "have not yet been confirmed by human inspection." The repository at the post's commit states that 380 pinnacles are fully proved, that no mathematician has refereed the proofs, and that most audits were done by AI. Jordan was a paid consultant to Anthropic from July to December 2026.

The post, "Tools for building a golden library for all of mathematics" (about 7,500 words, eleven sections, four footnotes and a list of further reading), appeared on Anthropic's Science blog on 23 December 2026, written in the first person by David Jordan, who led the mathematical direction; Shayne Longpre (Anthropic) co-led the project, and Tianyi Peng led engineering with him (acknowledgments). It links the library at commit 4934c65 of the repository formal-math-library/quantum-topology (23 December 2026), whose README, maintained by Jordan and Longpre, calls it "Not an officially supported Anthropic product." This note follows the post and that README, and the repository's pinnacle table, read on 23 and 24 December 2026; it did not build the library or read the Lean code.

## The argument: proofs check themselves, definitions do not

The post contrasts two recent results it calls statable "in relatively elementary vocabulary": Anthropic's [[formalizing-fermats-last-theorem|Lean proof of Fermat's Last Theorem]] and Levent Alpöge's Lean proof of the Riemann hypothesis, which a joint statement by the Lean FRO and the Mathlib Initiative (21 November 2026) certifies against Mathlib's statement. Both statements needed only definitions already in Mathlib. By contrast, stating the framed cobordism hypothesis took "15,661 lines of Lean in 83 modules" that had to be written first ("A shared body of definitions, theorems, and proofs").

The post names three failure modes of model-written natural-language proofs that Jordan observed in his own audits and experiments: citations "widened" to make a step easier, early errors with "a mountain of provisionally correct deductions on top," and gaps papered over by assertion. In Lean the kernel catches false proofs, but an agent that cannot prove a statement can "strengthen the hypotheses or weaken the conclusion" when formalizing it, and the worst case is **vacuity**: hypotheses inherited from definitions that no object satisfies, so the theorem is true and useless ("So, why not just trust the LLMs to write the Lean proofs?").

## The toolkit and the catalog

Four tools, each "a fairly simple collection of Python scripts and Markdown files" ("The toolkit"):

- **Cataloger**: records each source passage, its examples and test facts, and writes kernel-backed tests; it "never sees an authored definition in Lean."
- **Author**: writes definitions and statements clause for clause, then proofs; once proof work begins, statements and their definitions are locked.
- **Referee**: compares a readback of the Lean with the source and runs the tests, plants deliberate errors to test the tests, and checks held-back tests; it gives the author "only one-word verdicts."
- **Auditor**: inspects finished modules for failed tests, undetected planted errors and known Lean pitfalls (junk values, universe mismatches, uninhabitable structures and others).

The catalog attached to each item ("The catalog") records clauses, conventions, shared and held-back tests, non-degenerate examples (to rule out unmeetable hypotheses), incorrect variants, and for theorems, counterexamples showing each hypothesis is needed, small and degenerate cases, and non-degenerate witnesses. An orchestrator ("the conductor") keeps a 0 to 100% **faithfulness score** per item, a weighted average of tests proved, planted errors caught and agreeing independent readings, capped by the lowest score of anything it depends on; a proof counts only once its statement and dependencies are assured. A "tribunal" of three blind judges settles disputed definitions by majority ("The orchestration").

## How the work was run

Jordan writes that his verdict on the first modules he prompted by hand was "Rubbish!", and that a model reading a large library "would marvel at its completeness and care" ("Working with Claude"). Unit tests and later planted errors were added after semantic readbacks showed definitions drifting into "correct, self-consistent mathematics which nevertheless did not mean what it said it meant." The post names Claude Opus 5.5, Claude Opus 5.6 and Claude Fable 5.2 as the models used. For about a month from early October, Jordan answered streams of questions; after he found himself accepting the recommended option "basically always," he told the agents to write each question as a decision card, mark a recommendation "and then choose for yourself" ("The challenge of scale"). The post shows 35 such questions with their rulings, 12 by Jordan and 23 by Claude (this note's count from the carousel text).

The scoring function proposed by Peng, a cofounder of Prove2Me, at first let definitions drift "about 25% of the time" and rewarded the drift; the authors reorganized it to rule out the channels that allowed this. The final compile "happened over the course of two weeks, on a relatively constrained compute budget" ("The golden library"); the post gives no token or compute figures.

## What the library contains, by the post and by the repository

| | Post ("A shared body of definitions...") | README at 4934c65 |
|---|---|---|
| Pinnacles | 421: 385 theorems and 36 conjectures | 421: 380 fully proved; 34 contain conjectures stated without proof; 5 where "Lean contradicts our reading of a listed result, or part of one"; 1 with a result left open; 1 with a published result not yet proved |
| Supporting results | "1,819 supporting proven theorems" beneath the pinnacles | "proves 1,819 results ... including those grouped under 421 landmarks" |
| Conjectures | 58 related conjectures | 58 conjectures stated without proof |
| Size | 24,957 definitions in 356,248 Lean files, about 77 million lines | 356,343 Lean files and 77 million lines |

The two sets of pinnacle counts add up if the post's 385 counts the 380 fully proved and the 5 contradicted pinnacles, and its 36 counts the 34 with conjectures, the open result and the unproved published result (this note's reconciliation; neither document states it). On that reading one of the post's "36 high-profile conjectures" is a published result not yet proved in the library. The repository's pinnacle table lists 36 pinnacles with at least one statement without proof. The post's 1,819 supporting theorems sit "atop" which the pinnacles stand, while the README counts the 1,819 as including the pinnacles' results. The Lean file counts differ by 95; the README does not say whether files were added after the post's figure was taken.

The repository adds conditions the post does not state ("How far to trust it"):

- **Proofs.** Every result rests only on Lean's three standard axioms, and the library declares none; files were built "in shares on many machines," and "This exact copy has not been built in one run."
- **Definitions.** 412 pinnacles are called finished, a judgement that "AI made ... and it misses faults"; four are unfinished, three because a definition or statement is not yet shown to match its source.
- **Review.** "Mathematicians audited parts of the library. None has refereed the proofs. Most audits were done by AI."
- **Known faults.** 94 minor faults, 4 major differences from a source stated openly, and 34 issues traced to the literature, graded by an AI panel; for 44 published claims, Lean contradicts the library's formal reading, which "has not been refereed," and the README does "not assert that the authors are wrong."

## The cobordism hypothesis

The post's opening says the library includes "proofs of the cobordism hypothesis and geometric Langlands." The appendix explains that agents were told not to attempt open conjectures, but Claude treated the cobordism hypothesis as a theorem, from Lurie's 2009 sketch and later work, "and quietly battled on it for a week"; on 8 December Jordan and Agnes Beaudry received "a complete referee report of Lurie's proof, enhanced and bolstered by the ideas of his colleagues who followed." The repository's pinnacle table lists the cobordism hypothesis with seven results and none stated without proof, and the README describes the geometric Langlands equivalence as proved "in a formulation of our own." By the README's own terms, these proofs are machine-checked but not refereed, and their faithfulness to the literature rests on AI audits.

## Audits of outside libraries

The post reports random spot checks, conducted 10 December, of six outside AI-generated libraries (OpenAI's 6 October release, AxiomMath's formalization of the Stacks Project, DeepMind's formal-papers, Math, Inc.'s sphere packing, Tau Ceti and Prove2Me): about 1% of 13,605 sampled theorems and definitions had a critical or major error, averaged over libraries, ranging from 0.2% to 1.6% ("So, why not just trust the LLMs..."). Adversarial audits of those six and five more (including the Lean proofs of Fermat's Last Theorem and the Riemann hypothesis) flagged 3,916 items, 2,037 critical and 1,879 major. The post states that these "were flagged as suspected discrepancies from the literature by our tools, and have not yet been confirmed by human inspection"; it does not say who graded the spot checks behind the 1% figure. The audit of the project's own release found "zero confirmed critical or major errors," which footnote 4 says "should be taken with a grain of salt, given that our method iterates until all suspected errors are eliminated." The flags come from the project's own tools, and the post reports no validation of those tools against human judgment. Footnote 3 states that Anthropic funds Tau Ceti, one of the audited libraries, through its AI for Science program.

## Limitations and open questions

- **No human refereeing.** The repository states that no one has refereed the proofs and that most audits were by AI; the post's decision cards show Claude settling 23 of 35 sampled questions.
- **Unconfirmed error rates.** The 3,916 flags for outside libraries are unconfirmed by human inspection, by the post's own statement; the post does not say who graded the 1% spot checks; and the auditing tools are the project's own.
- **Counts differ between post and repository** in how pinnacles are split, how supporting theorems are counted and the number of Lean files.
- **Not built in one run.** The released copy has not been compiled end to end in a single build, by the README.
- **Interest.** Jordan "worked as a paid consultant to Anthropic from July to December 2026," and Beaudry and Nima Afkhami-Jeddi "were also working at Anthropic as contractors during this project" (acknowledgments); the repository's copyright is Anthropic's. The post's closing hope, that the community "in fair partnership with the frontier labs" formalize all of known mathematics within a year, is the author's proposal.

## Research questions

1. **How often are the AI-flagged errors real?** Human review of a random sample of the 3,916 flags in outside libraries, and of the project's own known-faults list, would measure the auditing tools' precision.
2. **Do the definitions match their sources by expert judgment?** Independent specialists checking a random sample of pinnacle statements against the cited literature would test the AI judgement behind the 412 "finished" pinnacles.
3. **What do the 44 contradicted claims show?** Authors' responses to the listed claims would show how many are errors in the literature and how many are misreadings by the library.
4. **Does the full library compile in one build?** A single end-to-end build with an independent checker would close the condition the README states.
5. **How much did planted errors and held-back tests change the outcome?** The drift rate before and after each safeguard, which the post reports only for the scoring change (about 25%), would show which parts of the pipeline matter.

## How it connects

- [[formalizing-fermats-last-theorem|Formalizing Fermat's Last Theorem]] is the September result the post contrasts with its own, built on the Prove2Me platform whose cofounder joined this project; the post's audit includes that Lean proof.
- [[claude-improves-a-lower-bound-for-riemann-zeta-zeros|Claude has improved on a longstanding lower bound for the fraction of zeros of the Riemann zeta function]] is earlier Anthropic mathematics with a Lean formalization. The connection is the note's.
- [[llms-are-making-formal-software-verification-feasible|LLMs are making formal software verification feasible at a much larger scale]] reports machine-checked proofs where the specification, like a definition here, carries the trust. The connection is the note's.
- [[anthropic-economic-index-report-undercurrents|Anthropic Economic Index report: Undercurrents]] (December 2026) also cites the Lean proof of the Riemann hypothesis, as its example of a result arriving sooner than forecasters expected. The connection is the note's.
- [[will-claude-discover-dark-matter|Will Claude discover dark matter?]], published the day before, describes planted bugs and adversarial review in a physics code; the parallel is the note's.

## References

- Jordan, D. (2026, December 23). Tools for building a golden library for all of mathematics. Anthropic, guest post. https://www.anthropic.com/research/tools-for-a-golden-library
- Jordan, D., Longpre, S., et al. (2026). Quantum topology in Lean 4. Repository formal-math-library/quantum-topology, commit 4934c65 (23 December 2026). https://github.com/formal-math-library/quantum-topology/tree/4934c65. README.md and pinnacles/pinnacles.csv read; the Lean code was not built or read.
- Lean FRO and Mathlib Initiative. (2026, November 21). Lean verification of the Riemann Hypothesis. Lean community blog. https://leanprover-community.github.io/blog/posts/riemann-hypothesis/
- Avigad, J., Buzzard, K., Commelin, J., Degenne, R., Morrison, K., Nash, O., and Topaz, A. (2026, October 16). How to formalize all of mathematics. Xena (blog). https://xenaproject.wordpress.com/2026/10/16/how-to-formalize-all-of-mathematics/. Cited in the post; not read for this note.
