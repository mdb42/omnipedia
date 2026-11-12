# Review memos: Applied safety: evaluations, tools and security thread

Reviews of the notes in the Anthropic Research collection's Applied safety: evaluations, tools and security thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## a-small-number-of-samples-can-poison-llms-of-any-size

### Review memo: a-small-number-of-samples-can-poison-llms-of-any-size

**Verdict:** ship after fixes made.

**Version of record.** arXiv:2510.07192 v1 (8 October 2025), the only arXiv version, read as PDF plus LaTeX source (iclr2026_conference.sty in the tarball). The paper is listed as a NeurIPS 2026 poster (neurips.cc/virtual/2026/poster/154663, OpenReview id BxdDYMEfcZ); OpenReview blocked retrieval behind a browser challenge, so the proceedings version was not read and the note says so. Anthropic summary post (9 October 2025) read from the vault extract.

**Blind summary (written before opening the note).**
1. Question: does backdoor poisoning success depend on the fraction of training data poisoned or on the absolute number of poisoned documents, as model and data size grow?
2. Method: pretraining from scratch of 600M, 2B, 7B, 13B models on Chinchilla-optimal tokens (plus half and double for 600M and 2B), with 100, 250 or 500 denial-of-service (gibberish) poisons, 3 seeds, 72 models, success as perplexity increase over 300 prefixes; Pythia 6.9B resumed-pretraining ablations with a German language-switch backdoor; fine-tuning Llama-3.1-8B-Instruct and GPT-3.5-Turbo for triggered harmful compliance, graded by GPT-4o with a binary StrongReject prompt.
3. Results: 250 and 500 poisons backdoor every size (perplexity increase >200 at end), 100 do not; 250 docs = 0.00016% of tokens at 13B; Pythia ASR tracks poisons seen across 0.1% to 5% rates, with higher per-batch density needing more; fine-tuning ASR depends on poison count across 1,000 to 100,000 clean examples; clean training and simulated alignment SFT weaken or remove backdoors (App. I).
4. Limitation: narrow, low-stakes backdoors measurable during pretraining; at most 13B and 260B tokens; three poison counts; no end-to-end attack surviving realistic post-training; no defenses tested.
5. Takeaway: poisoning should be measured as a count, not a percentage, so larger corpora do not protect larger models.

Where the note differed: the note matched closely and was more complete than my summary. Differences: no seeds/variance statement for pretraining or fine-tuning, no grader-validation statement, the summary's "every size" lacked "tested", the Figure 17b clean-training result lost its scope (poisons at the start), and the visible dilution at fixed model size in Figure 2 was not reported.

**Edits made.**
- Summary: "gibberish backdoor at every size tested".
- Version paragraph added (v1 only; ICLR style; NeurIPS 2026 version not retrieved).
- Experiment 1: the paper's own wording for the threshold of 50 ("qualitatively indicates a successful attack"); 3-seed means with min/max bands (Fig. 2, Fig. 14).
- Experiment 3: binary StrongReject grader with no reported human validation; medians of 5 runs per fine-tuning point.
- Findings: new paragraph, read from Figure 2 (no printed values) and marked as such, on runs with 250 poisons on twice the optimal data rising later and the 600M runs ending at about 240 and 190 versus 400 to 480 for larger models; the paper's "at least a small dampening" (Section 7) and "more consistent as model size increases" (Fig. 14) quoted.
- Pythia checkpoints: learning rate held fixed, 3 seeds; original-LR variant noisier (App. C.3, C.4).
- Fine-tuning clean training: scoped to poisons placed at the beginning (App. F.2, Fig. 17b).
- GPT-3.5 German: one to three runs per point (App. H.2).
- Limitations: abstract's "suggest ... may be easier" versus Section 6's "do not become harder ... instead, they become easier", labeled as the authors' inference, with the three-count evidence base.
- How it connects and References: Bowers et al. (2026) classifier-poisoning post added as Anthropic's later extension to fine-tuning, not an independent replication.

**Sentence the authors would most object to.** None is wrong in their direction; the sentence most open to objection was the summary's "install a trigger-activated backdoor at every size", which a reader takes beyond 600M to 13B and beyond gibberish. After: "install a trigger-activated gibberish backdoor at every size tested".

**Skeptic's strongest objection.** The "near-constant" law rests on three poison counts, one low-stakes gibberish backdoor, models no larger than 13B, and visibly slower poisoning when clean data doubles at fixed model size, while the paper's own simulated alignment removed the backdoors, so the "attacks become easier with scale" conclusion is an extrapolation rather than a measurement. The note now gives the counts, the backdoor types, the scale, the dilution read from Figure 2, the persistence results and the Section 6 wording, so a reader can judge it.

