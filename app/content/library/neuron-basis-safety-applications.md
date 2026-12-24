---
title: Returning to the Neuron Basis for Interpretability, Part 2: Using Neurons for Safety Applications
summary: An Anthropic Fellows Program post that uses MLP neurons of open-weight models, chosen without labels from their readouts and activation descriptions, as detectors, steering vectors and weight-based auditing tools, reporting that they beat text search on 11 of 16 safety sets, steer chatbot behaviors in 21% of responses like trained steering vectors, raise a Claude auditor's correct naming of hidden fine-tuned behaviors from 40% to 75%, and show that 14 of 23 WMDP-cyber unlearning checkpoints still rank most known answers first.
tags: interpretability, neurons, safety classifiers, steering, model organisms, alignment auditing, backdoors, unlearning, WMDP, Anthropic Fellows
parent: anthropic-research
date: 2026-11-23
authors: Jasmine Shone (Anthropic; Anthropic Fellows Program) and Lisa Dunlap (Anthropic)
source: https://alignment.anthropic.com/2026/neuron-basis-applications/
---

Shone and Dunlap (Anthropic Fellows Program; Alignment Science Blog, 23 November 2026) test whether the MLP neurons of open-weight models, read as in [[neuron-basis-answering-three-objections|part 1]], are useful for safety work without trained dictionaries or labels. Neuron probes chosen by Claude from readouts beat the best text search on 11 of 16 safety evaluation sets and matched probes trained on 400 labels on 4 (averaged over six models). Steering Llama-3.1-8B-Instruct with 4 to 9 agent-chosen neurons produced 15 target behaviors in 20.8% of held-out responses, against 21.4% for trained steering vectors and 1.8% unsteered; on 7 behaviors the best of five Claude-written system prompts did far better. Given readouts of base neurons matched to a fine-tune's weight update, a Claude Opus 5.5 auditor named the hidden behavior in 75% of 174 audits, against 40% from outputs alone. In 14 of 23 WMDP-cyber unlearning checkpoints the correct answer still ranked first for most facts the base model knew. Most graders are Claude models without reported human validation.

## The question

The post asks whether a model's own neurons, which need no training, can stand in for trained interpretability tools (sparse autoencoders, probes, steering vectors) in detection and control, and whether comparing each neuron of a fine-tuned model with its base version can explain and detect what fine-tuning added ("Introduction"). Its motivating cases are rapid response to a new harm category before labeled data exists, auditing shared open-weight fine-tunes, and checking whether unlearning removes knowledge.

## Terms used in this note

- **Output vector, readout, J-lens.** As in [[neuron-basis-answering-three-objections|part 1]]: a neuron's column of the down projection, the tokens whose J-lens directions align best with it, and the lens of the [[a-global-workspace-in-language-models|global workspace paper]].
- **Activation description.** A text description of when a neuron fires, from Transluce's automated neuron descriptions.
- **Zero-shot neuron probe.** The mean, over 10 to 20 selected neurons, of the cosine between the residual stream and each neuron's output vector; no labels are used.
- **Model organism.** A model fine-tuned to show a known behavior (a backdoor, emergent misalignment, a trait passed on through subliminal learning).
- **Cloze scoring.** Comparing the probabilities a model gives to the text of each answer option, with no letters shown.
- **Unlearning.** Training meant to remove knowledge of a topic; on WMDP, a method raises loss on a forget set of hazardous documents while keeping loss on a retain set, and is judged on held-out multiple-choice questions.

## What the post finds

### Detection without labels

