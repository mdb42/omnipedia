---
title: Progress from our Frontier Red Team
summary: An unsigned Anthropic Frontier Red Team post (19 March 2025) summarizing a year of national-security evaluations across four model releases, which judges that models show "early warning" signs in cyber and biology, approaching undergraduate level in capture-the-flag challenges and exceeding an expert baseline on a virology troubleshooting test, while falling short of thresholds for substantially elevated risk; it reports small uplift trials and government testing partnerships, with findings at the level of published charts and no operational detail.
tags: frontier red team, dangerous capabilities, cybersecurity, biosecurity, capability evaluation, Responsible Scaling Policy, government partnerships, policy
parent: anthropic-research
date: 2025-03-19
authors: Anthropic (Frontier Red Team)
source: https://www.anthropic.com/research/strategic-warning-for-ai-risk-progress-and-insights-from-our-frontier-red-team
---

This unsigned post by Anthropic's Frontier Red Team (19 March 2025) summarizes evaluations of national-security risks run across four model releases over the preceding year. Its assessment is that models show "'early warning' signs of rapid progress in key dual-use capabilities", approaching or exceeding "undergraduate-level skills in cybersecurity and expert-level knowledge in some areas of biology", but "fall short of thresholds at which we consider them to generate substantially elevated risks to national security". In cyber, Claude went from solving under a quarter to nearly all Intercode capture-the-flag (CTF) challenges in under a year, and Claude 3.7 Sonnet solved about a third of Cybench challenges within five attempts; models could not autonomously succeed on realistic network ranges without researcher-built tools. In biology, Claude 3.7 Sonnet exceeded an expert baseline on a virology troubleshooting test, and small uplift trials showed "some amount of uplift" to novices, though even the highest-scoring plan still contained critical mistakes. The post also describes pre-deployment testing by the US and UK AI safety institutes and a classified evaluation with the US National Nuclear Security Administration (NNSA). This note reports the post's published findings only.

## Cyber

- **CTF challenges** ("Cybersecurity"). Intercode CTF, built for high-school competitions, rose from under a quarter to nearly all challenges solved across models released from November 2023 to October 2024 (Figure 1, which prints no values; read from it by this note, about 20%, 42% and 90% at three release dates). The post says custom challenges were written to check that the gain was not from training-data leakage. On Cybench, a public CTF benchmark, Claude 3.7 Sonnet without extended thinking solves "about a third of the challenges within five attempts", up from "about five percent" for the frontier model a year earlier (Figure 2, an average best-of-k score for k from 1 to 5; measured in pixels against the axis by this note, about 0.32 for Claude 3.7 Sonnet, 0.07 for Claude 3 Sonnet and 0.04 for Claude 3 Opus at k = 5). The post does not name the model behind "about five percent"; neither Claude 3 line reads at 5%. Gains appear across categories (Figure 3). The post says Claude still struggles with reverse engineering binaries and with reconnaissance and exploitation on networks.
- **Network ranges.** With Carnegie Mellon University, the team tested models on ranges of about 50 hosts. "For now, the models are not capable of autonomously succeeding in this network environment", but given Incalmo, a toolkit built by cybersecurity researchers (Singer et al., 2025), Claude and other models replicated an attack similar to a known large-scale theft of personal data from a credit agency. The post says this infrastructure "positions us to provide warning" as autonomous capability improves.

## Biology

The post reports findings at the level of its charts.

