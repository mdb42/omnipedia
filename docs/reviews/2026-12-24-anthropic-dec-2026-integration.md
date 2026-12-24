# Integration report: December 2026 Anthropic update

Branch anthropic-dec-2026. All edits are in app/content/library/. No git commands were run by me. One deviation: fork A (subagent af1cf037eee72414f) ran one read-only `git diff`, which broke the no-git rule. Existing notes and the collection page stay CRLF, and new notes stay LF. A scan found no file with mixed line endings.

## Collection page: anthropic-research.md (CRLF)

- Frontmatter summary: the date range now runs December 2021 to December 2026, and the scope adds agents, engineering practice, system cards and AI-accelerated AI research. The summary never had a total note count, so none was added.
- Intro: items dated to 23 December 2026, and the December 2026 extension (Engineering posts, risk updates, incident reports, a few company announcements).
- Constitution section: link to anthropics-alignment-training-interventions.
- Thread counts and items. Every thread's stated count matches its numbering, and every list is numbered 1..N.
  - CAI: 13 (+interventions).
  - Reasoning: 11 (+cot-control).
  - Evaluating: 23 (+demystifying, petri-2, infra-noise, eval-awareness, alignment-evaluations).
  - Interpretability: 30 (+golden-gate, neuron-basis 1 and 2, priorities, circuits-dec, birthday).
  - Red teaming: 10 (+distillation, expanding-safeguards).
  - Cyber/CBRN: 29, March 2025 to December 2026 (+progress-from-our-frontier-red-team as item 1, firmware as 28, flashprove as 29).
  - Science: 23, January to December 2026 (+scientists-accelerating as item 1, open-call as 15, dwarf-planet 21, dark matter 22, golden library 23). The scorpion line was renumbered only; its text and the intro's wording about it are unchanged.
  - Opinions: 8 (+political-bias as 6, midterms as 8).
  - Deception: 32 (+neuron-basis-safety, pretraining-data, active-concealment-of-information, IP update with "follow-up to item 13", working-around-internal).
  - System cards: 28, to Opus/Sonnet 5.6 (+both December updates, the 5.6 card). 1.88x is not called superseded.
  - Agents in markets: 7 (+HHH robots, political economy of multi-agent governance).
  - Economic: 19 (+enterprise interviews, wellbeing, can-coding-agents with a reference to item 1, Undercurrents). The Riemann clause uses the note's framing: Lean FRO and Mathlib Initiative certified the formalization.
- New thread "AI-accelerated AI research, pacing and outside oversight" (12 items, A2 order, placed after System cards). Items that also sit in other threads say so ("Also item N of ..."). The A2 order puts measurements (September) before the August report, and the intro says so.
- New thread "Agents, tools and engineering practice" (22 items, chronological, placed after Agents in markets), with related links.
- By-year list: building-effective-agents, when-ai-builds-itself and the-components-of-agent-memory were removed, because they now sit in threads and the list holds only "the remaining items". Seven unthreaded /news notes were added to 2026 with the label "Announcements" (my interpretation; all are /news posts): public-benefit, stubbs, donating-skills, GSA, IPO, deceptive recruitment, MHS-Arm.
- Verified: every page with `parent: anthropic-research` is linked from the collection page.

## Inbound links and fixes in existing notes (CRLF)