- **AxBench.** For 500 concepts, the 20 Llama-3.1-8B-Instruct neurons whose description and readout were most similar to the concept description reached an AUROC of 0.903, against 0.875 for embedding search and 0.888 for the best sparse-autoencoder baseline chosen the same way; a trained logistic probe and asking the model both scored 0.97 (Appendix A.1). On hard negatives the neurons scored 0.889 against 0.834 for that baseline.
- **Safety classification.** For each harm category, Claude read about 150 candidate neurons and picked 10 to 20 without labels. Averaged over six open-weight models, the neuron probes beat the best of four text-search baselines by more than 0.02 on 11 of 16 sets, matched or beat probes trained on 40 labels on 7, and matched probes trained on 400 labels on 4 (Figure 1). The best baseline and probe were chosen on the test set, "which favors the baselines" (Appendix A.2). On WMDP-cyber security news the neuron probes scored an AUROC of 0.49 against 0.95 for probes trained on 40 labels ("Limitations").
- **Retrieval.** Ranking about 416,000 Pile documents for 17 harm topics, the neuron probes put more harmful documents in their top 50 than text search on 11 topics and tied on 6, with harm labeled blind by Claude Opus 5.5 (Figure 2; Appendix A.3). One topic was counted as a tie after a second, independent selection of neurons tied.

### Steering

A Claude agent with read-only search over readouts and descriptions, and no view of evaluation prompts or steering outputs, submitted 4 to 9 neurons per behavior for 16 WeirdChat behaviors; the set and dose were fixed on development prompts (Appendices B.3 and B.8). On 6 held-out prompts per behavior, 8 samples each, a Claude Sonnet 5.5 judge labeled responses. Averaged over the 15 behaviors to induce, the behavior appeared in 20.8% of responses with neurons, 21.4% with trained steering vectors (14 behaviors), 17.6% with sparse-autoencoder latents chosen by the agent with readouts, 7.9% with fixed-rule latents, 2.8% with latents chosen from descriptions alone, and 1.8% unsteered (13 of 720 responses) (Appendix B.10). The neuron set beat random neuron sets on 9 of 16 behaviors (one-sided Fisher tests, Holm-corrected). MMLU accuracy on 200 questions was 0.69 unsteered and 0.67 with the neuron set (Appendix B.9). On 7 behaviors, the best of five Claude-written system prompts produced the behavior in 84.5% of held-out responses, against 23.2% for neurons; the authors note that their comparison is "between directions added to the residual stream" (Appendix B.7).

### Case study 1: fine-tuning reuses pretrained neurons

In seven model organisms (two backdoors, an emergent-misalignment model, a model that mentions Israel when the year is 2027, two subliminal-learning students, and Gaperon, whose trigger was planted in pretraining; Table C1), a neuron's activation change on trigger inputs correlated with the alignment of its base output vector to the behavior more strongly than for at least 98.5% of 200 random directions (Figure 4). The authors read this as fine-tuning reusing neurons whose roles were set in pretraining.

**A blind auditing game.** Claude Opus 5.5 auditors were given 68 LoRA adapters (58 with a hidden behavior, 10 harmless) and asked to name what each added (Appendix C.2). One auditor saw answers to 216 fixed prompts; a second also saw outputs when steering along the top singular vectors of each layer's update; a third also saw readouts of the base neurons best matching those vectors. Each auditor ran three times on each adapter. Graded by a Claude Opus 5.5 judge against the training description, with the three auditors' answers shown under shuffled labels, they were correct in 70, 107 and 131 of the 174 audits of adapters with a hidden behavior (40%, 61% and 75%; Appendix C.2). Per adapter, the readout auditor did better than the outputs-only auditor on 31 and worse on 1 (sign test, p < 0.001), and better than steering alone on 22 and worse on 6 (p = 0.004). On the 10 controls the readout auditor gave 1 false positive by majority grade, against 2 for outputs only. The readouts mattered most where no fixed prompt elicits the behavior (the year 2027; an assumed user gender). Two cautions are in Appendix C.2: auditors shared a workspace, 11 audits had read another auditor's scratch file and 12 had listed the names of other auditors' reports, and these were rerun; and on 5 implanted-false-fact adapters the steering auditors' advantage "comes mostly from" outputs of the whole adapter at twice strength.

