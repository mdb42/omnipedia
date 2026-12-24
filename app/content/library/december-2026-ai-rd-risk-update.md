---
title: AI R&D Risk Update: December 2026
summary: Anthropic's 49-page off-cycle update (10 December 2026) to the automated R&D section of its August 2026 Risk Report, which determines that an internal model, "Model 7", crosses the Responsible Scaling Policy's "Automated R&D in key domains" threshold through a doubling of the rate of progress (AECI slope change 2.17x, 95% CI 1.74x to 2.67x, under a revised method), changes the risk rating from "low" to "uncertain", mainly because of weight security, and lists its responses: a pretraining delay of at least six weeks, a 14-day waiting period, staff moves, internal risk assessments and four of five roadmap goals met.
tags: risk report, Responsible Scaling Policy, ai r&d, recursive self-improvement, AECI, security, pacing, internal models, metr
parent: anthropic-research
date: 2026-12-10
authors: Anthropic
source: https://www.anthropic.com/dec-2026-aird-risk-update
---

Anthropic's *AI R&D Risk Update: December 2026* (10 December 2026; 49 pages) updates the automated R&D section of the [[august-2026-risk-report|August 2026 Risk Report]] for an internal model it calls **Model 7**. It determines that the Responsible Scaling Policy's (RSP) "Automated R&D in key domains" threshold is crossed, not because models can replace research staff but because the rate of progress has roughly doubled and it judges the doubling plausibly due in substantial part to AI. Its main measure, the AECI capability index, gives a slope increase of 2.17x (95% CI 1.74x to 2.67x) after method changes that the report shows move the estimate. The risk rating changes from "low" to "uncertain", "although calling risk 'high' or even 'medium' would be an overstatement" (Section 1, p. 3), with security against the most capable attackers given as "a central reason". The responses include delaying the next pretraining run by at least six weeks and a trial 14-day waiting period before new frontier models are used for capabilities research.

**Version of record.** The PDF the short URL served on 23 December 2026 (2,748,076 bytes; SHA-1, base 32, KE4CA25EX7Y7IJOIJGTBTC4ANJGZMKWV), byte-identical to the Wayback Machine capture of 11 December 2026; no revision was found. Page numbers are the PDF's printed ones. It was published with a companion, [[december-2026-alignment-risk-update|Alignment Risk Update: December 2026]], and an announcement post, "Updating the alignment and AI R&D risk assessments from our August Risk Report" (10 December 2026), which this note reads as part of the same release.

## What the update is and what it changes

The update presents itself as an off-cycle update under Section 3.1 of the RSP (version 3.4), triggered because Anthropic had, "in the past 30 days, internally deployed a model" that it determined could pose automated R&D risks that "significantly exceed those of all models for which we have previously analyzed such risks in public." It is scoped to that one threat model; it is "not a full risk report" and, as an off-cycle update, triggers no external review obligation (Appendix 6.1.2, pp. 34 to 35). A full Risk Report is planned "in the coming months."

Relative to the August report, the update changes four things:

- **The threshold.** In August, neither RSP criterion was judged met. Now criterion (2), "dramatic acceleration," is: the RSP counts it as met when Anthropic observes "or expect[s]" double the historical rate of progress in aggregate capabilities and it is plausible that the doubling is "substantially attributable to the automation of research and/or engineering" (Section 2, p. 5). Anthropic still judges that models cannot "fully substitute" for its research staff (criterion 1). The Responsible Scaling Officer first declared the threshold crossed on expectations, "before Model 7 had finished training"; the update now holds that observations alone suffice, and that Model 7 is the first individual model to cross it, which makes it the first "highly capable" model in the RSP's sense (Section 2, p. 6; Appendix 6.1, p. 33). The report gives no date for the first declaration, and calls the choice of first model "a complex judgment call." The [[claude-fable-5-2-and-mythos-5-2-system-card|Fable 5.2 and Mythos 5.2 card]] (9 November) had found that Mythos 5.2 does not cross the threshold "as an individual model" and promised more on overall trends; neither document says whether the expectation-based determination had been made by then.
- **The rating.** From "low" to "uncertain," defined by what it excludes: "we can no longer confidently say that the risk is low," but "medium" or "high" would overstate it (announcement; Section 3.1, p. 18). The levels are not defined as probabilities.
- **The capability trend.** August found finished models "did not clearly appear to be improving faster than they had historically." The update now fits "a sustained slope increase" with a break around October 2025 (Section 2.1.1, pp. 6 to 8).
- **Attribution.** August attributed the 2025 acceleration to factors other than AI; the update keeps that view for 2025 but judges that continued progress since "most likely is attributable in substantial part to AI" (Section 2.2, pp. 9 to 10).

