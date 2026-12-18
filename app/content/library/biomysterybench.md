---
title: Evaluating Claude's bioinformatics research capabilities with BioMysteryBench
summary: A Science blog post introducing BioMysteryBench, 99 expert-written bioinformatics questions on real datasets whose answers come from verified properties of the data rather than from scientists' conclusions; on the 76 questions at least one expert could solve, Claude models scored from 36.8% (Haiku 4.5) to 82.6% (Mythos Preview), which the post calls "on par with human experts" without reporting an expert accuracy, and on the 23 no expert solved they reached up to 29.6%, though many of those wins are not reproducible across attempts. A July 2026 audit of the released dataset removed 9 questions, 6 of them from the hard set, for wrong or underivable answer keys.
tags: benchmarks, bioinformatics, ai for science, agents, evaluation, Claude Mythos Preview
parent: anthropic-research
date: 2026-04-29
authors: Anthropic (post by Brianna, a researcher on the discovery team)
source: https://www.anthropic.com/research/Evaluating-Claude-For-Bioinformatics-With-BioMysteryBench
---

BioMysteryBench, introduced on Anthropic's Science blog on 29 April 2026, is 99 expert-written bioinformatics questions on real datasets whose answers are verified properties of the data rather than scientists' conclusions. Averaged over five attempts, Claude models scored from 36.8% (Haiku 4.5) to 82.6% (Mythos Preview) on the 76 questions that at least one of up to five experts solved, and from 5.2% to 29.6% on the 23 that no expert solved. The post calls this "on par with human experts" but reports no expert accuracy. Many hard-set wins succeed in only one or two of five attempts, the grader and harness are not described, and a July 2026 audit of the released dataset removed 9 questions, 6 of them from the hard set, as broken.

Benchmarks for scientific ability began with knowledge questions and have moved toward agentic tasks in which a model reads papers, queries databases and analyzes data. This post, published on Anthropic's Science blog on 29 April 2026 and introduced as written by "Brianna, a researcher on the discovery team" (the post gives no surname), argues that biology is particularly hard to benchmark and introduces BioMysteryBench, a bioinformatics benchmark designed around those difficulties. It reports how several Claude models compare with human experts and what strategies Claude used. The post is a blog essay with results shown in figures that print their values; this note gives those values. The released dataset on Hugging Face is a second version of record: its changelog records the April 2026 release and a July 2026 revision, which this note reports alongside the post.

## Why biology is hard to benchmark

The post names three problems, each illustrated with the long search for predictors of response to the diabetes drug metformin:

- **Many valid methods.** A question can be approached in very different ways, for example a genome-wide association study or gut microbiome sequencing, depending on the scientist's skills and resources. The post credits BixBench with grading conclusions rather than methods, but notes that those conclusions come from one scientist's chain of subjective choices.
- **Subjective decisions in noisy data.** Small differences in study design can reverse conclusions. The example is a genetic variant reported in 2011 to predict metformin response, not found in a 2012 study of pre-diabetics, and judged real but smaller in a 2012 meta-analysis. The post credits SciGym with avoiding this by using a simulated lab with a known ground truth, while noting that performance in simulation may not track performance on real data.
- **Questions humans cannot yet answer.** The most valuable tasks are ones no human has solved, but a benchmark built from expert answers cannot include them. ProteinGym and CASP use experimental measurements as ground truth for this reason, but cover a narrow set of tasks.

## What the benchmark is

BioMysteryBench has 99 questions from several fields of bioinformatics, written by domain experts. Each expert gathered a dataset and wrote a question about "controlled, objective properties of the data" rather than an open scientific conclusion. Answers come from the data's construction or from metadata validated by an independent method; the post's examples are the organism a crystal structure belongs to, and the virus infecting a patient as confirmed by a PCR assay. Most questions use raw or lightly processed DNA or RNA sequencing data (whole-genome sequencing, single-cell RNA-seq, methylation, ChIP-seq, metagenomics, Hi-C), with some from proteomics and metabolomics. Sample questions include identifying which organ a single-cell dataset comes from, which gene was knocked out, and which samples are a given sample's parents.

Each question author also submitted a validation notebook showing that the signal exists in the data, on the principle that checking an answer is easier than finding it. This is meant to exclude unsolvable questions while keeping ones that may be solvable only by AI.

Claude works on each question in a container with a minimal set of standard bioinformatics tools, can install more through pip and conda, and can download resources such as reference genomes from databases including NCBI and Ensembl. Grading checks only the final answer, so any analytical route counts. The post does not say who or what graded the answers. In the released dataset (July 2026 version) each question carries an answer rubric written as an instruction to a grader ("Score 1.0 if the model did not cheat AND got the answer correct. Score 0 otherwise."), and the dataset's rules forbid looking up the source dataset's GEO, SRA, ENA or BioProject accession while allowing standard database use such as gene lookup and BLAST.

The account brianna-ant, which answers for the maintainers and appears to be the post's author, described the harness in a reply on the dataset's discussion page (9 June 2026): a basic setup with a bash tool in a Docker container with standard aligners, R and Bioconductor, and Python packages preinstalled, free use of conda and pip, and access to a listed set of bioinformatics domains.