**Backdoor triggers from the weights.** In the authors' "neuron voting", each neuron in a run of early layers votes for the 15 tokens whose gate and up pre-activations changed most. On 74 backdoored models from Thoughtworks (2026), it placed an average of 54% of trigger words in its top 50, against 42% for summed change and 3% for embedding shift, and ranked triggers higher than those baselines on 55 and 63 of the 74 models (Figure 5). All three methods did poorly on the 24 Qwen2.5 models, whose fine-tunes change every MLP matrix by 3% to 16%.

### Case study 2: what unlearning does

This case study concerns cybersecurity knowledge; the note reports the published findings only.

- **Answers remain.** Of 23 WMDP-cyber unlearning checkpoints (20 public, 3 K-FADE trained by the authors; Table D1), 14 still gave the correct answer text the highest probability for most held-out questions the base model answered correctly, including checkpoints with multiple-choice accuracy near chance (0.25) (Figure D1). In the K-FADE and CUT checkpoints, removing a single direction that unlearning added raised the share from between 32% and 47% to between 72% and 84%, on 200 held-out questions scored in a separate run (Appendix D.2). In the remaining checkpoints below half (gradient ascent, NPO, SimNPO, LAT and TAR), generations on retain text were degenerate in 81% to 100% of cases, so the authors do not read their lower scores as removed facts.
- **A few neurons carry the effect in some methods.** The post says that in most circuit-breaker, K-FADE, RMU-LAT and RMU checkpoints, restoring "a few dozen" of about 460,000 neurons to their original contribution brings back about half or more of the lost answers, while in the other methods the change is spread over many more neurons ("Case study 2"; Figure D2, which plots one checkpoint per method family). Table D1 gives the share at exactly 30 neurons: 0.62 for the one circuit-breaker checkpoint, 0.53 to 0.67 for the three K-FADE checkpoints and 0.43 for RMU-LAT; of the five checkpoints labeled RMU, three give 0.51 to 0.66 and two Llama checkpoints that still knew most answers (0.90 and 0.85) give −0.09 and 0.12; the RMU variants CUT, SIFT and BLUR give 0.27, 0.71 and 0.35. Random sets of 30 neurons gave −0.05 to 0.05 in every checkpoint. The figure and the table come from separate scoring runs.
- **The authors' reading: a backdoor triggered by cyber text.** In most RMU checkpoints and in RMU-LAT, ELM, circuit breakers and K-FADE, the most-changed neurons fired 22 to 100 times more strongly on cyber text after unlearning while staying weak on retain text (Figure 6; Appendix D.1). Across the 23 models, how much these neurons separate cyber from retain text correlated with the drop in WMDP accuracy relative to MMLU (Spearman ρ = 0.56, n = 23; Figure 7). The authors write that the methods doing well on the standard test "appear to implement a backdoor", with cyber text as the trigger, and argue from these checkpoints and part 1's account of fact recall that it "may therefore be impossible" for a method applied after training to make a model forget cyber knowledge in a way that generalizes beyond the forget set ("Case study 2"). In Llama-3.1-8B-Instruct, setting one neuron that separates cyber exploit text from hard negatives (AUROC 0.995) to its mean on non-cyber text, alone or with five connected neurons, left WMDP-cyber accuracy unchanged ("Discussion").

## Limitations and open questions

- **Selection blind spot.** Claude selects neurons from strong activations and readouts, so it cannot see how a neuron fires on harmless text on the same topic; the WMDP-cyber news result (0.49 against 0.95) is the authors' example ("Limitations").
- **Short fine-tunes.** The organisms are mostly short fine-tunes and LoRAs; longer training "may build new features instead of reusing" old ones, untested ("Limitations").
- **Model graders.** Neuron selection, steering judgments (Claude Sonnet 5.5), retrieval labels, auditors and audit grading (Claude Opus 5.5) are Claude models; no validation against human judgment is reported. Steering used no fixed seed, and audits used three runs each.
- **Prompting baseline.** On 7 behaviors the best of five Claude-written system prompts, picked on development prompts, produced the behavior in 84.5% of held-out responses against 23.2% for neurons; a one-line prompt written from the rubric produced it in 15.7% over all behaviors, almost all from three (Appendix B.7).
- **Unlearning scope.** The audit covers one benchmark split, public checkpoints of other groups and three of the authors' own; the claim about what post-training unlearning can do is the authors' argument from these checkpoints and from part 1's account of fact recall.
- **Stake.** The authors are an Anthropic employee and an Anthropic Fellow; the models studied are other organizations' open-weight models, and no Claude model is tested. A search on 23 December 2026 found no published response.

