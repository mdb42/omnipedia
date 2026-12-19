---
title: Developing a computer use model
summary: Anthropic's announcement post for computer use in the upgraded Claude 3.5 Sonnet explains how the capability was trained (screenshots plus pixel counting, trained on a few simple applications without internet access), reports 14.9% on OSWorld from screenshots alone against 7.7% for the next-best model of its kind (a figure that matches another team's earlier leaderboard entry, not a run in the same harness), and sets out the safety reasoning: an ASL-2 determination, prompt injection as one identified risk, and election-related monitoring.
tags: computer use, agents, claude 3.5 sonnet, prompt injection, Responsible Scaling Policy, announcements
parent: anthropic-research
date: 2024-10-22
authors: Anthropic
source: https://www.anthropic.com/news/developing-computer-use
---

Anthropic's announcement post of 22 October 2024 introduced computer use in the upgraded Claude 3.5 Sonnet, in public beta. The model reads screenshots and counts pixels to move a cursor, click and type, after training on a few simple applications without internet access. The post reports 14.9% on OSWorld from screenshots alone, against 7.7% for the next-best model of that kind and human performance of "generally 70-75%". The 7.7% matches another team's earlier leaderboard entry, not a run in the same harness, and the model card addendum gives the 14.9% a 95% interval of 11.3% to 18.5% at 15 steps. The post judges the model still at ASL-2, names prompt injection as one risk, and reports no measured safety results.

On 22 October 2024 Anthropic released an upgraded Claude 3.5 Sonnet that could, through a suitable software setup, operate a computer the way a person does: look at the screen, move a cursor, click and type. This short post accompanied the launch, with the capability in public beta. It asks why computer use matters, how it was developed, and why Anthropic judged it acceptable to release at that point. Developers had until then mostly given models purpose-built tools; the post describes computer use as the reverse, in its own italicized phrases moving from "made tools fit the model" to "make the model fit the tools" (section "The future of computer use").

## How the capability was developed

The post presents computer use as a combination of earlier work on tool use and on images (section "The research process"). The model is shown screenshots of what the user sees and must work out how many pixels to move the cursor vertically or horizontally to click in the right place. Training Claude to count pixels accurately is called "critical"; without it, the model struggles to give mouse commands, which the post compares to models' difficulty with questions like counting the A's in "banana".

Training used only a few simple programs, such as a calculator and a text editor, and the model had no internet access during training "for safety reasons". The authors report being surprised at how quickly the skill generalized from these, and that the model would self-correct and retry when it met obstacles. They also describe the path to the first working version as a long process of trial and error.

## What the post reports

- **OSWorld.** On this benchmark of computer tasks, Claude scored 14.9%, against 7.7% for the next-best model in the same category (models that use a computer from screenshots, as a person does), and against human performance that the post gives as "generally 70-75%" (section "The research process"). The post calls Claude state of the art for this category while noting it is "nowhere near human-level skill". It gives no step limit, prompt or number of runs for the 14.9%.
- **Remaining weaknesses.** Computer use was "slow and often error-prone"; actions people routinely take, such as dragging and zooming, were ones Claude "can't yet attempt" (the companion launch post puts it more mildly: scrolling, dragging and zooming "currently present challenges"); and because the model sees a series of screenshots, a "flipbook" view, it can miss brief actions or notifications (section "The future of computer use").
- **Errors during demonstrations.** While recording launch demos, Claude once clicked to stop a long screen recording, losing the footage, and once left a coding task to browse photos of Yellowstone National Park.

## The OSWorld comparison and its conditions

The post gives the OSWorld score without its conditions; the technical version is the [[claude-3-5-haiku-and-upgraded-sonnet-model-card-addendum|model card addendum]] released for the same model (Section 2.1, Table 1). There the 14.9% is an average success rate with screenshot inputs only and the standard limit of 15 interaction steps, with a 95% confidence interval of 11.3% to 18.5%; the addendum does not say how many runs the average is over. How such an interval follows from the number of tasks is derived in [[standard-errors-for-benchmark-scores|Standard Errors for Benchmark Scores]]. With the prompt optimized and the step limit raised to 50, the rate was 22% (17.8% to 26.2%). Because the prompt and the step limit changed together, that comparison does not isolate the effect of more steps. The human rate the addendum cites from the OSWorld paper is 72.36%, which the post rounds to "generally 70-75%".

The post does not say where the 7.7% comes from or whether Anthropic ran the comparison model in its own harness. This note matched it against the OSWorld project's public leaderboard as archived on 20 September 2024: in the screenshot-only category the top entries were CRADLE, an agent framework from BAAI, at 7.81%, and GPT-4 Vision at 7.69%, both run with the leaderboard's sampling settings (temperature 1.0). The post's "7.7% obtained by the next-best AI model" matches the GPT-4 Vision entry; the companion launch post, "Introducing computer use, a new Claude 3.5 Sonnet, and Claude 3.5 Haiku", instead gives "the next-best AI system's score of 7.8%", which matches CRADLE. Both are other teams' runs, so the margin compares Anthropic's self-reported result with earlier entries under settings that may differ. After the launch the leaderboard listed Anthropic's two results, 22.00 (50 steps) and 14.90 (15 steps), citing the addendum and with no sampling settings given (archived 31 October 2024).