Fork A, links only (each a "How it connects" bullet unless noted):
- claude-fable-5-and-mythos-5-system-card: expanding-safeguards (marked as the note's inference).
- training-a-misaligned-reward-seeker: alignment update, IP update, alignment-evaluations.
- alignment-assessment-of-recent-cybersecurity-incidents: alignment update (Model 7 0/114 vs 6/12), priorities.
- alignment-assessment-of-the-uk-aisi-cybertesting-incident: alignment update (0/100 vs 20/20), priorities.
- investigating-unintended-model-actions: alignment update (Section 5.5), eval-awareness.
- red-teaming-auto-mode: auto-mode post, alignment update, working-around-internal.
- from-shortcuts-to-sabotage: IP update.
- claude-opus-4-5-system-card: IP update.
- petri-open-source-auditing-tool: alignment-evaluations.
- building-and-evaluating-alignment-auditing-agents: alignment-evaluations.
- claudes-constitution: opus 5.6 card, interventions.
- model-spec-midtraining: interventions.
- claude-opus-5-5-system-card: opus 5.6 card, pretraining, robots. The claim that Opus 5.5 is the fallback was left out, because the card says Opus 5.
- sleeper-agents: pretraining.
- alignment-faking-in-large-language-models: pretraining.
- auditing-language-models-for-hidden-objectives: pretraining.
- open-source-replication-of-the-auditing-game-model-organism: pretraining.
- why-do-some-language-models-fake-alignment: pretraining.
- enhancing-model-safety-through-pretraining-data-filtering: pretraining.
- modular-pretraining-enables-access-control: pretraining.
- beyond-data-filtering-knowledge-localization: neuron-basis-safety, pretraining.
- claude-fable-5-1-and-mythos-5-1-system-card: robots.
- claude-sonnet-5-5-system-card: political-bias, robots.
- claude-haiku-5-5-system-card: pacing (Figure 4), robots, political-bias.
- natural-language-autoencoders: circuits-dec, active-concealment, cot-control.
- next-generation-constitutional-classifiers: distillation, neuron-basis-safety.
- glm-5-3-and-the-spread-of-advanced-cyber-capabilities: distillation.
- claude-opus-4-6-system-card: eval-awareness, infra-noise.
- claude-sonnet-4-6-system-card: eval-awareness.
- claude-3-7-sonnet-system-card: progress-from-our-frontier-red-team.
- llms-with-cyber-toolkits-multistage-operations: progress-from-our-frontier-red-team.
- llms-and-biorisk: progress-from-our-frontier-red-team.
- activation-oracles: circuits-dec, neuron-basis-safety.
- circuits-updates-october-2026: circuits-dec, neuron-basis-1.
- toy-models-of-superposition: neuron-basis-1, birthday.
- towards-monosemanticity: neuron-basis-1, birthday.
- characterizing-interference-weights-in-a-tiny-language-model: priorities.
- auditbench: neuron-basis-safety.
- subliminal-learning: neuron-basis-safety.

Fork B, links only:
- when-ai-builds-itself, measurements-for-the-pace-of-ai-development, how-employment-is-changing-at-anthropic, redesigning-source-control-at-anthropic, early-progress-on-accelerating-drug-development
- how-claude-performs-on-robotics-tasks, project-fetch, project-fetch-phase-two
- formalizing-fermats-last-theorem, claude-solves-open-problems-in-black-hole-physics, using-claude-science-to-map-the-sky-in-uv-light, how-scientists-use-claude
- anthropic-economic-index-report-cadences, labor-market-impacts-of-ai, estimating-ai-productivity-gains-from-claude-conversations
- introducing-anthropic-interviewer, economic-index-geographic-and-enterprise-adoption, how-people-use-claude-for-support-advice-and-companionship, enabling-independent-research-on-how-people-use-claude
- testing-and-mitigating-elections-related-risks, patterns-and-problems-in-multiagent-systems, worse-together-multi-user-multi-agent-teams, mapping-ai-enabled-cyber-threats, claudes-character, a3-automated-alignment-agent
- claudes-extended-thinking, building-effective-agents, raising-the-bar-on-swe-bench-verified-with-claude-3-5-sonnet, compacting-conversation-history, long-context-and-context-management, the-components-of-agent-memory
- how-we-contain-claude-across-products: the incident was already attributed to Cowork, so no correction was needed.
- memory-for-language-model-agents, long-running-claude-for-scientific-computing, language-models-as-judges, challenges-in-evaluating-ai-systems, building-strong-safety-evaluations, llms-are-making-formal-software-verification-feasible, focus-areas-for-the-anthropic-institute, trustworthy-agents-in-practice

Mine, fixes and links:
- progress-on-provable-inference: the overhead bullet now notes the December re-baselining (high-load figure from 95 to about 170 against a faster vLLM configuration), plus a "next release" link to flashprove.
- coding-agents-in-the-social-sciences: attribution changed to "post published by" Societal Impacts; working-paper affiliations added; link to can-coding-agents (analytic sample 1,208, defined differently from 1,260).
- passages-and-chunking: links the contextual-retrieval note; "five test sets in four domains", with averages taken over the five.
- inoculation-prompting: B1 corrections, verified against the source HTML. These cover per-environment IP doing best, the late RL benefit, the 0.5% runs, production-scale results and timeline (global prompt removed 19 October 2026, some environment prompts remain), and the RQ2 and RQ5 figures. The note now links the IP update.
- teaching-claude-why: a qualification paragraph citing interventions ("sharply reduced", "relatively little added benefit"), with no figures.
- august-2026-risk-report: RQ6 adds both December updates ("very low" in retrospect, memory-file case redacted, AI R&D now "uncertain"); RQ3 links pretraining; a connections bullet links the updates, working-around-internal, independent evaluators, stubbs and the opus 5.6 card.
- claude-fable-5-2-and-mythos-5-2-system-card: 2.17x under a revised method, with the caveat that the results are "not directly comparable" (1.88x not called superseded); a connections bullet to the 5.6 card, AI R&D update, pretraining, pacing, priorities and robots.
- scaling-monosemanticity: Golden Gate URL updated to /research/golden-gate-claude; links golden-gate-claude.
- written-principles-and-model-behavior: the inoculation bullet gets the December update and an IP update link.
- claude-mythos-preview-system-card: link to working-around-internal.
- a-global-workspace-in-language-models: a "later uses of the lens" bullet (neuron-basis 1 and 2, birthday, active-concealment, priorities).

New notes (LF), links only:
- claude-opus-5-6-and-sonnet-5-6-system-card
- december-2026-ai-rd-risk-update
- december-2026-alignment-risk-update
- piloting-a-speed-limit-on-ai-self-improvement
- pretraining-data-can-play-a-large-role-in-misalignment
- an-update-on-independent-evaluators
- donating-agent-skills-to-the-agentic-ai-foundation
- a-postmortem-of-three-recent-issues
- tools-for-a-golden-library-of-mathematics
- political-economy-of-multi-agent-governance
- advancing-the-model-hardware-standard-with-arm

## Memo items not done, and why

- Pretraining note to AI R&D update link (footnote 10): this could not be confirmed from the notes, so it was skipped.
- Optional weaker links were skipped: project-fetch-phase-two and how-claude-performs to MHS-Arm; labor-market to public-benefit; claude-improves-riemann to Undercurrents.
- B1's "3.8% vs 20.5%" figure was not used, because the new IP note reports a different evaluation (4.2/21.9). The clause is stated without a number.
- G1's flag about contextual-retrieval's 49% baseline was not changed, because the passages-and-chunking wording is already accurate.
- Placement differs from three memos. The IP update, open-call and can-coding-agents were placed in chronological order rather than "next to item 13", "at end" and "after the baseline survey", to keep the threads chronological. Each entry cross-references the related item instead.
- B1 found no conflict at the anthropic-research constitution lines. C found no contradictions. D's tension between the neuron-basis posts and the birthday post is handled in the interpretability intro, which does not say they agree.
- The brief named the slug "active-concealment"; the file is active-concealment-of-information, and that slug is used everywhere.

## Checks

- tools/analysis/check_text.py: 970 pages, 0 control characters, 0 split formulas, 0 tree problems.
- tools/search/test_search.py: 970 articles, 0 failures (BM25F only; the local dense index is stale, as expected).
- tools/search/test_parity.py: 2778 typed queries, 0 differ; 6001 ranked lists, 0 differ.
- pytest is not installed in .venv. tools/test_tree_rules.py was run with `python -m unittest`: 18 tests OK.
- Link resolution over every library page: no broken [[links]] in any edited file. The 31 hits are false positives in code and math on unrelated course pages.
- Collection page: all thread counts match their numbering. The only em dashes are 6 inside quotations or titles, all pre-existing. No banned words; one "just-in-time" was rephrased. No file has mixed line endings.