The report also sets a naming scheme for internal models, numbered by first internal deployment: August's "Model 2" is now "Model 2 early"; the model METR called "Model 3" was released, as a later snapshot, as Claude Mythos 5.2; Models 4 to 7 are unreleased (Section 2.1.1, p. 7). The [[claude-opus-5-6-and-sonnet-5-6-system-card|Claude Opus 5.6 and Sonnet 5.6 system card]] (21 December 2026) adds that an unreleased version of Opus 5.6 is Model 6 (its Section 2.4).

## The evidence for acceleration

### AECI

The Anthropic Epoch Capabilities Index (AECI) fits an item response theory model to benchmark results so that each model gets one score; Anthropic's version adds internal benchmarks to Epoch AI's dataset. The update fits a trend allowing one change in slope, over models (including internal ones) that advanced the internal frontier at their internal release dates. The central estimate is a slope increase of **2.17x (95% CI 1.74x to 2.67x)**, from about 15 to about 33 AECI points a year (Figure 2.1.1.A and Section 2.1.1, p. 8). The interval is over 1,000 bootstrap refits that resample benchmarks.

Appendix 6.2 reports how sensitive this is, in the report's own numbers:

- **Method changes since August.** The fit now uses 500 versions of 206 benchmarks (up from 371 versions of 196 in the Fable 5.2 and Mythos 5.2 card), internal rather than public release dates, early snapshots of Mythos Preview and Model 2, corrected floors and ceilings, separate scoring of Epoch runs with a 128,000-token output cap, and 61 scores from Anthropic's own runs of OpenAI models (pp. 35 to 36). With only released models at public release dates, as in August, today's data give 1.9x; adding back early models' computer-use scores gives about 1.5x to 1.6x (p. 36).
- **A choice made after seeing its effect.** Excluding 15 near-zero computer-use scores from models "not substantially trained for computer use" raises the estimate from 1.78x to 2.17x; the report says "We made this choice after seeing its effect, which is substantial" (Section 6.2.3, p. 40).
- **Link function.** Replacing the logistic link with log-log or complementary log-log gives 4.0x or 1.1x; the logistic "fits our dataset the best." On October data, 252 combinations of modeling choices, each over 100 benchmark subsets, put 95% of results between 1.0x and 3.2x (median 2.1x) (p. 39).
- **Data audit.** Over 1,000 potential issues were logged and more than 600 corrections made; during the audit the central estimate moved from 2.02x to a low of 1.57x before reaching 2.17x. Unresolved issues could move it "by a further ±0.2× or so" (pp. 41 to 42).
- **Saturation.** Only four benchmarks are estimated as harder than Model 7's score, and near Model 7 the benchmarks are "about one-fourth as sensitive" as at their best-resolved level (Section 6.2.4, p. 42).
- **Multi-agent teams.** Teams of 10 copies score about three to seven AECI points above one agent for Opus 4.6 and later; including team scores gives 2.28x, with a 95% CI of about 1.8x to 14x on 5 to 17 benchmarks (Section 6.2.2, pp. 37 to 39).

Earlier documents report lower figures on earlier data and methods: the [[claude-fable-5-2-and-mythos-5-2-system-card|Fable 5.2 and Mythos 5.2 card]] (9 November) gave about 1.88x (95% CI 1.62x to 2.28x), and METR's independent assessment, on October data, 1.9x (95% CI 1.5x to 2.8x). The update says its AECI scores "are not directly comparable" to those in earlier cards or reports (p. 42).

### Other evidence