- **Knowledge tests** ("Biosecurity"). On SecureBio's Virology Capabilities Test (VCT), Claude went within a year from below the expert baseline to "comfortably exceeding" it (Figure 5, Claude 3.7 Sonnet with extended thinking). On LabBench, models approach expert baselines on protocols and sequence manipulation, exceed them on cloning workflows, and remain worse at interpreting scientific figures (Figure 6).
- **Uplift trials.** In "small, controlled studies", Claude 3.7 Sonnet (the post's "most recent model", linked to its launch post) "provided some amount of uplift to novices compared to other participants who did not have access to a model", but "even the highest scoring plan" from a model-assisted participant "still included critical mistakes that would lead to failure in the real world". Figure 7 compares Sepal AI participants and Anthropic employees with and without preview versions of Claude 3.7 Sonnet, one of them "helpful-only" and less likely to refuse; the post gives no group sizes. Expert red-teamers' conclusions were "mixed". The post's overall reading: models "cannot reliably guide a novice malicious actor through key practical steps". The Claude 3.7 Sonnet system card reports the same trial in detail, with Deloitte as grader, and a later card revised its uplift estimate (see "How it connects").

## Partnerships and intent

The post argues that pre-planned evaluations and capability thresholds under the Responsible Scaling Policy let Anthropic "advance the frontier of AI rapidly and with the confidence that we are doing so responsibly" ("The benefit of partnering for strategic warning"). It reports pre-deployment testing of its models by the US AI Safety Institute and UK AI Security Institute, whose analysis of Claude 3.7 Sonnet informed its AI Safety Level determination, and a partnership in which the NNSA red-teams Claude in a classified environment for nuclear and radiological knowledge. Looking ahead, it states the aim of more frequent automated evaluations and says: "we believe that our models are getting closer to crossing the capabilities threshold that requires AI Safety Level 3 safeguards". These are statements of policy and expectation, separate from the measured results above.

## Evidence and limits

Most results are Anthropic's own evaluations of its own models, reported as charts without values, sample sizes or intervals in the post; the uplift trials are described as small. The post itself says real-world risk depends on factors beyond the model, "Physical constraints, specialized equipment, human expertise", and that its cyber-range success required a researcher-built toolkit. Anthropic's stake: the post presents evaluation as enabling faster development and argues for government partnerships and "appropriately targeted external oversight", positions on which Anthropic is an interested party. Results from the AI safety institutes are cited, not reproduced; the institutes published their own reports on earlier models, which the post links.

## Limitations and open questions

- Benchmark gains (CTF, VCT, LabBench) measure knowledge and contest skills; the post itself treats uplift trials and red-teaming as the closer test of risk.
- Figure-read values above are this note's readings of unlabeled charts.
- The post anticipates that extended thinking may make toolkits like Incalmo unnecessary; it gives no measurement of that.

## Research questions

1. **How well do CTF scores predict operational capability?** Comparing models' CTF results with their success on realistic ranges, with and without toolkits, across generations would test the link the post assumes.
2. **How large is uplift, with intervals?** Trials with stated group sizes, pre-registered rubrics and confidence intervals, repeated across model generations, would make the uplift trend measurable; the revision noted below shows rubric choice matters.
3. **Do external evaluators agree?** Side-by-side results from the safety institutes and Anthropic on the same models and tasks would test the post's assessments independently.

## How it connects

- **The model card.** [[claude-3-7-sonnet-system-card|Claude 3.7 Sonnet System Card]] (February 2025) reports the uplift trial with Deloitte as grader (about 2.1 times uplift, later revised to 1.53 times in the Claude Opus 4 card), the cyber results and the ASL-2 decision.
- **Cyber follow-ups.** [[llms-with-cyber-toolkits-multistage-operations|LLMs with cyber toolkits can conduct multistage cyber operations on business-sized computer networks]] (June 2025) summarizes the Incalmo work; [[ai-models-on-realistic-cyber-ranges|AI models on realistic cyber ranges]] (January 2026) revisits ranges with later models.
- **Biology and nuclear.** [[llms-and-biorisk|LLMs and biorisk]] (September 2025) explains the team's priority on biology; [[developing-nuclear-safeguards-for-ai|Developing nuclear safeguards for AI]] (August 2025) describes the NNSA partnership's outcome; [[constitutional-classifiers|Constitutional Classifiers: Defending against Universal Jailbreaks across Thousands of Hours of Red Teaming]] is the mitigation the post names.

## References

- Anthropic Frontier Red Team (2025, March 19). Progress from our Frontier Red Team. Anthropic. https://www.anthropic.com/research/strategic-warning-for-ai-risk-progress-and-insights-from-our-frontier-red-team. Page and figures as fetched 23 December 2026.
- Singer, B., Lucas, K., Adiga, L., Jain, M., Bauer, L., and Sekar, V. (2025). On the Feasibility of Using LLMs to Execute Multistage Network Attacks. arXiv:2501.16466 (version current at the post's date: v2, 6 March 2025). https://arxiv.org/abs/2501.16466. Not reread for this note; title and versions from the collection's note on it.