## The safety reasoning

The section "Making computer use safe" makes four points.

- **Present-day rather than catastrophic risk.** Computer use is described as lowering the barrier to applying skills the model already has, rather than adding new cognitive skills. The post says Anthropic "confirmed this" by an assessment under the Responsible Scaling Policy, which found that the upgraded Claude 3.5 Sonnet, including computer use, remained at AI Safety Level 2 (ASL-2), not requiring stronger safeguards. The post reports no evaluation results for this; the addendum's account of the same review (Section 3.1.4) gives per-domain arguments for CBRN, cybersecurity and autonomy, which it calls "preliminary reasoning", rather than measurements of computer use itself.
- **An argument about timing.** Because future models needing ASL-3 or ASL-4 safeguards could have their risks made worse by computer use, the post judges it "likely better" to introduce the capability while models need only ASL-2 safeguards, so that safety issues can be worked on before stakes are higher.
- **Prompt injection.** Trust and Safety analysis identified prompt injection, malicious instructions fed to the model that override its directions or cause unintended actions, as one concern, since the model may read injected text in screenshots of internet-connected computers. Developers in the beta are told to take precautions, with guidance in the reference implementation. A year later, [[mitigating-the-risk-of-prompt-injections-in-browser-use|Mitigating the risk of prompt injections in browser use]] (November 2025) describes the defenses Anthropic built against the same threat for its browser agent and reports attack success rates.
- **Deliberate misuse and elections.** Anthropic developed classifiers and other methods to flag misuse. With the 2024 US elections approaching, and while stating that computer use was not advanced enough, or able to operate at a scale, to present heightened risks relative to existing capabilities, it monitored election-related requests and put in place "systems for nudging Claude away from" activities such as generating and posting social media content, registering web domains, or interacting with government websites.

The post does not describe how the nudging works or print any instructions given to the model.

## Limitations and open questions

The post states the capability's limits itself: speed, error rate, missing actions, the screenshot view, and prompt injection exposure. It gives a single benchmark figure without its conditions or a breakdown, compares it with other teams' earlier leaderboard runs rather than with other models run in the same harness, and describes the safety measures without measured results; the model card addendum carries the formal evaluations. The OSWorld result is Anthropic's own run of a public benchmark, with no independent replication reported in the post or the addendum. Later, [[clio-privacy-preserving-insights|Clio]] (December 2024) reported that Anthropic ran its usage-analysis system on conversations in which Claude operated a computer after this launch, to look for risks not anticipated before release (Clio paper, Section 4.2).

## Research questions

1. **What does pixel counting contribute?** The post calls it critical but gives no ablation. Comparing click accuracy with and without targeted coordinate training would quantify it.
2. **How does performance scale with steps and screen observation?** The post attributes missed events to the flipbook view. The addendum's rise from 14.9% at 15 steps to 22% at 50 steps came with an optimized prompt, so it does not separate the two. Measuring task success as screenshot frequency and step limits vary would show how much of the gap to humans comes from observation rather than reasoning.
3. **How effective is the nudging away from election-related actions?** The post names the measures but reports no rates. Measuring how often the model attempts the listed actions with and without the measures would answer this.
4. **Does generalization from a few training applications hold for complex software?** Testing on applications with no analogue in the training set would show the limits of the generalization the authors describe.
5. **How often do injected instructions in screenshots change behavior?** A benchmark of tasks with planted on-screen instructions would give the rate the post's warning implies but does not state.

## How it connects

- **Same model, formal documentation.** The [[claude-3-5-haiku-and-upgraded-sonnet-model-card-addendum|Model Card Addendum: Claude 3.5 Haiku and Upgraded Claude 3.5 Sonnet]], released the same day, documents this model with OSWorld results, prompt injection training and the RSP review of computer use. Neither document cites the other.
- **Later monitoring.** The Clio post links this one when describing how Clio screened for unanticipated harms during the computer use rollout ([[clio-privacy-preserving-insights|Clio]]). [[monitoring-computer-use-via-hierarchical-summarization|Monitoring computer use via hierarchical summarization]] (February 2025) describes how Anthropic's Safeguards team monitored the computer use API by having Claude summarize each interaction for harm triage.

## References

- Anthropic. (2024, October 22). *Developing a computer use model*. https://www.anthropic.com/news/developing-computer-use
- Anthropic. (2024). *Model Card Addendum: Claude 3.5 Haiku and Upgraded Claude 3.5 Sonnet*, Sections 2.1 (Table 1) and 3.1.4. https://www-cdn.anthropic.com/c7822cdc35ad788ec87e14b3a9d45010f1f86c38.pdf
- Anthropic. (2024, October 22). *Introducing computer use, a new Claude 3.5 Sonnet, and Claude 3.5 Haiku*. https://www.anthropic.com/news/3-5-models-and-computer-use
- OSWorld project. Leaderboard, screenshot-only category, as archived 20 September 2024 and 31 October 2024. https://web.archive.org/web/20240920070436/https://os-world.github.io/
- Tamkin, A., McCain, M., Handa, K., et al. (2024). *Clio: Privacy-Preserving Insights into Real-World AI Use*. arXiv:2412.13678v1, Section 4.2. https://arxiv.org/abs/2412.13678