- **Other internal metrics** (algorithmic efficiency, pretraining and RL strength, utilization) are redacted; the report says they are "broadly consistent" with acceleration and in some cases suggest "significantly more than 2×," with "high uncertainty over questions of interpretation" (Section 2.1.2, p. 9).
- **Self-reports.** Slack polls gave an average self-reported speedup of 12x for Model 4, which the report expects to be "overestimates" and rates "very poor" evidence (Section 2.2.1, p. 11; Table 2.3.B). The August report's figure was a survey geometric mean "on the order of 4×" for Mythos Preview; the two are different instruments.
- **Researcher interviews** on specific advances, rated the more informative source, describe a sequence from little help before mid-2025 to "larger end-to-end speedups" by September 2026, "roughly consistent with typical speedups of around 2× or more." No systematic interviews were run after September, and coverage of research areas was uneven (Section 2.2.1, p. 12; Table 2.3.B).
- **Fully autonomous improvements.** "In recent months, we have begun to see some cases" in which a model generates, implements and validates an improvement good enough for production, though these are "still not a large contributor to overall AI progress" (Section 2.2.2, p. 13). The announcement puts it as models that "develop an improvement on their own from start to finish."

The conclusion is stated in graded terms: acceleration above 2x is "highly plausible," and an AI speedup of 2x or more "very plausible (though with significant uncertainty)" (Section 2.3, p. 15). The report argues, citing Jones and Tonetti (2026), that progress can accelerate while much research is still bottlenecked by human labor. It adds a limit on its own method: under pacing, observed progress no longer tracks the maximum possible rate, and "We do not yet have a good way to assess" how fast Anthropic or a thief of its models could go "without regard for safety" (pp. 15 to 16).

## The risk assessment

The update reads the August threat model as three risks (Section 3.1, pp. 17 to 19):

1. **Shifts in power through rapid progress**, chiefly threat actors using Anthropic's models (through products, compromised access or stolen weights) or stolen compute multipliers to accelerate their own AI. This is rated "uncertain." Evaluations of capabilities in other R&D domains have begun, with no policy yet on how much about them to publish; the report adds that public analysis of how threat actors might use its systems "may serve as an advertisement and guide" for them.
2. **Misaligned AI heavily automating R&D**: "risks from our current models remain low," though "it is now difficult to argue these risks are low with the level of rigor we would prefer," and "we are not confident that we will continue to assess this risk as low" without slower progress.
3. **Extreme acceleration**: Anthropic does "not plan to pursue maximum-speed acceleration," but thinks substantial further acceleration "might become technically feasible in the next 3–12 months."

The report says the threshold was crossed sooner, and with less generally capable models, than Anthropic had expected, so immediate risks are "moderately lower" than it had expected at this point (pp. 17 to 18). Security is the stated reason for not calling the risk low: keeping out the most capable attackers is "unlikely to be feasible for any frontier AI developer as of today" (Section 1, p. 3; Section 3.2.6, p. 22).

## Mitigations listed

Section 3.2 (pp. 20 to 23), with the announcement and the CEO's essay "We Must Pace the Frontier, Part 2", lists:

- **A pretraining delay** of the next frontier base model by "at least six weeks, from November 2026 to January 2027," mainly for weight security and alignment, possibly longer; smaller-scale R&D, sub-frontier runs and post-training continue and are expected to recover some, but "far from all," of the time.
- **Staff moves**: dozens of technical staff moved from RL, pretraining and inference to alignment, security, monitoring and safeguards, with over 100 more moving; most moves are full-time transfers rather than rotations.
- **Internal risk assessments** before Model 7's RL run and internal deployment, approved by the Responsible Scaling Officer; to extend to pretraining and external deployment.
- **External evaluation**: a METR team has employee-like access for alignment and control risks.
- **A 14-day waiting period** before a new frontier model is used for capabilities research, "not in effect for the models in this report" (its first use is described in [[piloting-a-speed-limit-on-ai-self-improvement]]).
- **Security**: highly restricted clusters, now required for all Model 7 internal deployments; over 18,000 internal security issues found and fixed; replacing third-party dependencies.
- **Alignment training and agent control**: more conservative RL environment selection, assessment of each algorithmic advance for effects on alignment and monitorability, and a company-wide effort to sandbox and monitor internal agents, with "important gaps" remaining.

The report calls these not "a final response."

## Roadmap goals and the RSP's other provisions

Section 4 (pp. 24 to 29) reports on the Frontier Safety Roadmap goals tied to this threshold, all reported now because the threshold came early: four of five complete.