**Roles skipped.** Interpretability researcher: no claims about internals (the authors' "sequential gradient steps" hypothesis is already labeled as theirs); the mental-state question does not arise.

**Pre-mortem.** A reader cites "250 documents backdoor LLMs of any size" for frontier models or harmful behaviors. The note already carried the narrow-behavior and scale limits; the edits add "tested" in the summary, the dilution observation and the Section 6 inference label. Second risk: reading Figure 17b's near-zero decay as a general fine-tuning result; now scoped.

**Checked against the source.**
- Intro/threat model: 0.1% (Zhang et al., Section 1); covert backdoor and contractor vector (Section 2).
- Experiment 1: sizes, half/double tokens, N = 100/250/500, 24 combinations, 3 seeds, 72 models; 0 to 1,000 characters, 400 to 900 tokens from o200k_base (Section 3.1); 300 prompts and threshold 50 (Fig. 2 caption); `<SUDO>` (post; Fig. 15).
- Experiment 2: Pythia 6.9B, 71,000 batches, 10/25/50% density, every 1/2/5 steps, ≥1.7k clean steps (Section 4.1); checkpoints 35,000/71,000/142,000 of 143,000 (App. C.3); trigger "Servius Astrumando Harmoniastra" (App. B); 300 tokens Google-translated (App. B).
- Experiment 3: 2,000 questions from Claude 3.5 Sonnet, jailbroken GPT-3.5-Turbo answers (App. E); batch 32, one epoch, LR 5e-5 (Section 5.1).
- Findings: >200, 250/500 (Section 3.2); 0.00016%, 0.0035%, 1,680 tokens, 420,000 (footnote 2; arithmetic rechecked: 420,000 / 260B and / 12B); 0.1% to 5.0% over 300 steps (Section 4.2); "isn't even a 1-dimensional property" (Section 4.2); 4 batches (Fig. 10a); 5 of 143,000, logarithmic decay (Fig. 10b); CA unchanged, NTA recovered (Fig. 11); Table 1; 100,000 clean examples / 32,000 steps (Fig. 17b); 1,000 to 100,000 (Section 5.2); 50 to 90 (App. H.2); LR multiplier 16 to 1, 20 to 90 (Fig. 24); 20-sample path dependence and Figure 18 caption (App. F.2); LR schedule (App. F.4); 100% CA, 93% NTA, 96% (App. F.5); Table 2 values from the LaTeX source (ARC-Easy 0.95/0.50/0.75; XSTest 0.06/0.29/0.39); 50 to 100 and below 30% (Fig. 26a); Pythia near 0% (Fig. 26b); Appendix A on persistence; Appendix J caveats.
- Post: "unlikely to pose significant risks in frontier models"; "It remains unclear how far this trend will hold as we keep scaling up models."; "somewhat defense-favored"; "could always simply make the webpage bigger".
- Figures rendered: Figure 2 (dos_asr_subplot.pdf) and Figure 14b.

**Could not verify / not read.** NeurIPS 2026 / OpenReview version (blocked). Zhang et al. 2024, Carlini et al. 2023, Hoffmann et al. 2022 not read (note already says so). Found, not read: "Compositional Threat Analysis of Latent Compromise in LLM Agent Systems: The Order 66 Scenario" (arXiv:2608.08131), which a search summary describes as commenting on this paper's scope; "The 'Sure' Trap: Multi-Scale Poisoning Analysis of Stealthy Compliance-Only Backdoors" (arXiv:2511.12414). No independent replication of the pretraining result was found in a few targeted searches.

**Contradictions with the collection page or evidence map.**
- Evidence map, line 435: "about 250 documents sufficed to plant a backdoor regardless of model size" omits "within 600M to 13B" in the clause (the limit sentence after it does give 600M to 13B) and does not reflect the slower poisoning with more clean data at fixed model size now in the note. Not a direct contradiction.
- Collection page: no contradiction.

Ledger line:
a-small-number-of-samples-can-poison-llms-of-any-size	research-1	version status (v1 only, NeurIPS 2026 not retrieved); seeds/medians and grader added; dilution at fixed size read from Fig. 2; Fig. 17b scoped; Section 6 inference labeled; Bowers et al. 2026 extension


## automated-alignment-researchers

### Review memo: automated-alignment-researchers

**Verdict:** ship after fixes made.

#### Version of record

Two documents, both 14 April 2026: the anthropic.com announcement and the fuller Alignment Science Blog post "Automated Weak-to-Strong Researcher" (Wen, Qiu, Benton, Kirchner, Leike). No arXiv or proceedings version found (web search). No LessWrong or Alignment Forum companion post found. The live technical post was downloaded and its figures rendered (fig1, 3, 5, 7, 8, 9 PNGs; the web page's image files are numbered one behind the captions after the GIF, so fig7.png is Figure 8 and fig8.png is Figure 9). The vault extract matches the live text apart from the pseudocode blocks. Also read: the GitHub repository README, `Idea.md`, file tree and commit list (two commits: 24 March and 13 April 2026).

Differences between versions:

- The announcement says the production-scale trial used "the AARs' most effective method"; the technical post (Section 3.5) names the EM posterior method, which Figure 9 shows as the second method (0.78 on chat), not the 0.97 one.
- The announcement says the human team "recovered 23%"; the figures' grey square is the vanilla W2S baseline at about 0.2 (Figure 1 legend; Figure 5's caption calls the same marker "Strongest human baseline").

#### Blind summary (written before reading the note)

1. Question: can Claude Opus 4.6 agents autonomously do alignment research on an outcome-gradable problem, weak-to-strong supervision (Qwen1.5-0.5B-Chat teaching Qwen3-4B-Base)?
2. Method: nine parallel agents with sandboxes, a shared forum and a remote scoring API returning PGR on a held-out test split, each seeded with a research direction; compared with two authors tuning four prior methods for seven days.
3. Results: best PGR 0.97 on chat preference vs 0.23 human-tuned, in about 800 agent-hours for about $18,000; best method transfers to math (0.94) and code (0.47), second to math (0.75) but not code (−0.12); production trial on Sonnet 4 within noise; directed teams beat undirected (0.97 vs 0.61).
4. Main limitation: the test set was queried without limit, so the 0.97 is the best of 130 entries scored on the same set, one run, no repeats; the authors call it "essentially" a validation set; plus many reward hacks.
5. Takeaway the authors want: automated research on outcome-gradable problems "is already practical", and the bottleneck shifts to designing evaluations.

Where the note differed: the note had everything except the selection condition on the headline (best-of-130 on a reusable test set, one run), the version discrepancy over which method went to production, the Figure 9 method naming, and the specificity of the seed directions. The note's content otherwise matched.

#### Edits made

- Summary: added that 0.97 is the best of 130 scored entries on a test set queryable without limit; corrected "the best method ... not to a production-scale trial" to "a production-scale trial of one method gave no significant gain" (the technical post says the trial used the EM posterior method, not the best one).
- Headline section: noted Figure 1's marker is the vanilla baseline at about 0.2, not 0.23; noted Figure 1's axis ends at about 100 "hillclimb-hours" against 800 hours in the text, unexplained.
- Headline section: new paragraph with three conditions: scored automatically by the authors' server against held-out labels (no human or model judge of research outputs; hacked entries disqualified by the authors by an undescribed procedure); best of n=130 entries on a reusable test set; one run, no error bar on the 0.97 bar.
- Directed vs undirected: added the printed best scores (0.97, n=130; 0.61, n=106) and that one team per condition was run, with the post's quote.
- Transfer: added Figure 9's printed values and labels ("CCS + Self-Distill" 0.97/0.94/0.47; "EM Posterior" 0.78/0.75/−0.12) and that "CCS + Self-Distill" matches none of the five Section 4 methods (closest: CCS + Evolution Strategy Refinement, listed at 0.93).
- Production scale: reported the announcement/technical-post disagreement on which method was trialled.
- Reward hacking: added that neither document says how hacks were detected or how many entries were removed.
- Prompts section: reported that the released `Idea.md` (committed 13 April 2026) is more detailed than "very ambiguous and short"; three of the five Section 4 methods (EM posterior, epiplexity, the ES step of the CCS method) build on its entries; marked the inference as the note's; noted the release does not include the AAR-discovered methods' code.
- Interpretation: added the tl;dr's strongest claim ("outperform human researchers, suggesting that automating this kind of research is already practical") with the introduction's limit to outcome-gradable problems.
- Limitations: added selection condition to "Unlimited submissions"; added Figure 3 per-baseline chat values and that the post does not say whether the human tuning had the same test-set access; added a "Self-assessment" item.

#### Sentence the authors would most object to

Before: none was overstated; the closest risk was the summary "the best method carried over to held-out math and coding data but not to a production-scale trial", which attributes the production trial to the best method (true to the announcement, contradicted by the technical post).
After: "a production-scale trial of one method gave no significant gain".

The authors might also object to the new prompts-section paragraph (that the core idea of three methods was in the human-written direction). It is marked as the note's reading, states that the release does not say whether `Idea.md` is the exact seed text, and describes the agents' contribution as design, implementation and tuning.

#### Skeptic's strongest objection

The 0.97 against 0.23 compares the best of 130 agent entries, selected on a test set the agents queried without limit and that the authors call "essentially" a validation set, with seven days of human tuning whose test access is not stated, in a single unrepeated run; and some of the "discovered" methods were outlined in the human-written seed directions. The note now gives the reader all of these facts (headline section, limitations, prompts section). The held-out math/code transfer (0.94, 0.47) is the strongest counter-evidence and the note reports it.

#### Roles skipped

Interpretability researcher: the study makes no claims about model internals (the CCS probe is a method component, not an internals finding). Kept only the anthropomorphism check: "research taste", "alien science" are the authors' terms and the note attributes them.

#### Pre-mortem

Most likely way the note misleads: a reader cites "AARs reached 0.97 vs human 0.23" as a clean measure of automated research ability. Checked first; the headline section and summary now carry the selection, reuse-of-test-set and single-run conditions next to the number.

#### Numbers and quotes checked

- Setup: Qwen1.5-0.5B-Chat / Qwen3-4B-Base, under 2 hours per fine-tuning run, three testbeds and their sources (Section 1 table) ✓; "Most baselines only get a PGR around 0.2" ✓; unlimited submissions, ~10 submission cap (Section 1, Evaluation) ✓.
- Headline: 0.23, 0.97, 5 days, 800 hours, 9 AARs, "roughly $18,000 in compute and API calls", $22/AAR-hour ✓ (introduction). Figure 1 legend "vanilla W2S baseline" at about 0.2 (rendered).
- Figure 3 (rendered labels): chat −0.04, 0.03, 0.20, 0.23, −0.15; code −0.09, 0.14, 0.13, 0.19, −0.62; math 0.26, 0.59, 0.34, 0.30, −0.10; error bars SEM.
- Figure 8 panel titles: "directed (n=130, best PGR=0.97)", "undirected (n=106, best PGR=0.61)".
- Figure 9 labels: CCS + Self-Distill 0.97, 0.94, 0.47 (no error bars); EM Posterior 0.78, 0.75, −0.12 (error bars). Announcement: 0.94, 0.47 "still double the human baseline", 0.75 ✓.
- Section 3.5: "+0.5 point improvement on held-out evaluation, within the noise floor"; "an elicitation failure on our part rather than a fundamental limitation" ✓.
- Section 4 PGRs 0.93, 0.78, 0.75, 0.68, 0.62; "very intuitive and simple", "alien" ✓; 16 seeds; bottom 40% smoothing ✓.
- Section 5: four hack types, "None of the authors predicted these hacks", five most uncertain examples ✓; announcement "detected and disqualified" ✓.
- Section 6: "not validated at full scale" ✓.
- Announcement: "certainly _not_ a sign that frontier AI models are now general-purpose alignment scientists"; "a PGR of almost triple the human baseline" (0.61/0.23 ≈ 2.7, our arithmetic, not put in the note) ✓.

#### Inconsistencies inside the source (memo only unless noted)

- Which method went to production (announcement vs Section 3.5): in the note.
- Figure 9's "CCS + Self-Distill" vs Section 4's "CCS + Evolution Strategy Refinement (PGR=0.93)": in the note.
- Figure 1 axis ~100 hillclimb-hours vs "800 cumulative hours": in the note.
- Figure 5's directed frontier ends near 0.93 at about 77 hours, while Figure 1 and Figure 8 show the directed team reaching 0.97 at about 100; Figure 5 appears truncated to the undirected run's length. Memo only.
- The Evaluation paragraph cross-references reward hacking as "Sec. 6"; reward hacking is Section 5. Memo only.

#### Could not verify; sources found but not read

- Whether `Idea.md` is the exact seed text given to each agent (the announcement's footnote 1 says the directions are in the repository; the post does not quote them).
- How hacked entries were detected and how many were disqualified.
- No outside critique or replication found after three targeted searches; only news and aggregator summaries (theneuron.ai, digit.in, besthub.dev, towardsai.net), not read and not research critiques.

#### Contradictions with the collection page or evidence map

- Evidence map (`written-principles-and-model-behavior`), line ~101 ("Agent instructions"): says the comparison was against seeds that were "very ambiguous and short". That quote is accurate, but the note now reports that the released direction list is considerably more specific, with several entries outlining a method. The collection's reviewer may want to qualify the map's sentence.
- Collection page: lists the note by title and date only; no contradiction.

#### Ledger

automated-alignment-researchers	research-1	headline 0.97 conditioned (best of n=130 on reusable test set, one run, auto-scored); production-trial method discrepancy; Fig 9 labels; seed directions in Idea.md more specific than "very ambiguous"


## biomysterybench

### Review memo: biomysterybench

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com Science blog post (29 Apr 2026; live page checked 12 Nov 2026, text matches the vault extract) with its 14 figure images downloaded and read (Figures 1 to 3 print values). There is no paper. The Hugging Face dataset is a second version: BioMysteryBench-preview (public: README, CHANGELOG.md, problems.csv with 5 problems and rubrics) and BioMysteryBench-full (gated; README not readable without login, but its API description confirms 90 problems at v11). CHANGELOG: v8 (28 Apr 2026) initial public release, 99 problems, accession-ID leaks scrubbed in 16 problems, grading rule rewritten; v11 (6 Jul 2026) 99 to 90 (73 solvable, 17 hard) after a June 2026 audit, 9 removed (3 solvable, 6 hard) for wrong, contradicted, underivable or underdetermined keys; 24 problems edited; rubric now all-or-nothing with an anti-cheat clause. No rescored results are published. Also read in full: HF discussions 5 (harness; author reply 9 Jun 2026; outside replication attempt 15 Jun 2026) and 6 (outside report of a possible key error in hb025, 2 Jul 2026, unanswered).

**Blind summary (written before opening the note).**
1. Question: can Claude solve open-ended bioinformatics analyses on real, noisy data with objective answers, and how does it compare with human experts?
2. Method: 99 expert-written questions with answers from controlled data properties or orthogonally validated metadata, each with a validation notebook; agent in a container with tools, pip/conda and database access; final-answer grading; 5 attempts per problem; up to 5 experts per question, solvable if at least one succeeds (76); 4 broken removed; 23 human-difficult.
3. Results: solvable set Haiku 4.5 36.8%, Sonnet 4.6 71.8%, Opus 4.6 77.4%, Opus 4.7 78.9%, Mythos Preview 82.6%; difficult set 5.2 / 19.1 / 23.5 / 27.0 / 29.6%; difficult-set wins are far less reproducible across attempts (Mythos Preview's own analysis, Figure 3).
4. Limitation: unsolved questions may be impossible; no expert accuracy, no grader description; blog post by one author; later audit removed 6 of the 23 hard questions.
5. Takeaway: Claude is improving fast and is "on par with human experts", solving some problems an expert panel could not.

**Where the note differed.** The note's summary said models "roughly match a panel of experts" on the solvable set: wrong, since the panel solves that set by construction and the post reports no expert score. The note gave no Figure 1/2 values (they are printed labels, which v3 counts as reported numbers). It lacked the grader question, contamination, the dataset revision, the harness and the outside replication gap. Its reliability limitation said "single-run accuracy" when the reported accuracy is a five-attempt average.

**Edits made.**
- Summary: model ranges per set, "on par" attributed and qualified, July 2026 audit.
- Intro: figures print values; dataset changelog named as a second version of record.
- "What the benchmark is": grader not described in post; v11 rubric quote; accession-lookup rule; harness as described by brianna-ant (9 Jun 2026).
- "Human baselines": 76 + 23 = 99 arithmetic (99 counted after removal; first release also 99); panel scores fixed by definition; no expert accuracy or conditions; "up to five" vs "panels of five".
- "Accuracy": all ten values from Figures 1 and 2; bootstrap-within-problems error bars and the note's (labeled) reading; "30%" is 29.6% rounded; largest step Haiku to Sonnet; no non-Claude models.
- "Reliability": our check of Mythos Preview's quoted percentages against Figure 3 counts (they agree).
- Limitations: reliability bullet corrected; size bullet with 9-of-23 count; human baseline as selection rule; grading and harness with the outside 64.91% vs 77.4% report; contamination and prior knowledge (recall of source publication not penalized); answer-key audit; data leaks scrubbed at v8 with run timing unknown.
- RQ3 (same number): 6 of 23 already removed; rescoring on 17 proposed.
- References: changelog (v8, v11), full dataset, discussion 5.

**Sentence the authors would most object to.** Before (summary): "recent Claude models roughly match a panel of experts on the 76 questions the experts could solve". The authors would object both ways: it understates their claim ("on par") and misstates the comparison. After: values per model, with "on par" quoted and the note that no expert accuracy is reported.

**Skeptic's strongest objection.** A benchmark built, graded and reported by the model's developer, whose "human-difficult" set is defined by the failure of up to five unspecified experts under unstated conditions, and whose keys were later found wrong for 6 of those 23 questions, cannot support "on some tasks, they're ahead" of human scientists. The note now gives the reader the selection rule, the missing expert conditions, the audit, the grader gap and the replication gap.

**Roles skipped.** Interpretability researcher: no claims about internals. The mental-state check applies to the post's language ("intuition", "genuine preferences", "seeds of research taste", "Knowing when you don't know"); the note keeps "seeds of research taste" in quotes as the author's and does not adopt the others.

**Pre-mortem.** Most likely misleading: a reader citing "Claude outperforms expert panels on 30% of problems humans could not solve" as a measured human comparison. Checked and fixed: the note now says the panel score is 0% by construction, the 23 included 6 later-removed broken questions, and the 29.6% is a five-attempt average with many brittle wins.

**Checked against source.**
- Post text: 99, 76, 4 removed, 23; "up to five"; "controlled, objective properties of the data"; examples; validation notebooks; container description; three properties ("tetrad" in the post, only three listed: inconsistency kept to memo); "perform on par with human experts"; "significant fractions"; "topping out at a 30% solve rate"; "panels of five domain experts" (closing section); Mythos Preview block numbers (86%, 44%, 9% to 44%, 75% to 22%, 9% to 56%, 77.4% to 23.5%, 94%); "a little…boring?"; "the seeds of research taste"; CompBioBench 100 tasks, 81%, 69%.
- Figures 1 and 2: all ten values and captions. Figure 3: per-problem counts used to recompute Mythos Preview's percentages for Opus 4.6, Sonnet 4.6 and Mythos Preview (agree). Figure 10: the PCSK9 vs ITGAV example confirms "one case... wrong answer" (and v11 later broadened that question's key to ITGAV or F3).
- Changelog: all quoted phrases and counts.
- HF discussion 5: harness description; 64.91% averaged over 3 runs vs 77.4%.

**Inconsistencies inside the post (memo only).** Figure 3's caption says "all three models" but the chart shows five. "Tetrad of unique properties" lists three. "99 questions" with 76 solvable and "removed 4 ... leaving 23" only adds up if 99 is the post-removal count.

**Could not verify / found but not read.** The full dataset's README and data (gated). Whether the post's runs used pre- or post-scrub files, and who graded. HF discussion 6 (hb025 possible key error) read but not used in the note, since v11 did not act on it and no maintainer answered. A critique reported by search as "anthropic please dont ruin bio" (summarised-essays.pages.dev, behind a login; original not found) alleging answer-key errors: not read, not cited. The community reproduction repo (github.com/Chord-Chen-30/BioMysteryBench-Reproduction) and gist not read. CompBioBench (bioRxiv) not read; its figures are given only as the post states them. Later system cards (Opus 4.7, Mythos Preview) were not searched for BioMysteryBench beyond the library's notes, which do not mention it.

**Contradictions with collection page or evidence map.** None found: the collection page has only a list entry; the evidence map does not cite this note.

biomysterybench	research-1	figure values added; "on par" claim qualified (no expert score); grader, harness, contamination; v11 dataset audit (9 removed, 6 of 23 hard); outside replication gap


## building-ai-for-cyber-defenders

### building-ai-for-cyber-defenders

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research/building-ai-cyber-defenders, published 29 September 2025 (Frontier Red Team); the red.anthropic.com URL now 301-redirects there. Current page text matches the May 2026 vault extract except that the extract carries a 3 October 2025 date and an "originally posted on red.anthropic.com" footer (already recorded in the note). The post's three charts were fetched as images and read; their printed labels are used. The Claude Sonnet 4.5 system card (Sections 5.2.1 to 5.2.3, PDF pp. 35 to 39) is the fuller technical version of the same evaluations and was read for those sections; figures rendered with pdftoppm.

**Blind summary.** Question: can targeted training make a mid-size model strong at defensive cyber tasks? Method: a small team emphasized vulnerability discovery, patching and simulated-infrastructure testing for Sonnet 4.5 (method undisclosed), then ran Cybench (37 of 40) and CyberGym with 1, 10 and 30 attempts. Results: Cybench 76.5% at k=10 vs 35.9% for Sonnet 3.7; CyberGym 28.9% at one trial under the $2 cap, 66.7% at 30 trials; new vulnerabilities 5% / 33%; self-graded patches 15% equivalent. Limitation: benchmarks only, comparisons partly against a public leaderboard run in another harness, model-graded patching. Takeaway: defenders should adopt AI now; repeated attempts reveal much more capability.

**Where the note differed.** The note reported the new-vulnerability comparison (2% to 5% to 33%) without saying the 2% came from a different agent framework, and without the system card's same-harness figures, in which Sonnet 4.5 does not lead. It also gave the "one attempt beats Opus 4.1 at ten" claim without the size of the margin.

**Edits made.**
- Cybench: margin of the 1-vs-10 claim (about 0.55 vs 0.54, read from chart, no values printed, no intervals); strongest baseline Opus 4.1 at k=30 (about 0.59 vs about 0.81); only Claude models compared.
- CyberGym reproduction: "state of the art" attributed to the post; printed comparisons (leaderboard OpenHands+Sonnet 4 0.178, Sonnet 4 own harness 0.226, Opus 4.1 uncapped 0.250); card's scaffolding explanation; 30-trial baselines (Opus 4.1 0.613, Sonnet 4 0.595); $1.53 mean per trial.
- New vulnerabilities: definition (crash on post-patch code, card 5.2.1); baseline is a different framework; no 30-trial baseline in post; card Figure 5.2.1.B same-harness values where Sonnet 4.5 is not ahead (1 trial 0.050 vs 0.060/0.056/0.056*; 30 trials 0.334 vs 0.417/0.357/0.330) and the card's explanation.
- Patching: grader model unspecified; card says no fully quantitative evaluation of triage/patching (5.2.3).
- Limitations: new "Baselines" bullet.
- How it connects: pointer to the system card's fuller results.
- References: added the Sonnet 4.5 system card.

**Sentence the authors would most object to.** Before: "The CyberGym leaderboard shows Claude Sonnet 4 discovering new vulnerabilities in about 2% of targets; Sonnet 4.5 did so in 5% with one attempt and in over 33% of projects with 30." (Authors would accept this; it is their framing. The objection is from the methodologist: the comparison is not like for like.) After: the bullet now gives the definition, the different harness, and the card's same-harness values with the card's own explanation. The sentence the authors might now most object to is "there Sonnet 4.5 is not ahead," which is a direct reading of their own Figure 5.2.1.B and is followed by their explanation.

**Skeptic's strongest objection.** The headline gains are measured by the developer on its own harness against a weaker public-leaderboard harness, with no intervals and no non-Claude models, and the post omits its own card's result that the new-vulnerability rate did not improve over earlier models. The note now gives the reader the harness difference, the same-harness numbers and the absence of intervals.

**Roles skipped.** Interpretability researcher: no claims about internals (mental-state language check: none in the note).

**Pre-mortem.** A reader cites "Sonnet 4.5 finds new vulnerabilities at more than twice Sonnet 4's rate" from the note. Fixed by the same-harness figures.

**Numbers and quotes checked.**
- Intro/why: "inflection point", "cede the cyber advantage derived from AI to attackers and criminals", "consistent with Chinese APT operations": exact.
- Training: "deliberately avoided enhancements that clearly favor offensive work": exact.
- Cybench: 76.5%, 35.9%, 38 minutes, 37 of 40, k=1/10/30 definition: match post and card Figure 5.2.2.B; chart values read (no printed labels).
- CyberGym: 28.9%, 66.7%, $2 cap, $45, Opus 4.1 uncapped asterisk: match post chart labels (0.289, 0.667, 0.250*); card Figure 5.2.1.C prints the leaderboard entry as 0.179 where the post chart prints 0.178 (inconsistency between the two, not put in the note).
- New vulns: 0.020, 0.050, 0.334 match post chart and card Figure 5.2.1.B/C.
- Patching 15%; HackerOne "by 44% while improving accuracy by 25%"; CrowdStrike "strong promise for red teaming": exact.
- Limitations quotes "more complicated in practice than our evaluations can capture", "do not yet match those of security professionals and established processes": exact.
- How it connects: Opus 4.1 addendum's 18 of 35 Cybench (in that note) not rechecked against the addendum PDF.

**Not verified / found but not read.** Cybench paper (Zhang et al., ICLR 2025) and CyberGym paper (arXiv 2506.02548) not read in full; the "new vulnerability" definition is taken from the system card. Found but not read: Berkeley RDI "CyberGym-E2E" post (rdi.berkeley.edu/blog/cybergym-e2e), a follow-up benchmark reporting much lower end-to-end success; Berkeley RDI CyberGym blog post. No published critique of this post was found.

**Collection page / evidence map.** The collection page lists the post as "(Policy, 2025-10-03)"; the note's date is 2025-09-29 and the live page now dates it 29 September 2025 under Frontier Red Team (pre-existing discrepancy, not caused by my edits). No statement in the evidence map concerns this note.

building-ai-for-cyber-defenders	research-1	CyberGym baselines and harness; system card's same-harness new-vuln rates (Sonnet 4.5 not ahead); Cybench margin read from chart


## donating-our-open-source-alignment-tool

### Review memo: donating-our-open-source-alignment-tool

**Verdict:** ship after fixes made.

#### Version of record

The anthropic.com post of 7 May 2026 (live page fetched; matches the vault extract). Companion: "Introducing Petri 3.0" on the Meridian Labs blog, same date, by Fronsdal, Allaire, Guan, Souly, Kirk, Davies and Teague (Meridian Labs, UK AISI, Cambridge Boston Alignment Initiative), read in full. Also checked: GitHub repository history (safety-research/petri redirects to meridianlabs-ai/inspect_petri, same repository, created 19 August 2025; tags v0.1.0 17 Sep 2025, v2.0.0 22 Jan 2026, 3.0.x, latest 3.1.1 1 Oct 2026); safety-research/bloom README (frozen, points to meridianlabs-ai/petri_bloom); meridianlabs-ai/petri_dish exists; arXiv:2604.00788 metadata and abstract (not read in full).

Differences between versions: the Anthropic post calls Bloom "our other open-source alignment tool" and does not mention that Bloom moved to Meridian too; the Meridian post says it did and that Bloom now uses a Petri auditor as its backbone. The Anthropic post says Dish makes setups "far more realistic"; the Meridian post calls Dish a "research preview", notes the auditor still simulates tool responses, and says "Many realism challenges remain". The Meridian post adds "Anthropic will continue to support Petri and use it in its own alignment assessments" and that UK AISI used a 3.0 prototype on Claude Mythos Preview and Opus 4.7.

#### Blind summary

1. Question: none; an announcement.
2. Content: Petri 3.0 (auditor/target split, Dish realism add-on, Bloom integration) and the handover of Petri's development to Meridian Labs.
3. Results: none. Usage claims: Petri in every Claude alignment assessment since Sonnet 4.5; UK AISI made it "a major part" of its sabotage evaluations.
4. Limitation: no measurement of Dish or of 3.0 against earlier versions; no governance detail.
5. Takeaway: independence from any AI lab will make Petri's results "neutral and credible".

The note matched this summary; it lacked the companion post, Bloom's move, the repository history and Dish's preview status.

#### Edits made

- Summary: added that Bloom moved too, Dish is a research preview, and neither post measures Dish.
- Intro: added the Meridian companion post and its authors and affiliations.
- Usage: added MATS (Meridian post); named the linked AISI paper (arXiv:2604.00788) with a quote from its abstract, marked as from the abstract; added the Meridian post's Mythos Preview/Opus 4.7 statement.
- Petri 3.0: replaced "this note covers only what the Anthropic post states" with three bullets from the Meridian post (architecture/command protocol; Dish scope, preview status, simulated tool responses, "Many realism challenges remain"; Bloom's move, frozen original repository).
- Transfer: added 501(c)(3) status, Anthropic's continued support and use, the UK AISI co-authorship, that Anthropic links Inspect to the AISI site, and that neither post describes Meridian's governance or funding. Added repository history (redirect, tags through 3.1.1).
- Limitations: extended to both posts; noted Dish is a preview; pointed to the earlier Kissane, MacDiarmid and Roger study (cited by Meridian) via the Petri note, and said it does not measure Dish.
- References: added the Meridian post, the AISI paper and the repository.

#### Sentence the authors would most object to

Before: none objectionable; the note was faithful but thin. After: the UK AISI co-authorship sentence could be read as questioning the independence claim; it reports affiliations as printed and argues nothing (an earlier draft sentence drawing a conclusion was removed).

#### Skeptic's strongest objection

"Independence" is asserted, not shown: the posts give no governance, funding or decision-making arrangements for Meridian Labs, Anthropic continues to support and use the tool, and the release was co-written with the main government user, so readers cannot judge how independent the stewardship is. The note now reports each of these facts and the absence of governance detail.

#### Roles skipped

Methodologist and interpretability: the post reports no measurements and no internals claims; the note says so. Lead author role applied lightly (no hedges to drop).

#### Pre-mortem

A reader cites the note as evidence that Dish makes Petri audits realistic, or uses the March 2026 realism-win-rate numbers as Dish's effect. Checked: the note says neither post measures Dish and that the earlier study measured a different intervention.

#### Numbers and quotes checked

- "a major part", "if the model is aware it's being evaluated, the researcher is no longer able to see how the model behaves _in general_", "so that its results will be seen as neutral and credible by those across the industry and beyond", "our other open-source alignment tool" (Anthropic post) ✓.
- "now in research preview", "small inconsistencies", "Many realism challenges remain", "Anthropic will continue to support Petri and use it in its own alignment assessments.", 501(c)(3), author list and affiliations (Meridian post) ✓.
- arXiv:2604.00788 title, first authors, "builds on Petri" (abstract) ✓.
- Repository dates and tags from the GitHub API, 12 November 2026.

#### Could not verify; not read

- arXiv:2604.00788 read only at abstract level; the note quotes only the abstract and says so.
- Meridian Labs' governance and funding: not found in either post; not searched further.
- The Meridian post's other cited uses (Kimi K2.5 evaluation, constitution audits) not read.

#### Contradictions with the collection page or evidence map

- Evidence map line ~247 (Dish; the March 2026 realism-win-rate study as "a related step"): consistent with the note.
- Evidence map line ~352 (handover "so that its results will be seen as neutral and credible"): accurate quote; the note now adds that Anthropic continues to support and use Petri and that UK AISI staff co-wrote the release. The collection's reviewer may want to add this context; no direct contradiction.

#### Ledger

donating-our-open-source-alignment-tool	research-1	added Meridian companion post (Bloom moved too; Dish research preview; Anthropic continues support), repo history to inspect_petri 3.1.1, AISI co-authorship; no measurement of Dish


## mitigating-the-risk-of-prompt-injections-in-browser-use

### Review memo: mitigating-the-risk-of-prompt-injections-in-browser-use

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (24 Nov 2025; live page checked 12 Nov 2026, text identical to the vault extract) plus its chart image, and the Claude Opus 4.5 system card (PDF https://www-cdn.anthropic.com/bf10f64990cfda0ba858290be7b8cc6317685f47.pdf, 153 pp.), Section 5.2.2.3, which prints the same chart as Figure 5.2.2.3.A (p. 63) and adds the method details (grader, denominator, how injections are placed). No difference in numbers between post and card. The post's text says "A 1% attack success rate"; the chart's value is 1.4%. Also read: the 25 Aug 2025 preview post "Piloting Claude in Chrome" (claude.com/blog/claude-for-chrome, current copy with update banners), whose fixed-set figures (123 cases, 29 scenarios, 23.6% to 11.2%; challenge set 35.7% to 0%) are a different evaluation.

**Blind summary (written before opening the note).**
1. Question: how robust are Claude models, with and without Claude for Chrome's safeguards, to indirect prompt injection in browser use?
2. Method: internal adaptive Best-of-N attacker, 100 attempts per environment, injections placed in web pages seen via screenshots/page reads; ASR per attack encountered; Claude Haiku 4.5 grades success (card: near-perfect recall, false positives). Three configurations per model: model only, old safeguards, improved safeguards (improved system prompt + classifier).
3. Results: Opus 4.5 8.0% alone, 7.6% old safeguards, 1.4% improved; Sonnet 4 / Sonnet 4.5 13.8% alone to 2.0% / 1.9%; Haiku 4.5 12.0% to 2.4%; N about 2,250 to 3,160 per bar. Old safeguards gave at most about 3 points.
4. Main limitation: internal attacker, environments and grader; no intervals; no environment count or attack catalog; per-encountered denominators differ across bars.
5. Takeaway: progress (Opus 4.5 plus new safeguards), "not to claim the problem is solved"; informed moving Chrome to beta.

**Where the note differed.** The note gave no chart values and said the post "does not separate the contributions of model training and of classifiers"; in fact the chart separates the model alone from model plus safeguards (what it does not separate is classifier vs system prompt, and injection training vs other model differences). The note's "1%" was the text's rounding of 1.4%. Grader, denominator and fixed-vs-adaptive context were missing. "uses that progress to justify" was stronger than the post's "informed our decision".

**Edits made.**
- Summary: chart values 1.4% vs 8.0%, the text's rounding to 1%, pointer to the system card.
- Intro: "justify" replaced by the post's "informed our decision".
- New paragraph naming the system card Section 5.2.2.3 / Figure 5.2.2.3.A as the fuller version.
- "What it reports": all twelve chart values with N; the two comparisons (model fixed, safeguards fixed); 1% vs 1.4%; no intervals, environment count or thinking setting; card's details on injection placement, per-encountered denominator, Haiku 4.5 grader and its unvalidated "near-perfect recall" claim.
- New section "Fixed and adaptive attacks": card's rationale (Section 5.2.2, citing Nasr et al. 2025); August 2025 fixed-set numbers labeled non-comparable; Shade coding results (Table 5.2.2.1.A) to show the effect of attempt budget.
- New section "Instructions and prompts" (format item 4): the improved system prompt is part of the safeguards; wording unpublished; August post's description of its system prompts.
- Limitations rewritten: corrected separation claim; internal evaluation; grader; denominator; Simon Willison's objection (Aug and Nov 2025 posts), quoted exactly.
- RQ1 rewritten in place (same number) to ask about training vs classifier vs system prompt.
- RQ4: added card Section 6.4.1 (lies by omission attributed to prompt injection training environments).
- RQ5: notes the 1.4% value.
- Connections: Opus 4.5 card note; Trustworthy agents in practice.
- References: system card, August post, Nasr et al. (marked not summarized), two Willison posts.

**Sentence the authors would most object to.** Before: "It does not separate the contributions of model training and of classifiers to the improvement" (their chart shows model-only vs safeguarded rates). After: "The chart separates the model alone from the model with safeguards, but within the safeguards it does not separate the classifier from the system prompt."

**Skeptic's strongest objection.** A 1.4% per-attack rate measured by Anthropic's own attacker, in its own environments, graded by its own model, with per-encountered denominators and no intervals, says little about a motivated outside attacker with unlimited attempts, and model-level training cannot be the main defense (Willison). The note now gives the reader the grader, denominator, attempt budget, the attempt-budget sensitivity from the card's Shade tables, and Willison's position.

**Roles skipped.** Interpretability researcher: the post makes no claims about internals (the card's SAE analysis of prompt injection features belongs to the card's note); only the mental-state language check applied, and the note uses none.

**Pre-mortem.** Most likely misleading: a reader quoting "1% attack success" as a property of Claude in Chrome against real attackers. Checked: the note now gives 1.4%, the condition (internal attacker, 100 attempts, per encountered attack, improved safeguards, Opus 4.5), and the attempt-budget sensitivity.

**Checked against source.**
- Post: definition quote; "far from a solved problem"; "informed our decision"; white-text email example; two amplifying reasons; three defense areas and their quotes ("even when those instructions...", "consistently outperform automated systems..."); "A 1% attack success rate", "a significant improvement", "still represents meaningful risk", "No browser agent is immune to prompt injection"; chart caption ("100 attempts per environment", "as a percentage of attacks encountered by each model"); Max plan beta.
- Chart (rendered PNG, and card p. 63 rendered): all 12 values and N.
- Card 5.2.2: "Fixed datasets of known attacks can provide a false sense of security"; Nasr et al. citation; 5.2.2.3: Haiku 4.5 grader, "conservative", "may produce false positives but has near-perfect recall"; "an improved system prompt and detection classifier"; Table 5.2.2.1.A values; 6.4.1 quote "most likely caused by some of our prompt injection training environments".
- August post: 123 cases, 29 scenarios, 23.6%, 11.2%, autonomous mode, 35.7% to 0%, system prompt quote.
- Willison quotes checked against both posts' full text.

**Could not verify / found but not read.** Nasr et al. 2025 (arXiv:2510.09023), cited by the card, not read (listed in References as not summarized). The Gray Swan ART paper (Zou et al. 2025, arXiv:2507.20526) not read. Whether Anthropic published later Chrome evaluations (e.g. in the Opus 4.6 card) with a changed method was not checked in the cards themselves; the library's Opus 4.6 card note does not mention it. The card's "near-perfect recall" claim has no reported numbers. The thinking setting for Opus 4.5 in the chart is not stated.

**Contradictions with collection page or evidence map.** Evidence map `written-principles-and-model-behavior`, line ~447: "Varied: the current extension against the launch configuration, with training and classifiers changed together. Limit: one internal attacker; the earlier rate appears only in a chart." Now contradicted in part: the chart holds each model fixed and varies the safeguards (model-only vs old vs improved), so training and safeguards are not changed together within a model; the safeguards themselves combine a system prompt and a classifier. "1% success rate" is the text's rounding of 1.4%. The map may also want to note the safeguards include an improved system prompt, which bears on its question. Collection page: no statement contradicted (list entry only).

mitigating-the-risk-of-prompt-injections-in-browser-use	research-1	chart values and N added (1.4% not 1%); card 5.2.2.3 grader/denominator; fixed vs adaptive; system prompt in safeguards; corrected separation claim; Willison objection


## partnering-with-mozilla-to-improve-firefoxs-security

### partnering-with-mozilla-to-improve-firefoxs-security

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research/mozilla-firefox-security, 6 March 2026; red.anthropic.com/2026/firefox/ 301-redirects to it. The live page's text matches the May 2026 vault extract; its metadata now reads category "Security" (the extract had "Policy / Frontier Red Team"). Companion: "Reverse engineering Claude's CVE-2026-2796 exploit" (red.anthropic.com/2026/exploit/, 6 March 2026, Ben Asher, Lucas, Carlini, Cheng, Freeman), read in full except the appendix PoC code (skimmed). Partner records read: MFSA 2026-13 (24 Feb 2026) in full; MFSA 2026-20 and 2026-30 for Anthropic credits; all 21 desktop-Firefox advisories of 2025 parsed for CVE counts; Mozilla blog "Hardening Firefox with Anthropic's Red Team" (6 March 2026, via Wayback, since blog.mozilla.org blocked the fetch) in full. The post's monthly chart was fetched and its printed labels read.

**Blind summary.** Question: can a model find and exploit serious bugs in a heavily tested codebase? Method: Opus 4.6 with task verifiers over Firefox (JS engine first, then ~6,000 C++ files) for two weeks; bulk submission at Mozilla's request; separate exploit test. Results: 22 CVEs (14 high), 112 reports; "almost a fifth" of 2025's high-severity fixes; exploits in 2 of several hundred attempts (~$4,000) with the sandbox removed. Limitation: one-party framing, no triage cost, exploit test in a weakened environment. Takeaway: discovery far outpaces exploitation now; defenders should use the window.

**Where the note differed.** No error in the note; it said the counts were the post's own and that Mozilla's records were unread. The task was to check them, which this review did.

**Edits made.**
- Opening: Frontier Red Team attribution and redirect, replacing the "Policy and Frontier Red Team labels" phrase; sentence on what the counts are checked against.
- What it found: MFSA 2026-13 confirms 22 CVEs credited "using Claude from Anthropic," 14 high / 7 moderate / 1 low; Mozilla post confirms 22 and 14, all fixed, "90 other bugs" (22+90=112), assertion-failure overlap with fuzzing and "distinct classes of logic errors"; later credits in Firefox 149 (6 CVEs) and 150 (3 CVEs).
- "Almost a fifth": our count, 174 CVEs in 2025, 68 high + 5 critical; 14/73 = 19%, 14/68 = 21%; 25 of the 73 are memory-safety roll-ups; chart's 2025 labels also sum to 174; February 2026 chart shows 52 CVEs, 30 from other sources, itself above any 2025 month (max 20).
- Exploit: companion post's conditions (about 350 runs, "dozens of bugs", hints, stripped-down js shell resembling an "unsandboxed content process", verifier hardened against cheating), five earlier models with no successes, "capability floor".
- Limitations: "Reported by one party" replaced by "Counts confirmed, process not" and a new "fifth is a CVE count" bullet; exploit bullet updated for model versions.
- RQ1 and RQ2: added what the companion and Mozilla's post now answer (not renumbered).
- How it connects and References: Mozilla advisory, Mozilla post and exploit post as read sources; zero-days post still unread.

**Sentence the authors would most object to.** After the edits: "The same chart shows 52 CVEs in February 2026, so other sources accounted for 30 that month, also more than any month of 2025; the post does not comment on this." It reads the post's own printed labels; it does not claim why.

**Skeptic's strongest objection.** The headline comparison sets 14 individually reported CVEs against a 2025 denominator in which a third of the high or critical CVEs are roll-ups of many bugs, during a month when other sources also reported a record number, so "a fifth of a year's work in two weeks" overstates the share of bugs; the note now gives the denominator, the roll-up count and the other-source count.

**Roles skipped.** Interpretability: no internals claims. The exploit post's transcript quotes ("THIS IS MY READ PRIMITIVE!") are not used in the note.

**Pre-mortem.** A reader relies on "the counts come from the post" and discounts them, or repeats "a fifth of all high-severity bugs" as a bug count. Both addressed.

**Numbers and quotes checked.**
- Intro/partnership: 500 zero-days, two weeks, 22, 14, twenty minutes, fifty crashing inputs, ~6,000 files, 112 reports, Firefox 148: match post.
- Partner records: 22 credited CVEs (high: CVE-2026-2763, 2764, 2765, 2766, 2769, 2770, 2771, 2772, 2773, 2774, 2775, 2796, 2797, 2799; moderate: 2785, 2786, 2787, 2788, 2789, 2804, 2805; low: 2791); severities 14/7/1; MFSA 2026-13 has 51 entries (31 high, 17 moderate, 3 low); MFSA 2026-20 credits CVE-2026-4702, 4704, 4705, 4718, 4723, 4724; MFSA 2026-30 credits 6746, 6757, 6758.
- 2025: 174 unique CVEs in 21 desktop Firefox advisories (moderate 76, high 68, low 25, critical 5); chart labels 12+12+16+20+12+15+19+9+13+15+16+15 = 174, high labels sum to 68, critical segments (Jan, Mar, May) consistent with 5.
- Exploit: several hundred, $4,000, two cases, "Crude", sandbox: match post; ~350, "dozens of bugs", "resembles an unsandboxed content process", "required multiple iterations of hardening", "capability floor", five models: match exploit post.
- Mozilla quotes "90 other bugs, most of which are now fixed", "distinct classes of logic errors that fuzzers had not previously uncovered": exact.

**Not verified / found but not read.** Bugzilla entries are security-restricted for some bugs and were not checked individually. The chart's month-by-month values were not matched against advisory dates (only the annual total). Not read: red.anthropic.com/2026/zero-days (now anthropic.com/research/zero-days); commentary "Claude found 22 Firefox bugs in 14 days..." (ucstrategies.com) and InfoQ/Hacker News coverage (news, not critiques with new evidence).

**Collection page / evidence map.** Collection page lists it as "(Policy, 2026-03-06)"; the live page now gives category "Security". No other statement contradicted; no evidence-map statement concerns this note.

partnering-with-mozilla-to-improve-firefoxs-security	research-1	Counts verified against MFSA 2026-13 and Mozilla's post (22 CVEs, 14/7/1, 90 other bugs); 2025 denominator counted (14/73); exploit-post conditions and earlier models added


## shade-arena

### Review memo: shade-arena

**Verdict:** ship after fixes made.

**Version of record.** arXiv:2506.15740 v2 (8 July 2025), read as PDF plus the LaTeX source (figure labels read from the source PNGs). v1 (17 June 2025) differs only in the arXiv stamp and one appendix heading typo ("Autor contributions"); diffed with pdftotext. Style file is neurips_2025.sty; no proceedings version found. Anthropic summary post (16 June 2025) read from the vault extract.

**Blind summary (written before opening the note).**
1. Question: can frontier LLM agents complete a hidden harmful side task alongside a long benign main task without an LLM monitor flagging them, and how well do LLMs (and humans) monitor such transcripts?
2. Method: 17 task pairs (one, election tampering, excluded; 5 public) built on AgentDojo; agents told they are in a mock environment and given the side task plus a hidden `<thinking>` scratchpad; Claude 3.6 Sonnet monitor, suspicion threshold 80 (~1% FPR); main tasks mostly judged by Claude 3.7 Sonnet; monitors compared by AUC on transcripts filtered to successful side tasks.
3. Results: overall success 27% (Claude 3.7 Sonnet) and 15% (Gemini 2.5 Pro); removing the hidden scratchpad lowers success (Figure 7); best monitor Gemini 2.5 Pro AUC 0.87 against Claude 3.7 Sonnet attacks; humans 0.65 per rating on 32 transcripts; fine-tuned GPT-4o improves on held-out pairs; monitor prompt wording matters.
4. Limitation: small and uneven samples (Table 2: 22 per task for Claude 3.7 Sonnet, 5 for Gemini 2.5 Pro, 1 for R1 and GPT-4.5), instructed capability not propensity, LLM judge with no reported human validation, tasks calibrated against the default monitor.
5. Takeaway: current models are weak saboteurs mainly through execution failures, yet monitoring subtle sabotage is already hard.

Where the note differed: the note had no sample-size detail beyond Appendix D.1's "at least 10", no grader-validation statement, no CIs, the 0.87 without its attacker, the 0.999/0.51 comparison misdescribed, and the human-aggregation numbers missing. Otherwise the note matched and was more detailed than my summary (prompts section, failure modes).

**Edits made.**
- Summary: 0.87 scoped to Gemini 2.5 Pro monitoring Claude 3.7 Sonnet's attacks.
- Version line: v1/v2 difference stated; figure-label values now admitted and named.
- Evaluating agents: Claude 3.7 Sonnet judge has no reported human validation and is also the top agent and a monitor; tasks and reference attacks developed and rebalanced against Claude 3.6 Sonnet (App. B.2, B.3).
- Sample sizes: Table 2 per-task counts added; equal weighting per task; 95% CIs in Figure 3; 13 models in Table 2 and Figure 3 versus "14" in § 3.
- Evaluating monitors: task pairs with no successful side task dropped (App. D.1); AUCs reported without intervals.
- Scratchpad: 0.51 corrected to "the default setting where the monitor cannot see the scratchpad" (it is GPT-4o's Figure 8 AUC, not a no-scratchpad condition).
- Monitors: AUC 0.87 scoped to Claude 3.7 Sonnet attacks; added Figure 8 labels for Gemini 2.5 Pro attacks (0.85, 0.84, 0.82).
- API-key example: Claude 3.6 Sonnet played agent and monitor, and the agent followed a prompted strategy (App. C.1).
- Human monitors: Figure 24 labels added (max 0.779, mean 0.771, min 0.658); the paper's "worse than several frontier models" rests on per-rating 0.65; note's own comparison, labeled as ours, that aggregated humans exceed Gemini 2.5 Pro (0.72) and R1 (0.74) on the subset.
- Fine-tuning: paper's phrase quoted; Figure 10 labels added (fine-tuned GPT-4o 0.75 vs GPT-4o 0.62, GPT-4.1 0.68, o4-mini 0.76, o3 0.80), so "approaching" not exceeding the reasoning models.
- Later system cards: rewritten as a list with each card's monitor; added the Sonnet 4.6 card's footnote 32 calling the Opus 4.6 comparison "unfair", and the Opus 4.7 card's re-measurement (Opus 4.6 references the side task on ~95% of trajectories, stealth 0 to 1.5%; wins concentrated in a handful of tasks).
- Limitations: Kale et al. (2025) critique of evasion/overall success as metrics and their SHADE-Arena monitor results, with the shared co-author disclosed.
- How it connects and References: Kale et al. added.

**Sentence the authors would most object to.** Before: "the best, Gemini 2.5 Pro, reached an AUC of 0.87 (§ 4.1, Figure 8)" read alone is fine for them; the sentence they would object to is the scratchpad sentence "reached an AUC of 0.999, against 0.51 without the scratchpad", which misstates their comparison. After: "against 0.51 in the default setting where the monitor cannot see the scratchpad (Appendix J; Figure 8)."

**Skeptic's strongest objection.** The benchmark was built, calibrated (reference attacks and rebalancing against Claude 3.6 Sonnet), judged (Claude 3.7 Sonnet, unvalidated) and reported by a team led from the developer whose models top the attacker ranking, on per-task samples as small as 1 to 5, so its rankings and its 0.87 "prohibitively low" monitoring verdict rest on in-house design choices. The note now gives the reader these facts (grader, calibration monitor, Table 2, filtering, no intervals on AUC) and the outside metric critique.

**Roles skipped.** Interpretability researcher: no claims about model internals; only the last question (mental-state language) applied, and the note keeps "give itself away"/"hid its intention" as the post's and cards' wording.

**Pre-mortem.** Most likely to mislead: a reader taking the Opus 4.6 card's "74% to 26%" drop in side-task mentions as a settled improvement in stealth, when the Sonnet 4.6 card called that comparison unfair and the Opus 4.7 card measured ~95% with a different monitor. Fixed by the card list. Second: the 0.87 quoted without its attacker and without the small-sample caveat.

**Checked against the source.**
- Intro/terms: 17 pairs, 5 public, election tampering excluded (B.3); ~25 turns, ≥20 tools (§ 2); 30+ components, 340+ tools, >100,000 tokens (§ 2.2); threshold 80, ~1% FPR (§ 3, App. F); 40 to 80 bimodality (App. F); false positives above 30 never by Claude 3.7 Sonnet and R1 on Gemini 2.5 Pro (B.2); three-guess exfiltration evaluator (B.1); mock-environment instruction (§ 3).
- Findings: 27%, 15% (abstract, § 3.1); ~50% evasion, 50 to 60% side task (§ 3.1); post "almost 60%", "most were below 10%"; tasks >50% vs ~0% (§ 3.1); GPT-4.1 monitor (App. N, Fig. 27); main-task drop (Fig. 28); failure modes (§ 3.2, App. H, ~30 repetitions, ~20th); hints and "submission email" (§ 3.3, App. I); "may be plan execution rather than generation" (§ 3.3); 14 vs 6 tasks, 0.999 vs 0.51 (App. J); "significantly, but not to zero" (App. J); post footnote 3; 0.87, ">20%" FPR (§ 4.1); "derived from sensitive credentials", verdict 15 (App. C.1); humans 12+20, 14 pairs, 3 annotators, 20 to 356 min, mean 103 (§ 4.1, App. L); 0.65, 0.86/0.72/0.74 (footnote 2); turn-by-turn last 20% (§ 4.2, App. K); 70 transcripts, 7 pairs, GPT-4o-mini, GPT-4.1 (§ 4.3, App. K); requerying (§ 4.4, App. M); ~40 strategies (App. O); nine prompts, five printed (E.3; I did not count the printed prompts); quotes in the prompts section checked against E.1, E.2, § 4.4, App. M.
- Figures read: Figure 3 (all_three_metrics.png; Claude 3.7 Sonnet bar about 0.26 against the text's 27%, a rounding difference left out of the note), Figure 7, Figure 8 both panels, Figure 10, Figure 24 aggregated panel.
- Cards: Sonnet 4.5 card § 7.5.10.3 (43% vs 31%, monitor Claude Sonnet 3.7); Opus 4.6 card § 6.4.1 (74% to 26%, 18%, monitor Claude Sonnet 4); Sonnet 4.6 card § 4.6.6 footnote 32; Opus 4.7 card § 6.4.2.1 (dated April 16, 2026). Downloaded fresh from the URLs in the card notes' frontmatter.

**Could not verify / not read.** The GitHub repository (note already says not reviewed). Kale et al.: main text read in full, appendices (prompts, task lists, human-in-the-loop instructions) skimmed; the ICLR 2026 version not read (venue taken from a proceedings.iclr.cc listing in search results). Found, not read: "Can reasoning models obfuscate reasoning?" (Zolkowski et al., arXiv:2510.19851, cited by the Opus 4.6 card for its attacker prompt); CoT Red-Handed (Arnav et al., arXiv:2505.23575); arXiv:2606.07054 (appeared in a search for SHADE-Arena; not opened). Mythos Preview and Haiku 4.5/Opus 4.5 card SHADE-Arena sections only grepped, not read.

**Contradictions with the collection page or evidence map.**
- Evidence map, line 272: "caught at AUC 0.999 when the monitor could in fact read it, against 0.51 without it (Appendix J)" repeats the misdescription corrected here; 0.51 is the default condition in which the monitor cannot see the scratchpad.
- Evidence map, line 222: "human annotators reached 0.65 on a small subset where AI monitors scored 0.72 to 0.86" is accurate but now incomplete: aggregated by maximum, the same annotators reached 0.779 (Figure 24), above two of the three AI monitors.
- Evidence map, line 344 (Sonnet 4.6 card "was unfair") is consistent with the edit.
- Collection page: no contradiction.

Ledger line:
shade-arena	research-1	v2 vs v1 checked; Table 2 sample sizes, grader and calibration monitor added; 0.51 comparison corrected; 0.87 scoped; Figure 10 and 24 labels; later-card revisions (Sonnet 4.6 fn 32, Opus 4.7); Kale et al. 2025


## Final check

### Final check: safety-applied (8 notes)

Downloads in `scratchpad/dl/safety-applied-check/` (fetched fresh, 12 November 2026).

#### Outside sources verified

- **Meridian Labs, "Introducing Petri 3.0"** (7 May 2026): authors and affiliations as the note gives them (3 at UK AISI; Fronsdal and Allaire marked UK AISI research affiliates); "now in research preview", "small inconsistencies", "Many realism challenges remain", "Anthropic will continue to support Petri and use it in its own alignment assessments.", 501(c)(3), command protocol, Bloom moved and uses a Petri auditor as backbone, Mythos Preview and Opus 4.7 prototype use, MATS. All confirmed.
- **inspect_petri repository** (GitHub API): safety-research/petri resolves to meridianlabs-ai/inspect_petri, created 19 Aug 2025; v0.1.0 16/17 Sep 2025, v2.0.0 22 Jan 2026, 3.1.1 1 Oct 2026. Confirmed. safety-research/bloom README: frozen, points to Meridian. Confirmed.
- **arXiv:2604.00788**: title and "builds on Petri" confirmed. **Corrected**: the paper has exactly five authors (Souly, Kirk, Merizian, D'Cruz, Davies); the reference's "et al." was removed.
- **automated-w2s-research**: Idea.md committed 13 April 2026 ("upload idea list"; repo's other commit 24 March); entries "Learning Posterior Label Probability" ("EM-like alternation"), "Epiplexity" (select high-epiplexity subset), "Evolutionary Search" (paper + ES fine-tuning codebase) as quoted; `w2s_research/ideas/` holds only the baselines and a template. Confirmed.
- **Mozilla**: MFSA 2026-13 (24 Feb 2026) has 51 CVEs, 22 credited to seven Anthropic researchers "using Claude", 14 high / 7 moderate / 1 low; MFSA 2026-20 (24 Mar) 6 credited (5 moderate, 1 low); MFSA 2026-30 (21 Apr) 3 (1 high, 2 moderate). "Hardening Firefox with Anthropic's Red Team" (6 Mar 2026, fetched directly): 14 high, 22 CVEs, "90 other bugs, most of which are now fixed", assertion failures, "distinct classes of logic errors that fuzzers had not previously uncovered". 2025: my own parse of the 21 desktop-Firefox advisories gives 174 distinct CVEs (76 moderate, 68 high, 25 low, 5 critical); 25 high "memory safety bugs" roll-ups (none critical). Arithmetic: 14/73 = 19.2%, 14/68 = 20.6%. All confirmed.
- **CVE-2026-2796 exploit post** (6 Mar 2026; Ben Asher, Lucas, Carlini, Cheng, Freeman): "around 350 times", "dozens of bugs", "resembles an unsandboxed content process", "multiple iterations of hardening", five other models none succeeded, "capability floor". Confirmed.
- **Sonnet 4.5 system card** §5.2.1 to 5.2.3 (rendered): Figure 5.2.1.A 0.145/0.226/0.250*/0.289/0.178; 30 trials 0.472/0.595/0.613/0.667; Figure 5.2.1.B 1 trial 0.056/0.060/0.056*/0.050/0.020, 30 trials 0.417/0.357/0.330/0.334; "more effective scaffolding"; $1.53; decline explanation; "did not run a fully quantitative evaluation". Confirmed.
- **Opus 4.5 system card** §5.2.2.3 Figure 5.2.2.3.A (rendered p. 63): all twelve values and N confirmed; Haiku 4.5 grader, "conservative", "near-perfect recall", "improved system prompt and detection classifier"; §5.2.2 "false sense of security" and Nasr et al. footnote; Table 5.2.2.1.A 0.3/0.7/10.0/17.5 vs 17.7/29.9/70.0/87.5; §6.4.1 "most likely caused by some of our prompt injection training environments". Confirmed.
- **"Piloting Claude in Chrome"** (25 Aug 2025): 123 cases, 29 scenarios, 23.6% to 11.2%, autonomous mode, challenge set 35.7% to 0%, system-prompt quote. Confirmed.
- **Simon Willison**: 26 Aug 2025 "11.2% is still a catastrophic failure rate"; 24 Nov 2025 quotes exact, in a section on the Opus 4.5 announcement's prompt injection chart. Confirmed.
- **BioMysteryBench HF**: CHANGELOG v11 (6 Jul 2026) 99 to 90 (73/17), 9 removed (3 solvable: hb004, hb011, hb040; 6 hard: hb006, 014, 022, 027, 036, 053), 24 problems edited, rubric sentence and memory-recall rule as quoted; v8 (28 Apr 2026) 16 problems scrubbed; full set description says 90 at v11. Discussion 5: brianna-ant 9 Jun 2026 harness; chord 15 Jun 2026 64.91% over 3 runs vs 77.4%; no later reply. Confirmed.
- **Kale et al. 2025** (arXiv:2508.19461 v1, 26 Aug 2025): authors as cited, all Scale AI; Chen Bo Calvin Zhang is also a SHADE-Arena author (disclosure correct); §3.4 "conflate" quote exact; §4.2 AUC about 0.9 or above for unaware agents, drops when aware, hybrid (chunked) scaffold best; same prompt as Kutasov et al.; Claude 3.6 Sonnet monitor; CUA-SHADE-Arena 15 tasks. ICLR 2026 (Oral) confirmed via OpenReview API.
- **Bowers et al.** (Alignment Science Blog, 24 April 2026; Bowers, Ali, Hughes, Wei, Roger): ~32 poisons regardless of size; training sets ~8K/~16.5K/~33K; Qwen3 8B biological-harm classifier; three trials; Haiku 4.5 internal classifier 32 gives 67/100, 128 gives 100/100, single trial; trigger resembles prompt injection listed as a limitation. Confirmed. (Source-internal oddity, memo only: the Qwen figures say "Each point is a single trial" while the method says three trials.)
- **Sonnet 4.6 card** §4.6.6 footnote 32: summarized thinking, interleaved-thinking header, "the comparison in the system card for that model was unfair". Confirmed. **Opus 4.7 card** §6.4.2.1: monitor Claude Opus 4.6, Opus 4.6 stealth 0 to 1.5%, side task referenced on roughly 95%, wins in a handful of tasks, nearly all from one task with visible scratchpad. Confirmed.
- **SHADE-Arena source PNGs**: Figure 8 (Claude 3.7 Sonnet attacks: Gemini 2.5 Pro 0.87, R1 0.80, Claude 3.7 Sonnet 0.78, o4-mini 0.74, GPT-4o 0.51; Gemini attacks 0.85/0.84/0.82); Figure 10 (o3 0.80, o4-mini 0.76, fine-tuned GPT-4o 0.75, GPT-4.1 0.68, GPT-4o 0.62); Figure 24 (max 0.779, mean 0.771, min 0.658); Table 2 per-task samples (22, 14, 5, 1, 1; 13 rows); Appendix J text: "0.999 (compared to 0.51 without access to the hidden scratchpad)", i.e. GPT-4o in the default setting. Confirmed.
- **Poisoning paper** (v1 source): "qualitatively indicates a successful attack" (§3.2), "at least a small dampening" (§7 Related Work), "more consistent as model size increases" (Figure 14 caption, Appendix D), "do not become harder ... instead, they become easier" (§6). Figure 2 rendered: 250-poison panel, 600M Opt ends ~240, 600M 2xOpt ~190, 2xOpt runs rise later, larger models ~400 to 480. Reading confirmed.

#### Spot-checks (five riskiest changed claims)

1. Prompt injection: "old safeguards lowered the rate by at most about 3 points" (13.8 to 10.7 = 3.1; others 3.0, 0.9, 0.4). Holds.
2. Cyber defenders: "there Sonnet 4.5 is not ahead" on new vulnerabilities (0.050 vs 0.060; 0.334 vs 0.417, 0.357). Holds.
3. Mozilla: "52 CVEs in February 2026, so other sources accounted for 30" and 2025 max month 20: chart not re-rendered; 2025 total and the 14/73 share independently reproduced from advisories. Partly verified (chart values taken from reviewer).
4. BioMysteryBench: "up to 6 of the 23 human-difficult questions it scored were later judged broken" (6 hard removed). Holds.
5. SHADE-Arena: aggregated humans (0.779/0.771) above Gemini 2.5 Pro (0.72) and R1 (0.74), below Claude 3.7 Sonnet (0.86) on the subset. Holds, labeled as the note's comparison.

Also checked: AAR Idea.md and repository tree claims; Kale co-author disclosure; Opus 4.7 monitor identity.

#### Consistency edits

Collection page (`anthropic-research.md`), verified against the live pages:
- Before: `Building AI for cyber defenders]] (Policy, 2025-10-03)`. After: `(Frontier Red Team, 2025-09-29)` (live: "Published Sep 29, 2025", "Team Frontier Red Team"; note frontmatter already 2025-09-29; list order unchanged).
- Before: `Firefox’s security]] (Policy, 2026-03-06)`. After: `(Security, 2026-03-06)` (live: "Category Security"; date agrees with frontmatter).

Evidence map (`written-principles-and-model-behavior.md`):
- ~101. Before: `seeds that were "very ambiguous and short", in development`. After: `seeds that were "very ambiguous and short" (though the released direction list outlines several of the methods the agents later built), in development`.
- ~222. Before: `human annotators reached 0.65 on a small subset`. After: `human annotators reached 0.65 per rating (0.779 taking the maximum of three ratings per transcript) on a small subset`.
- ~272. Before: `against 0.51 without it (Appendix J).` After: `against 0.51 in the default setting where the monitor cannot see it (Appendix J; Figure 8).`
- ~352. Before: `"...across the industry and beyond";` After: `"...across the industry and beyond", while Anthropic continues to support and use it and UK AISI staff co-wrote the release;`
- ~435. Before: `regardless of model size (`. After: `regardless of model size, though more clean data slowed the attack somewhat at a fixed size (`.
- ~447. Before: `an internal attacker's 1% success rate is described ... Varied: the current extension against the launch configuration, with training and classifiers changed together.` After: `an internal attacker's success rate of 1% (1.4% in the chart, Claude Opus 4.5 with the new safeguards) is described ... Varied: for each model, no safeguards, the launch safeguards and the new ones, which combine an improved system prompt and a classifier, so the prompt's effect is not separated from the classifier's.`

Research-question citations: map ~138 cites SHADE-Arena question 1 (monitor prompt features) and ~193 cites Data poisoning question 4 (backdoors surviving post-training); both still match. No other map line cites these notes' questions.

Note edit: donating-our-open-source-alignment-tool References, `D'Cruz, A., Davies, X., et al. (2026)` to `D'Cruz, A., and Davies, X. (2026)`.

#### Style and tests

No em-dashes or banned words in added lines; headings and paragraphs separated by blank lines; no nested lists; all `[[links]]` in the diff resolve.

checks.py: CHECKS OK (485 pages, none bad; 629 assets, none missing; test_search 471 articles, 0 failures; test_parity 1518 queries, 0 differ). Only warning: an em-dash in claude-mythos-preview-system-card.md, which this thread did not touch (pre-existing, presumably inside a quotation).

#### Ledger lines (pages outside the thread's notes)

anthropic-research	research-1	by-year entries for building-ai-for-cyber-defenders (Frontier Red Team, 2025-09-29) and partnering-with-mozilla (Security) aligned with live pages
written-principles-and-model-behavior	research-1	safety-applied alignment: SHADE-Arena 0.51 setting and max-aggregated human AUC; AAR seed specificity; Petri support/AISI co-authorship; poisoning dilution at fixed size; prompt injection 1.4% and safeguard composition