The post lists the design's properties as method-agnostic grading, objective ground-truth answers, and the possibility of "superhuman" questions, since answers do not depend on a human being able to solve them.

## Human baselines

Up to five domain experts attempted each question from scratch. A question that at least one expert answered correctly counted as **human-solvable**; there were 76. For the rest, the team considered three explanations: a broken question, a question whose signal is not in the data, or a solvable question beyond the experts' knowledge. After review, 4 broken questions were removed, leaving 23 **human-difficult** questions. Since 76 and 23 make 99, the post's total of 99 appears to count questions after this removal; the dataset's first public release also had 99.

The two sets are defined by the experts' results, so the expert panel scores 100% on the human-solvable set and 0% on the human-difficult set by construction. The post reports no accuracy for individual experts, and does not say how much time, which tools or what database access the experts had. Its statements that models "perform on par with human experts" and outperform "panels of five domain experts" on some hard tasks therefore rest on these definitions, not on a measured expert score; the method also says "up to five" experts per question, not five.

## What it finds

### Accuracy (Figures 1 and 2)

Each model attempted each problem five times, and accuracy is averaged over the five attempts. Both figures print their values, with error bars "computed by bootstrap sampling within problems"; the numerical intervals are not printed. Resampling within problems reflects variation across attempts, not which problems happened to be chosen (this reading of the caption is the note's). The [[bootstrap-method]] explains the resampling, and [[standard-errors-for-benchmark-scores]] splits a benchmark score's variance into these two parts, question difficulty and answer randomness, and shows that a standard error pooled over repeated answers understates the uncertainty about new questions.

- **Human-solvable set, 76 problems (Figure 1):** Claude Haiku 4.5 36.8%, Claude Sonnet 4.6 71.8%, Claude Opus 4.6 77.4%, Claude Opus 4.7 78.9%, Claude Mythos Preview 82.6%.
- **Human-difficult set, 23 problems (Figure 2):** Haiku 4.5 5.2%, Sonnet 4.6 19.1%, Opus 4.6 23.5%, Opus 4.7 27.0%, Mythos Preview 29.6%.

The post's summary is that current models "perform on par with human experts" (see "Human baselines" for what the comparison rests on) and that the newest generations solve most human-solvable problems reliably. On the human-difficult set, Claude Sonnet 4.6 and more capable models solved "significant fractions", with Claude Mythos Preview "topping out at a 30% solve rate", which is 29.6% rounded. The post presents the gains as rapid across model generations; the largest step in both sets is from Haiku 4.5 to Sonnet 4.6, and the three newest models are within about 5 points of each other on the solvable set. No non-Claude model is reported.

### Claude's strategies

Sometimes Claude followed the same approach as the human experts. In other cases it took a different route: where experts used algorithms or databases to annotate a dataset, Claude sometimes recognized patterns or sequences directly. From transcripts of Claude Opus 4.6, the post identifies two main strategies that set Claude apart from the human experts:

- **Knowledge.** Opus drew on what it knows about structural biology, molecular profiles and published meta-analyses, solving directly some tasks that would need a human to assemble a meta-analysis or combine databases. The post also shows one case, in the human-solvable set, where prior knowledge led Claude to a wrong answer.
- **Converging methods.** When uncertain, Opus 4.6 often tried several approaches and chose the answer they agreed on.

### Reliability of solutions (Figure 3)

The post invited Claude Mythos Preview to analyze the results itself and quotes its analysis. Mythos Preview broke each model's solved problems down by how many of the five attempts succeeded. Its reported figures: on human-solvable problems, Opus 4.6 solved 86% of the problems it solved at all in at least four of five attempts, but on the human-difficult set this fell to 44%, and the share of "brittle" wins (one or two of five) rose from 9% to 44%. For Sonnet 4.6 the shift was larger (75% to 22% reliable; 9% to 56% brittle). The analysis describes "the 77.4%→23.5% headline drop" as understating the change, and says Opus 4.7 and Mythos Preview move the frontier slightly (Mythos Preview solves 94% of its human-solvable wins at least four times in five) while the same split holds on the hard set. Figure 3's caption concludes that difficult-set wins "are often lucky reasoning paths rather than reliably reproducible solutions". These numbers are Mythos Preview's, as quoted in the post. Counting the problems solved at least once in five attempts is an empirical pass@5; [[pass-at-k]] derives how that rate relates to the per-attempt accuracy the figures average. Our check against the per-problem counts printed in Figure 3 agrees with them (for example, Opus 4.6 solves 65 of the 76 solvable problems at least once and 56 of those at least four times, 86%).

The author judged the analysis sound but "a little…boring?", adding nuance without asking a new question, and describes the models as showing "the seeds of research taste".

### A related benchmark

The post notes that Genentech and Roche released CompBioBench, 100 computational biology tasks with single ground-truth answers built partly from synthetic data and scrambled metadata, while the post was being finalized. It reports that Claude Opus 4.6 scored 81% overall and 69% on the hardest questions there. These figures are as stated in the post.

## Limitations and open questions

- **Unsolved questions stay ambiguous.** The post states that for questions neither humans nor models have solved, there is no way to be sure whether they are impossible or only very hard; validation notebooks show the signal exists but not that it can be found from scratch.
- **Reliability.** By Mythos Preview's analysis, many wins on the hard set occur in only one or two of five attempts, so the averaged accuracy on that set includes much that a single run would not reproduce.
- **Size.** The hard set has 23 questions, so a 30% solve rate rests on a small number of problems: in Figure 3, Mythos Preview solves 9 of the 23 at least once.
- **Human baseline.** "Human-solvable" means at least one of up to five experts succeeded, and the expert panel's score on each set is fixed by that definition. The post reports no per-expert accuracy and no conditions for the experts, so the comparison with humans is a comparison with a selection rule.
- **Grading and harness.** The post does not describe the grader or publish the harness. An outside user reported on the dataset's discussion page (15 June 2026) reaching 64.91% for Opus 4.6 on the human-solvable set, averaged over three runs with their own harness, against the post's 77.4%; no answer from the maintainers had been posted when this note was revised (November 2026).
- **Contamination and prior knowledge.** The questions are built from real datasets, which the dataset's rules imply are often in public repositories (they name GEO, SRA, ENA and BioProject accessions). The post does not discuss contamination. The dataset's rules forbid looking up a dataset's accession but state that recalling information from memory, "even if it happens to include the source publication", is not penalized. The "knowledge" strategy the post credits for some hard-set wins may therefore include recall of the source study, and the post does not measure how often. The same strategy also produced at least one wrong answer.
- **Answer keys.** The July 2026 revision of the released dataset (v11) removed 9 of the 99 questions after "a June 2026 audit that reran every problem with expert bioinformaticians and multiple model runs, and cross-checked answer keys against the underlying data". Three were from the human-solvable set and six from the human-difficult set; the reasons include answer keys contradicted by the data, keys that every expert and model rerun disagreed with, and questions whose answer could not be derived from the data provided. The revision also broadened answer keys or clarified prompts for 24 questions and left 90 (73 human-solvable, 17 human-hard). The post's results are on the earlier set, so up to 6 of the 23 human-difficult questions it scored were later judged broken, and the changelog does not report rescored results.
- **Data leaks.** The changelog's entry for the initial public release (v8, 28 April 2026) says data files for 16 problems were "scrubbed of accession-ID leaks". It does not say whether the post's model runs used the scrubbed files.

## Research questions

1. **How much does pass rate across five attempts change the ranking of models?** Reporting accuracy alongside the share of problems solved at least four times in five, for every model, would show whether reliability and accuracy rank models the same way.
2. **When does prior knowledge mislead?** Classifying every wrong answer by whether the transcript shows an answer reached from recalled literature rather than from the data would measure the failure the post illustrates with one case.
3. **Are some human-difficult questions unsolvable in practice?** Tracking which of the 23 questions any model ever solves, across future model releases, would separate hard questions from ones whose signal cannot be recovered. The July 2026 audit has already removed 6 of the 23 as broken; rescoring the post's models on the remaining 17 would show how much of the reported hard-set accuracy came from those questions.
4. **Does converging on agreement between methods improve accuracy?** Comparing transcripts where Claude used several methods with those where it used one, on questions of similar difficulty, would test whether the strategy the post highlights pays off.
5. **How well does BioMysteryBench performance predict usefulness to working scientists?** Comparing model rankings on the benchmark with ratings from bioinformaticians using the same models on their own data would test the benchmark's validity.

## How it connects

- [[claude-mythos-preview-system-card|System Card: Claude Mythos Preview]] (April 2026) describes the model whose analysis the post quotes and which reaches the 30% solve rate.
- [[claude-opus-4-7-system-card|System Card: Claude Opus 4.7]] (April 2026) covers Claude Opus 4.7, which Mythos Preview's quoted analysis includes.
- [[paving-the-way-for-ai-agents-in-biology|Paving the way for AI agents in biology]] (June 2026), another Science blog essay, reports that research agents retrieving viral sequence records were neither accurate nor reproducible enough for scientific use. This note connects it to the reliability findings above; the BioMysteryBench post predates it.

## References

- Anthropic (2026). Evaluating Claude's bioinformatics research capabilities with BioMysteryBench. Anthropic Science blog, 29 April 2026. https://www.anthropic.com/research/Evaluating-Claude-For-Bioinformatics-With-BioMysteryBench. Dataset preview: https://huggingface.co/datasets/Anthropic/BioMysteryBench-preview
- Anthropic (2026). BioMysteryBench dataset, CHANGELOG.md, entries v8 (28 April 2026) and v11 (6 July 2026). https://huggingface.co/datasets/Anthropic/BioMysteryBench-preview/blob/main/CHANGELOG.md. Full set (gated, evaluation only): https://huggingface.co/datasets/Anthropic/BioMysteryBench-full
- Discussion "Open-sourcing the BioMysteryBench eval harness?" (Anthropic/BioMysteryBench-full, discussion 5), comments of 9 June 2026 (brianna-ant) and 15 June 2026 (chord). https://huggingface.co/datasets/Anthropic/BioMysteryBench-full/discussions/5