- **Moonshot security R&D**: "broadly achieved," with physical security controls deprioritized; the "provable inference" prototype is renamed "inference verification," and output signing is live on first-party production models except a few older ones.
- **"Eyes on everything"**: the security subgoal is met (all 11 observability invariants at least "Mostly in place," eight "Fully or near-fully"); the alignment subgoal is "only partially achieved." For a model with current monitorability and the capabilities of an entry-level Research Engineer, monitoring would surface egregious sabotage "with around medium probability," estimated as "medium or high" for context-dependent and "low or medium" for pervasive misalignment, under assumptions set out in footnote 11.
- **Upholding Claude's Constitution**: achieved and retired (see below).
- **Internal red-teaming**: an automated system matched or beat the best bug-bounty submission on all 24 question-classifier pairs, winning 23, in 24 to 48 hours.
- **Risk Reports with external review**: fulfilled.

On the RSP's industry-wide recommendations (security "roughly in line with RAND SL4," controls on insiders "up to and including the company's CEO"), Anthropic says its mitigations are "broadly not at the level" posited and guesses the same holds for other developers (Section 5, pp. 30 to 32). Of the RSP's two commitments about competitors for highly capable models, it says neither scenario applies: its best guess is that at least one other company "will soon develop models that are comparable to or of greater capability than Model 7 (if they have not already)," a judgment it cannot verify, and it has no strong evidence that any competitor could meet the recommendations (Appendix 6.1.1.2, pp. 33 to 34). Section 5 states the position as: "We do believe misalignment risks are low; we just don't believe we can make a 'strong argument' for this" (p. 32).

## The written principles

- **The constitution goal retired.** The roadmap update says the automated alignment assessment scores alignment with the constitution "as a core metric." An oversight process over a sample of post-training data and rewards "surfaced nothing beyond what our existing review processes were already catching, so we no longer run it routinely"; a re-run "again flagged nothing." The goal is retired "in its current form," with a minimum commitment to update the public constitution within 90 days of deploying a model trained on a new one (pp. 27 to 28). The report gives neither the sample size nor the reviewer for the oversight process. The roadmap's own entry of 19 October says only that the goal is retired; the sentence "we did achieve this goal as stated" appears in the update's version of that entry (p. 28).
- **The "eyes on everything" goal** still includes using AI to find "training processes or data that are out of line with the public Constitution" (p. 24); its alignment subgoal is the one not met.
- **Statements of policy, not measurement**: the 14-day rule is defined by the purpose of research ("aimed at improving the capabilities of future frontier AI models"), with safety work exempt (Section 3.2.5, p. 21).

## Limitations and open questions

- Much of the evidence is redacted, by the report's account to protect research and to avoid helping others accelerate (Section 1, p. 4). METR's October assessment says Anthropic "redacted a majority of the evidence we found most informative," so that the public "has to rely on METR's judgment much more than would be ideal."
- The headline AECI figure depends on choices the report documents: link function (1.1x to 4.0x), dates and models (1.9x by the August conventions), and a post hoc exclusion (1.78x with the computer-use scores). The interval's lower end is below 2x.
- The attribution to AI rests on a counterfactual (progress without AI assistance) that the report says it cannot observe directly and that measuring would mean "essentially creating a separate frontier AI company" (footnote 6, p. 11), and on interviews that stopped in September.
- "Uncertain" and "low" are not given numerical meanings, so a reader cannot check how far apart they are.
- Model 7 is an internal model; the update does not cover models released since August, which their cards assess (the Opus 5.6 card says neither Opus 5.6 nor Sonnet 5.6 meets the threshold individually).
- Anthropic writes as the developer of the models assessed, the employer of the staff interviewed, and the party that chose what to redact. METR's high-access assessment is the outside check; it also reports that Anthropic canceled a planned verification of compute allocation between capabilities and safety midway through the engagement.

### What METR's October assessment adds