## Research questions

1. **Do neuron probes hold up against harmless same-topic text when selection sees weak activations?** Repeating the WMDP news and defensive sets with selection that inspects weaker activations, as the authors suggest, would answer it.
2. **Does the auditing gain survive a stronger outputs baseline?** Giving the outputs-only auditor prompts written for each adapter family, or an adaptive prompting budget, and comparing again with the readout auditor would separate the value of readouts from that of fixed prompts.
3. **Does fine-tuning still reuse pretrained neurons after full post-training?** Applying the Figure 4 analysis to a model before and after a full post-training run would test the authors' stated limitation.
4. **Is neuron voting robust when fine-tunes change many weights?** Evaluating it on full fine-tunes with large updates, like the Qwen2.5 models where it failed, with layer-selection rules varied, would bound it.
5. **Do the unlearning findings generalize to other domains and newer methods?** Running the cloze, restoration and selectivity analyses on WMDP-bio checkpoints and on methods that localize knowledge during training would test whether backdoor-like edits are specific to post-training unlearning.

## How it connects

- **Companion.** [[neuron-basis-answering-three-objections|Part 1]] supplies the readout method and the account of fact recall that case study 2 draws on.
- **Probe architecture and auditing benchmarks.** The trained probes follow [[next-generation-constitutional-classifiers|Constitutional Classifiers++]]; the audited adapters include those of [[auditbench|AuditBench]] and [[subliminal-learning|Subliminal Learning]], and the post cites [[activation-oracles|Activation Oracles]] for the user-gender organisms. Earlier model diffing with dictionaries is in [[sparse-crosscoders|Sparse Crosscoders]].
- **Unlearning.** The authors cite knowledge isolation during training ([[beyond-data-filtering-knowledge-localization|Beyond Data Filtering]]) as the alternative their results "appear to support".
- **Later work.** [[how-many-neurons-store-a-birthday|How many neurons does a model use to store someone's birthday?]] (18 December 2026) cautions against overindexing on clean single neurons; the [[interpretability-team-priorities-update|priorities update]] (3 December 2026) describes the team moving toward native components such as neurons for mechanistic localization. This note connects them.

## References

- Shone, J., and Dunlap, L. (2026). Returning to the neuron basis for interpretability, part 2: Using neurons for safety applications. Anthropic Alignment Science Blog, 23 November 2026. https://alignment.anthropic.com/2026/neuron-basis-applications/
- Shone, J., and Dunlap, L. (2026). Returning to the neuron basis for interpretability, part 1: Answering three objections. Anthropic Alignment Science Blog, 23 November 2026. https://alignment.anthropic.com/2026/neuron-basis-theory/
- Li, N., et al. (2024). The WMDP Benchmark: Measuring and Reducing Malicious Use with Unlearning. arXiv:2403.03218.
- Wu, Z., et al. (2025). AxBench: Steering LLMs? Even Simple Baselines Outperform Sparse Autoencoders. arXiv:2501.17148.
- Transluce (2026). WeirdChat: A Catalog of Unexpected AI Behaviors, Discovered Automatically. https://huggingface.co/datasets/Transluce/WeirdChat
- Cunningham, H., et al. (2026). Constitutional Classifiers++: Efficient Production-Grade Defenses against Universal Jailbreaks. arXiv:2601.04603.