METR staff (2.5 full-time equivalents) assessed AI R&D acceleration at Anthropic from 12 August to 29 October 2026 with internal access (Cunningham, Rush, Whitfill and Wijk, 5 November 2026). Most of the team concluded that Anthropic was "likely improving the capabilities of their models on well-specified tasks at around twice the rate" of March 2024 to October 2025, and would "not be surprised if the true acceleration was closer to 1.3x or 3x." It judged a majority of today's acceleration "likely attributable" to AI use, saw no evidence of significant bottlenecks (algorithmic progress, training or experiment compute, data) for the next 12 months while saying its understanding of bottlenecks "changed several times", and reported researchers describing "signs of life" for autonomous contributions, which the December update describes as now realized in some cases. It notes the self-reported Slack-poll figure of 12x in October 2026 and treats it as "only very loose evidence." METR did not apply the RSP's thresholds itself. No METR response to the December update was found on METR's blog as of 23 December 2026.

## Research questions

1. **How robust is the 2.17x estimate to a pre-registered method?** Fixing the link function, model set and exclusions before new models arrive, and reporting the fit as each is added, would separate the trend from the choices.
2. **What do the redacted indicators show, and are they consistent with AECI?** Publishing even ranges for the efficiency and pretraining metrics would let readers test the "more than 2×" remark.
3. **How fast could progress go without pacing?** The report names this second counterfactual and has no method for it; a red-team estimate of maximum achievable acceleration would be one.
4. **Does "uncertain" correspond to a range?** A numerical reading of the levels would make successive reports comparable.
5. **What did the retired constitution oversight process sample, and with what reviewer?** Its null result is reported without size or method.

## How it connects

- **What it revises.** [[august-2026-risk-report]] is the report updated; its automated R&D section rated the risk low and found neither criterion met, and METR's review of that section judged it "plausible" that the early-warning threshold had already been crossed by 15 July.
- **Same release.** [[december-2026-alignment-risk-update]] covers misalignment from Model 7 and is the source of the "important gaps" in monitoring noted here.
- **What followed.** [[expanding-safeguards-on-ai-research]] (18 December) describes limits on released models' AI research capabilities motivated by the same threat model; [[piloting-a-speed-limit-on-ai-self-improvement]] (21 December) reports the first waiting period, for Model 8; [[claude-opus-5-6-and-sonnet-5-6-system-card]] (21 December) refers its AI R&D assessment back to this update.
- **Earlier measures of the same question.** [[when-ai-builds-itself]] (June 2026) laid out futures up to full recursive self-improvement; [[measurements-for-the-pace-of-ai-development]] (September 2026) proposed internal measures such as an R&D Automation Index; the AECI estimates in [[claude-opus-5-5-system-card]] and [[claude-fable-5-2-and-mythos-5-2-system-card]] are the earlier points on the trend (these links are the note's).
- **Companion documents.** [[understanding-the-acceleration-in-ai-capabilities]] (10 December), cited in the update's footnote 14, fits an economic growth model to the same AECI slope change; [[how-ai-is-changing-ai-research]] (21 December) updates Anthropic's internal measures of AI-assisted AI research; [[anthropics-alignment-training-interventions]] (21 December) links this update for the internal model names it uses.

## References

- Anthropic. (2026, December 10). *AI R&D Risk Update: December 2026* (49 pp.). https://www.anthropic.com/dec-2026-aird-risk-update (served from https://assets.claude.com/5138206ba4bff1f425c849a6198b806a4d962ad5.pdf)
- Anthropic. (2026, December 10). Updating the alignment and AI R&D risk assessments from our August Risk Report. https://www.anthropic.com/news/risk-report-updates
- Anthropic. (2026, December 10). *Alignment Risk Update: December 2026*. https://www.anthropic.com/dec-2026-alignment-risk-update
- Anthropic. (2026, August 14). *Risk Report: August 2026*. https://anthropic.com/aug-2026-risk-report
- Amodei, D. (2026, November). We must pace the frontier, part 2 (personal essay). https://darioamodei.com/post/we-must-pace-the-frontier-part-2
- Cunningham, T., Rush, N., Whitfill, P., and Wijk, H. (2026, November 5). *Independent assessment of AI R&D acceleration at Anthropic in October 2026*. METR. https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/
- METR. (2026, November 5). *Review of the "Risks from automated R&D" section in Anthropic's Risk Report (August 2026)*. https://metr.org/blog/2026-11-05-rd-section-anthropic-risk-report-august-2026-review/
- Anthropic. Frontier Safety Roadmap and its archive of previous goals (updates of 19 October and 15 December 2026). https://www.anthropic.com/responsible-scaling-policy/roadmap
