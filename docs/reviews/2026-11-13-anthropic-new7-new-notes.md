# Review memos: Claude for science

Reviews of the new notes added to the Anthropic Research collection in Claude for science, made on 2026-11-13 with `docs/anthropic-library-review.md`. Writers drafted each note from the version of record; each reviewer then read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## claude-can-design-electronic-prototypes

### claude-can-design-electronic-prototypes (reviewer W5, batch new7)

**Verdict:** ship after fixes made.

**Version of record.** The post (live page fetched 13 Nov; published 9 Nov 2026, matches vault folder); Fable 5.2 & Mythos 5.2 system card (vault PDF, 264 pp.), Section 8.13.2, pp. 232-233; BenchCAD v2.1 README (raw at tag v2.1) and release; BenchCAD leaderboard (fetched 13 Nov); PCB Gym chart image (assets.claude.com/d999e285...png); claude.com article of 12 Dec 2025; OpenAI's "Accelerating engineering for the physical world" (3 Nov 2026, read in full). Source length: post about 2,300 words; note about 2,090.

**Blind summary.** (1) Can Fable 5.2 carry electronic devices from prompt to working prototype? (2) With Diode Computers (commercial relationship disclosed), three devices from short prompts; Claude wrote spec, schematics, layout, routing, enclosure, firmware, BOM; Diode built under its direction. (3) All three worked without circuitry fixes and were built without manufacturing back-and-forth; PCB Gym 69% vs 25% (Fable 5); BenchCAD 2.1 83.5%, "nearly double" Fable 5.1. (4) No electrical validation, antenna tuning, thermal testing or certification; n = 3, selection unstated; partner's internal benchmark. (5) Claude now designs electronics "with minimal human guidance". The note matched; it also found the BenchCAD setting.

**Edits.**
- PCB Gym: added the chart's low- and medium-effort Fable 5.2 points (about 58% and 61% at roughly $700-800; read from the chart).
- Outside comparison: replaced "OpenAI post was not read" with what it says (internal model 0.875 on BenchCAD 2.0 vs 0.594 for GPT-6 Astra; its device "still required several rounds of review and iteration" before manufacture); the juxtaposition labeled as the note's own; reference added.

**Writer's finding confirmed.** 83.5% is the with-tools score (card p. 233: 75.4/83.5, Fable 5.1 36.3/44.4, Opus 5.5 49.0/65.3; five runs, 100 Core); 83.5/44.4 = 1.88 (our arithmetic). PCB Gym compares with Fable 5, BenchCAD with Fable 5.1: confirmed.

**Sentence authors would most object to.** None materially overstated; closest is "Selection" (post silent), which is factual.

**Skeptic.** A commercial partner built and judged three hand-picked prototypes and ran a non-public benchmark; the note states the relationship, the partner's role, the missing validation and the unpublished PCB Gym design.

**Roles skipped.** Interpretability (no internals claims).

**Pre-mortem.** A reader compares 83.5% with OpenAI's 0.875; the note now says the harness and scorer differ and the leaderboard calls them not comparable.

**Checked.** Chart points by pixel against axis ticks (Fable 5.2 69.1%, Opus 5.5 58.3, Fable 5.1 and Astra 49.0, Sonnet 5.5 43.7, Opus 5 34.3, Fable 5 24.7; $2,175 and $6,794); all post numbers (25 degrees, 25 mm/3.4 kHz, 10 mm/8.9 kHz, six slivers, 100-pin, half an hour, a second, 95% complete); README "no LLM judge"; leaderboard rows and notes; 2025 article (82% vs 18% Sonnet 4; authors); all quotations.

**Not read.** PCB Gym (not public).

**Evidence-map items, verified.** None listed; agree.

**Contradictions.** None found.

claude-can-design-electronic-prototypes	research-1	new note reviewed (W5): OpenAI post read and reported, low/medium-effort PCB Gym points added


## claude-computes-a-nine-loop-amplitude

### Review memo: claude-computes-a-nine-loop-amplitude

**Verdict:** ship after fixes made.

**Version of record read:** live post (anthropic.com/research/yes-claude-can-do-nine-loops, "Published Sep 25, 2026", about 2,600 words of body text), fetched to `dl/new7-review/claude-computes-a-nine-loop-amplitude/post.html`. For the result: the Cosmic9 data page (smsharma.io/cosmic-nine-loops, dated 16 September 2026) and its `validation/method_and_validation.md` (read sections 5, 6 and 8 in full, others skimmed). Also read: the challenge post (4gravitons, 7 August 2026, datetime confirmed in page source), the companion Q&A "It Got to My Field" (4gravitons, 25 September 2026; main text in full, comments skimmed), the Zenodo record 22800071 (metadata; publication date 2026-09-17; archive not downloaded), and the arXiv record for 2308.08199 (authors Dixon, Lance J. and Liu, Yu-Ting). No nine-loop paper on arXiv: searches for "antipodal duality", author "Dixon, Lance" and "nine loops" sorted by date (13 Nov 2026) show only 2610.00803 (fishnet ASD) and 2609.04839 (He and Liu, form-factor alphabets), neither the nine-loop result.

**Date:** 25 September 2026 confirmed; matches the vault folder.

#### Blind summary (written before opening the note)

1. Question: can an AI, on an academic budget, compute a frontier amplitude that von Hippel's 7 August challenge named (N=4 SYM hexagon to nine loops)?
2. Method: two Anthropic physicists ran Fable 5.1 in Claude Science with a one-line task and "keep going" messages; Claude did it both by direct bootstrap and by the form-factor/antipodal route.
3. Results: about $1-2k per route, mostly model cost; bootstrap compute about $100 (96 CPUs for a week); Dixon validated it, mostly via the form factor, over two weeks; Song He's group concurrently got the symbol with some GPT-6 help.
4. Limitation: known methods, no new technique; one case; author paid and validator given credits; publication left to the humans.
5. Takeaway: more low-hanging fruit than experts expected; "It can do this kind of thing reliably now."

The note matched this summary. Differences were all in its favor (it adds the data-page certification detail) except the items below.

#### Edits made

1. "which of the two challenges it was most likely to solve" (twice) replaced with the post's words, "which problem it was most likely to be able to tackle"; the post does not say the choice was posed between the two challenges.
2. He group's GPT-6 use: "for computing constraints" changed to the quoted "some of the constraints, but not for the overall framework" (Dixon's addendum).
3. Definition of the symbol corrected: it leaves out terms carrying transcendental constants (zeta values), not "some constants".
4. Dixon's co-author named as Yu-Ting "Andy" Liu (arXiv record; the post says "Andy Liu").
5. Data-page bullet on the lift: "known limits" corrected to the behavior at the origin and flux-tube data, with the method note's section 5 listing these, antipodal duality at nine loops and the alphabet among its assumptions (the origin behavior is a conjecture, arXiv:2001.05460).
6. The 107,053-coefficient agreement now carries "3,401 of them compared modulo the two primes only"; the eight-loop control now says "modulo one prime".
7. Added a bullet from the method note's section 8, "What remains untested": checks at symbol level only; five OPE-fixed directions have no independent check; multi-Regge not tested quantitatively at nine loops.
8. "internal consistency checks" corrected: the data page's checks also compare with published lower-loop results.
9. "This is a general claim drawn from one calculation" labeled as the note's observation.
10. Dixon paragraph tightened; "more searching moments" replaced with the quoted "more soul-searching moments".
11. RQ6: "frontier QCD calculations" (not in the post) replaced with the post's "real-world amplitudes" and quoted "one-shot frontier calculations".
12. Disclosed-interests bullet: added the companion Q&A (no agreement signed, light edits only, von Hippel has not seen "the logs from the LLM", the team contacted Dixon only after solving it, "90% or more of the compute cost was from the LLM"). Reference added.
13. Reference for Cosmic9 now records that the method note was read. US spelling ("behavior").

#### Sentence the authors would most object to

Before: "So the outside check on the result is Dixon's validation, and the further checks listed on the data page are internal consistency checks of Claude's own computations." It understated the eight-loop control against the published result. After: "...compare Claude's own computations with each other and with published lower-loop results."

#### Skeptic's strongest objection

A paid guest author who had not seen the run logs, a validator given usage credits, and unreleased programs leave the "almost human-less" claim resting on Anthropic's account; the only outside check is Dixon's, done mostly through the route Claude's main representation itself came from. The note now gives the reader each of these facts (disclosure, credits, no logs, programs not distributed, Dixon validated "mostly" through the form factor, no publication, no comparison with the He result).

#### Roles

- Interpretability: skipped, no claims about model internals.
- Methodologist: applied to costs (estimates, not invoices), selection (problem chosen by asking Claude; no report on N=8), grader (one outside expert plus internal checks).
- Alignment: von Hippel's closing section on superintelligence debates is reported as his; no threat-model claim in the post.

#### Pre-mortem

Most likely misleading point: a reader takes "Dixon validated the result" and "two methods agree" as independent replication. The note now says the second representation was compared on the coefficients that determine it, some only modulo two primes, that the function was computed once, and that five directions have no independent check.

#### Numbers and quotes checked

- Opening: challenge quotes (both in the 4gravitons post and in the Anthropic post); 7 Aug date; "a month later".
- Problem section: two loops/three loops; eight loops by Dixon (arXiv:2308.08199, 16 Aug 2023); "thought it would be too hard to do the amplitude directly".
- How run: Fable 5.1, Claude Science, "with structured rules and prompts"; both prompts verbatim; "one or two thousand dollars"; $100; "96 CPUs for a week"; Python/SymPy; "how many mistakes Claude made internally".
- Concurrent result: Zenodo title, authors He, Jing, Li, date 2026-09-17, "two through nine loops"; "majority of the result".
- Who checked: 1 September; "mostly that way"; two weeks; "all the tools to validate any candidate solution a machine would provide us"; disclosure text. Data page: 16 September 2026; 3 primes / 2 primes; 1,014,476 + 3,821 = 1,018,297, 99.62% (my arithmetic 99.625%); 107,053; 3,401; 1,000 words; "has been computed once, and there is no second, independent computation of it"; "The programs of the computation are not distributed."
- Conclusions: all six quoted phrases verbatim.
- Disclosure and companion post quotes verbatim.

#### Evidence-map items, verified

- "The prompts were one-line task statements and 'keep going' (quoted in the post); the Claude Science harness rules are not published; nothing was varied." Confirmed (section "Then people did it"). Not varied under control. Add, from the companion post: von Hippel did not see the logs, so the description of human input is the Anthropic physicists' account.

#### Writer's report: claims checked

- "Dixon says Claude 'could do it directly'; data page says form-factor route plus a separate direct bootstrap; compatible but not explained." Confirmed as stated; both the post ("two different ways") and the data page (quintuple file from the form-factor route; septuple file from "a separate direct bootstrap") say two routes. No contradiction; left out of the note beyond listing both.
- No discrepancy claims entered the note.

#### Proportion

Source: about 2,600 words of post plus a data page and method note. Note: about 2,600 words. Over the short-post range; I kept the data-page certification section because no other source states it, and trimmed the problem and Dixon sections. A later pass could cut "What the author concludes" further.

#### Not verified / found but not read

- Dixon's and the He group's own validation records: not public. The He archive (16.5 MB 7z) not downloaded; whether the two symbols agree is unknown.
- "Some HEP-TH News", Not Even Wrong (pingback on the companion post), not read.
- Anastasia Volovich's Lancefest slides (origin of the challenge, per the companion post), not read.
- Secondary coverage (aiweekly, braindetox.kr) seen in search results, not read; summaries, not critiques.

#### Contradictions

- Collection page and evidence map: none of my edits contradict them, as far as I can tell (I did not edit either).
- Outside this batch: none found.
- Batch links: vibe-physics (the post links it), long-running-claude-for-scientific-computing (marked as the note's own; that note confirms Mishra-Sharma is its author), introducing-our-science-blog, and three batch notes marked as the note's own. No vault-particles link.

claude-computes-a-nine-loop-amplitude	research-1	New note reviewed: choice-of-problem wording, symbol definition, data-page assumptions and untested items, mod-prime qualifiers, companion Q&A disclosures (no logs seen) added


## claude-improves-a-lower-bound-for-riemann-zeta-zeros

### Review memo: claude-improves-a-lower-bound-for-riemann-zeta-zeros (W3)

**Verdict:** ship after fixes made.

#### Versions of record read

- Post (live) and its first Wayback capture, 20260810174733 (sha256 bf9f69f8...dd2d of the saved HTML, wb-0810.html). Silent text revision confirmed: the 10 August text credits only Baluyot et al.; the live text adds Aryan. The changelog (13 Aug) mentions only the paper. Publication date 10 August 2026 matches the vault folder.
- arXiv:2608.13637 v1 (13 Aug, 17 pp) and v2 (19 Aug, 21 pp; dated 21 Aug inside), Alpöge and Furman. v2 adds Appendix B (discovery account), Remark 7.2 (Dirichlet family average), and changes 1.5 from "a single interactive session" to "two interactive sessions". Main theorem and constants unchanged.
- CDN paper dated 11 Aug (95c2...pdf, now linked), and the 10 Aug original (564f...pdf, linked from the first capture; the writer's copy was used).
- Informal note (5 pp), 95-page account (Claude-written; opening chapter, Sections 9 to 11 and Appendix A searched for every quote), transcripts (not read).
- zeta-23-lean README at tag v1.0 (commit 3635e74, 10 Aug 2026), via the GitHub API. Lean not built. The repo has since been reorganized into a multi-project repository (later commits add other formalizations), so the tag/commit citation matters.
- Outside: Lamzouri arXiv:2609.02882 v2 (abstract, Section 1, comparison paragraph, Remark 3.4, Appendix A, acknowledgments); Pratt-Robles-Zaharescu-Zeindler arXiv:1802.10521 v3 (Section 1, Theorem 1.2 and the figures); Wang arXiv:2609.24167 (abstract and withdrawal notice; v2 withdrawn 6 Oct 2026); abstracts of 2609.07918, 2610.22927, 2610.26841, 2611.14486; Xena guest post 16 Oct 2026 (Avigad et al.), read in full.

#### Blind summary (written before opening the note)

1. Question: an unconditional lower bound for the proportion of zeta zeros that are simple and on the critical line.
2. Method: unreleased Claude in Claude Code, two sessions, about 60 subagents, 31M output tokens; restricts Weil's explicit-formula form to a finite matrix G, Sylvester inertia for off-line pairs, a rank-trace inequality, and the unconditional pair-correlation second moment (Aryan; BGSTB24).
3. Results: at least 2/3 simple and on the line, at least 5/6 distinct (Theorem A); 0.67250 and 0.83625 with the Montgomery-Taylor window; Theorem B for primitive Dirichlet L-functions; Lean 4 formalization with only standard axioms.
4. Limitation: asymptotic lower bounds, method ceiling about 0.682, no path to RH; human checking internal (Alpöge, Furman) plus two outside readers whose views are not reported; not peer reviewed.
5. Takeaway: Montgomery's RH-conditional constant made unconditional; AI extending mathematicians' work.

The note matched this summary except where corrected below.

#### Constants and theorem scope, checked

- Theorem A(i) N0s(T,2T) ≥ (2/3 − o(1))N(T,2T); (ii) Nd ≥ (5/6 − o(1))N (rendered page 1 of v2).
- Constants are 2 − R and (3 − R)/2. Recomputed: R = 4/3 gives 0.6667 and 0.8333; R = 1/2 + (1/√2)cot(1/√2) = 1.3274993 gives 0.6725007 and 0.8362504. Matches the paper (0.67250..., 0.83625...), Lamzouri and Wang's abstract (C0 = 3/2 − (1/√2)cot(1/√2)).
- Post's "41.6%" is 5/12 = 41.67% truncated (the note had said "to one decimal", which would be 41.7%); "67.2%" is 0.67250 truncated.
- Prior records: the paper says 5/12 for N0s/N [PRZZ20] and 0.6603 [Wu15]. PRZZ's own text (arXiv v3, Section 1, after Theorem 1.2) gives κ > 0.417293 on the line and κ* ≥ 0.407511 simple on the line, so the paper's attribution of 5/12 to the simple-zero proportion is loose. Lamzouri (Section 1) cites the same two PRZZ figures and gives Ki and Lee (2012, Thm 5) as more than 70% distinct, against the paper's 0.6603. I confirmed the PRZZ figures myself but did not check Ki and Lee. Both writer suspicions were therefore confirmed (PRZZ) or confirmed as Lamzouri's statement (Ki-Lee). The new constants exceed every baseline in either source.
- Lean statements (paper Appendix A; README v1.0): ε-form liminf statements against Mathlib's riemannZeta; two_thirds_on_critical_line is about N0* (distinct on line), thmB0_mult about N0simple. The README's theorem lettering (A to E) follows the 10 Aug paper, not arXiv v2's A and B. The ceiling result (0.6818287) depends on EnclOK, enclosures computed outside the kernel (paper Section 7.2, README). The comparator config.json at v1.0 holds the Cauchy-Schwarz forms (1/2, 3/4); the paper's constants are in config-multiplicity.json.
- Inconsistency inside the paper (memo only, now avoided in the note): Section 1.4 says "improving on 2/3 by this route would require pair-correlation information beyond Fourier support 1", while the Montgomery-Taylor window already improves on 2/3 within support 1 and Section 7.2 puts the ceiling at about 0.682. The note no longer quotes the 1.4 sentence.

#### Edits made

1. Second paragraph tightened; silent revision of the post text (Aryan credit) added with the capture ID.
2. 41.6% described as truncation of 5/12; PRZZ's own figures (0.417293 on line, 0.407511 simple) added with location.
3. Bombieri's observation attributed to the paper (1.3, 7.1) and corrected to count off-line pairs.
4. New sentences: the constants as 2 − R and (3 − R)/2 with R values (recomputed, marked as ours); Lamzouri's different baselines (Ki and Lee unchecked); the asymptotic (T, 2T] scope and Remark 6.1; "primitive" Dirichlet characters.
5. Outline: the trace of G is fixed by the zero count (item Z), not computed from the prime side; only the Hilbert-Schmidt norm comes from the prime side (item P). The draft had both from the prime side.
6. Limits paragraph: the ceiling stated as the paper states it (Montgomery-Taylor optimal among windows; about 0.682 over the broader class, resting on outside-Lean enclosures; beyond needs information past Fourier support 1).
7. Referee credences corrected: X gave the lemma at least 0.99 and "2/3 unconditionally" about 0.4; Y's 0.93 was for the narrower claim that 2/3 follows given the one-half theorem's analytic input (95-pp account, Section 9). The draft presented them as two estimates of one quantity. Research question 4 adjusted to match (not renumbered).
8. Human contribution: "Push it to 2/3" was typed three minutes after the orchestrating model itself named two thirds as "a real, well-posed target" (95-pp account, Appendix A "Literature along the way").
9. Later work: Wang's withdrawn improvement (about 7 × 10⁻⁸, withdrawn 6 Oct), follow-up preprints (abstracts only, labeled), and the Xena guest post's assessment ("done well", "the community subsequently built").
10. AxiomProver certificate's assumptions spelled out (pair-correlation lemma and zero counting assumed).
11. Limitations rewritten for the baselines; ceiling bullet shortened; summary "published" changed to "posted" and "the post cites" to "the paper cites".
12. Cuts for length: the attribution-corrections bullet, two connections (crypto; shortened vibe-physics and nine-loop), a sentence on the post's technical paragraph, prompts paragraph tightened. References added: PRZZ, Wang, Avigad et al.

Length: post about 1,400 words; arXiv v2 21 pp; companion account 95 pp. Note body about 3,300 words (drafted at about 3,500, rose with corrections, then cut). Slightly above the 3,000 target; justified by the three documents but a further cut of the "longer accounts" bullets is possible.

#### Sentence the authors would most object to

Before: "one estimated its overall confidence in 'two thirds unconditionally' at about 0.4, the other at 0.93." After: the two numbers attributed to different claims (Section 9). Also before: "The trace of G and the sum of squares of its entries are computed from the prime side". After: trace from the zero count, Hilbert-Schmidt norm from the prime side.

#### Skeptic's strongest objection

The only detailed human verification is by the developer's own employees, and the outside readers' verdicts are unpublished. The note now gives the reader what is needed to judge this: who checked what, the Lean formalization's scope and trusted parts, Lamzouri's independent proof by another route, and the absence of peer review.

#### Panel

- Lead author: would accept the note; their hedges (1.4, the ceiling, "candidate" language in the account) are kept.
- Methodologist: one campaign, no repeated runs; numbers are counts from logs. Referee credences fixed.
- Interpretability: skipped, no internals claims; mental-state language ("skeptical", "surprised") is the post's and attributed.
- Alignment: production model unreleased; the generalization claim ("AI models can extend mathematicians' ideas") is the post's.
- Future reader: sections stand alone; all numbers located.

#### Pre-mortem

Most likely way to mislead: a reader takes "5/12 previous record for simple zeros" or the 0.4/0.93 pair at face value. Both fixed.

#### Who verified, human contribution, novelty

Model referees in session; Alpöge and Furman checked and take responsibility; Conrey and Goldston read it (no stated verdict found); Lean kernel via the repository's audit (not rebuilt by me); Lamzouri's independent proof. Human: Sumner posed the task, sent encouragement and a few direction-setting prompts, and three of the first wave's directions grew from his seeds. Novelty: "longstanding" stated at the post's strength; Lamzouri calls it "the breakthrough result"; the guest post calls it "done well".

#### Evidence-map items, verified

1. Encouraging prompts ("take a real stab", "keep going", "believe in yourself", "take a big leap of faith in your capabilities"): confirmed. Post, "Claude's methodology" and footnote 2; arXiv v2 Appendix B.1 (quote) and B.6 ("licensed breadth", "not useful as a substitute for verification"). Not varied under control; anecdotal, one campaign. Add: "Push it to 2/3" followed the model's own proposal of that target by three minutes (95-pp account, Appendix A).
2. Orchestrator-written briefs (target, objects, forecast, mandatory RH-false controls): corrected location. The discipline-from-controls statement is in arXiv v2 Appendix B.6 ("Parallelism with controls"); "against the brief's steer" is in the 95-pp account, Section 11 (and Section 9). Not varied under control.

#### Dates

10 Aug 2026 confirmed (first capture 17:47 UTC 10 Aug). Matches folder.

#### Not verified / not read

Transcripts PDF (116 pp); the Ki and Lee paper; the Jacobian-conjecture X post (footnote 2); the Lean build; full texts of the follow-up preprints. Wayback captures beyond the first were not compared.

#### Contradictions with other pages

None found in the collection page or evidence map from these edits. The FLT note (same batch) says the zeta result "produced novel *mathematics*" quoting the FLT post; consistent.

claude-improves-a-lower-bound-for-riemann-zeta-zeros	research-1	Batch 7 review: constants recomputed; PRZZ baselines; trace/HS sources; referee credences; post revision; Wang withdrawal; Xena assessment


## claude-shaped-science

### claude-shaped-science (W6 review)

**Verdict:** ship after fixes made.

**Version of record read.** Live post (fetched 13 Nov 2026, page.html; "Published Oct 1, 2026", matches vault folder date 2026-10-01). arXiv:2610.02286v1 (only version; 27 pp; sha256 359a79de...; byte-identical to writer's copy), sections 1, 2, 3.3, 3.4, Tables 1-3 captions, 5.2, 7 and acknowledgments read. NBER w35782 PDF (dated 23 Sep 2026; sha256 3aa4750c...): abstract, intro, Sections 2.1-2.5, 3.1, part of 3.2. bioRxiv 10.64898/2026.10.22.760759v1 (posted 27 Oct 2026; sha256 349b0174...; the writer could not retrieve it): abstract, acknowledgments, funding, author contributions. bootloops.ai index, papers, summaries (biodiversity, popgen, watson, linguistics), harness. accstack.org front page. GitHub API: commit 66b680c dated 1 Oct 2026; later commits (13-22 Oct) add credits, notices and license headers for ported code. All in `dl/new7-review/claude-shaped-science/`.

Source length: post about 3,300 words plus a 27-page overview and companions; note body now about 3,050 words (was about 3,150 before additions; cut the argument, amplitudes background, setup, failure-mode list and outlook).

**Blind summary.** (1) Question: how to match current LLMs to science given an "impedance mismatch". (2) Method: Schwartz (visiting researcher at Anthropic) had Claude Fable 5 build BootLoops, a harness of exact-computation tools, then applied it across fields with domain experts. (3) Results: 30 Feynman integrals end to end (15 known reproduced, 15 new); BCI species mix changes 4.5x faster than neutral drift; gene conversion in 5.7 billion mutation pairs; NBER audit of 4,452 replication packages; AccStack 6,072 languages; 36 manuscripts / 18 fields / 19 coauthors / ~400 candidates in three months. (4) Limitation: verification by the author and coauthor experts; most work "undergoing further exploration and verification"; Claude's conclusions and claims of completion unreliable. (5) Takeaway: choose "Claude-shaped" problems; humans supply taste and the conceptual part. The note matched; it lacked the post's (and paper's) scope that the 30 integrals span polylog/elliptic/K3/CY, not only elliptic.

**Edits.**
- Added that the overview reports results only for the integrals and Watson (Table 2 caption), and the later repository commits.
- Fixed conflation: the five-method list is the abstract's, the "nine classes" are Table 1's.
- Added that the 30 integrals span four geometries, one to four loops (Section 3.4).
- Ecology: added web-summary detail (two to six times; Chisholm et al. 2014), "in preparation" status of the exact paper; replaced "bioRxiv not read" with the preprint's date, unreviewed status and author-contributions statement (human contribution; Claude Fable 5.1 did modeling code and drafts).
- Pop gen: Desai "though not on this exact problem".
- Economics: replaced "paper not read" with Section 3.1 facts: 35.6% of calculation discrepancies within rounding; adversarial-LLM and rerun checks, no human sample check; "work is ongoing"; not peer reviewed.
- Watson: fixed quotation punctuation (comma had been put inside the quote); reframed: the overview reports only the impossibility part, the closed form is on a web page, manuscript in preparation.
- Limitations: verification bullet adds unreviewed preprints and model-only economics checks; "differences" bullet rewritten (4.5 vs "four times as often" is not a contradiction; 4.5 not located in any document read); interest bullet adds bioRxiv funding statement.
- RQ3 updated with the paper's figures (numbering unchanged).
- introducing-our-science-blog link marked as the note's connection.
- References: NBER and bioRxiv entries updated/added.
- Cuts: argument, amplitudes background, setup, failure modes, outlook.

**Sentence the authors would most object to.** Before: "The post's 4.5-fold figure is worded as about four times in the web summary; the Watson result is described as "solved" in the post and as a nonexistence proof plus a closed form ... elsewhere" (implying inconsistency). After: the differences are stated as what is and is not located, and the Watson solution's status (web page, manuscript in preparation).

**Skeptic.** Every result is checked by the author, his coauthors or his own model-run checks, under Anthropic funding, and the 36 were selected from about 400 attempts with no failure log. The note gives the funding, coauthor status, selection count, preprint status and economics check method; equipped.

**Roles skipped.** Interpretability: no claims about model internals. Alignment: threat model not applicable; later work checked (no revisions found).

**Pre-mortem.** A reader cites "15 new Feynman integrals" or the gene-conversion and forest results as established; the note now states the numerical standard, the non-proof caveat, preprint/in-preparation status and who checked.

**Checked.** Post: all quotations in the note against page.txt (impedance mismatch, "well-scoped applications...", "the collaborator it actually is", "in almost all cases...", "be met with a shrug...", "though not on this exact problem", "undergoing further exploration and verification", "We solved Watson's "final problem"", "Two years of campaign, four deep marches", "one unproven lemma", "That lemma was the whole proof!", "the automated checks still can't be trusted", "clear and rigid standards...can help", "didn't work well either", "sped up dramatically", "see any evidence or need...", "won't be resolved..."); numbers 20 min, 30 = 15+15, 4.5, 2005, 20 years, 30-year-old, 5.7 billion, 4,452, five journals, 30,000, 6,072, 160,000, 36/18/19/three months/400. Overview: Sections 1, 2.1 ("with a human setting the targets and the standards", "At no step is the model asked for a digit"), 2.2 (nine classes; roughly one hundred tools), 2.3, 3.3 (thirty digits, two precisions, 60/100, "do not constitute a symbolic proof"), 3.4/Table 3 ("no prior computation that we could find"), 5.2, 7 quote, funding and Fable 5.1 statements. Website: July-September, both manuscripts-page quotes, 36 entries counted (1+5+4+3+5+4+2+5+4+3), 113 Gambians, ~95%, Zambian flies, "four times as often as they are", Chisholm 2014, SHA sealing under "The principles", funding. NBER: 3,460/496/923, contractor statement, Sept 2026, author order. AccStack: 6,080, 160,832, beta quote.

**Writer's suspected discrepancies.** (1) Watson: partly confirmed as a difference of reporting (overview reports impossibility only; solution on web), not a contradiction. (2) 4.5 vs four: not a contradiction; 4.5 not located. (3) Disclosure wording differences: confirmed as stated (visiting researcher / contractor / funding); kept as facts. (4) "30-year-old" vs 1992 formula: compatible (34 years), not in note. (5) Fable 5 vs 5.1: both true (post's work used Fable 5; overview and forest preprint credit 5.1 for writing/analysis).

**Not verified / not read.** Self-hosted manuscript PDFs (incl. SmatrixBootLoops.pdf, geneconversion.pdf, stresscatalog.pdf) not read; arXiv:2610.36128 not read; bioRxiv body not read beyond the sections listed. Outside critique: one search found only news coverage (The Decoder, Unite.AI, cryptobriefing); none read, none cited. Minor: AccStack manuscript lists four linguists (Gordon, Hyman, Pater, Ryan) where the post says three; post acknowledgments name three. Not put in the note.

**Evidence-map items, verified.**
- Post, "The technical details": "Giving Claude clear and rigid standards for what success looks like can help with this" (premature success claims); telling Claude not to commit to an estimate until it ran a test "didn't work well either." Confirmed; anecdote, one user, text not varied under control.
- arXiv:2610.02286 Section 2.3: instruction files for the model to read first and working protocols (planted answers before real data; record source and precision of reference values). Confirmed; described, not varied under control. Website "The principles": predictions sealed with a SHA hash before results; described, not tested.

**Dates.** Post 1 Oct 2026 = vault folder. Overview v1 1 Oct; NBER 23 Sep 2026 (issue date September); bioRxiv posted 27 Oct 2026.

**Contradictions (collection page / evidence map / other notes).** None found; neither slug nor BootLoops appears on the collection page or the evidence map. No existing note is shown outdated.

**Tests.** test_search 604 articles, 0 failures; test_parity 1860 queries, 0 differ; checks.py CHECKS OK (em-dash warnings only in other notes).

claude-shaped-science	research-1	W6 new7 review: overview/NBER/bioRxiv checked; nine-class conflation, Watson quote and status, verification and novelty scope fixed; cut to ~3,050 words


## designing-more-efficient-quantum-circuits-with-claude

### Review memo: designing-more-efficient-quantum-circuits-with-claude

**Verdict:** ship after fixes made.

**Version of record read:** arXiv:2610.22367v1 (Gu, Kemeny, Yelin, Lukin; submitted 15 Oct 2026; only v1 exists; 46 pages), fetched myself (byte-identical to the writer's copy). Read: abstract, introduction, Design principles, the DQI and modular-inversion sections, Discussion and Outlook, Methods (Circuit model and validity, Evolutionary search, Validation and statistical guarantees, Cost model and scoring), Table I, Extended Data Table 1 and Figure 1, SI I.1, SI II and II.1, Table S3, Appendix A (Proposition A.3), acknowledgments; other SI sections skimmed. The post (16 Oct 2026, about 3,000 words) with its Figure 2 and Table 1 images fetched and read. Repository andigu/uncompute: commits listed by `gh api` (0dfd05d 15 Oct, 64b5a13 16 Oct 02:06Z); README.md and lean/divsteps/README.md at 64b5a13 read in full. arXiv records for 2510.10967 (Khattar et al.) and 2408.08292 (Jordan et al.) checked for titles.

**Date:** 16 October 2026 confirmed; matches the vault folder.

#### Blind summary (written before opening the note)

1. Question: can Claude, given plain-language specs and an automated evaluator, design cheaper reversible circuits for quantum-algorithm primitives?
2. Method: closed loop with Claude Mythos 5 (paper: evolutionary search, OpenEvolve), scored by Toffoli count times qubits, eight tasks, parallel approaches required.
3. Results: Reed-Solomon decoder for DQI about 12x fewer Toffolis than Google's circuit (Berlekamp-Massey, 19 rather than 665 qubits, about 1 in 10,000 failures); divsteps-based modular inversion with decoded branch history after a 53-hour run, 12% more qubits and 17x fewer gates than the smallest prior design, decoding rule formalized in Lean.
4. Limitation: model conservative, needed prompts to broaden; failure budgets; no peer review.
5. Takeaway: AI can help redesign quantum circuits; useful quantum computing could arrive sooner.

The note matched and went further (it already caught the post's "all eight" overstatement against the paper's "seven of the eight"). Differences found are below.

#### Edits made

1. Added the confirmed post-versus-paper discrepancy in Figure 2: the post plots the Hermitian decoder's naive baseline as "Prior work" under a caption calling gray marks "the best previously published designs", while the paper's Table I note says "no prior reversible compilation exists in the literature" for that task.
2. Added the Reed-Solomon circuit's own test result: 7 wrong signs in 100,000 tests (SI I.1), within the 10⁻³ failure budget (Extended Data Table 1).
3. "the post's Table 1 gives the same numbers" corrected to "the same Toffoli and qubit counts, without the TQ column" (image checked).
4. Lean paragraph: added that the 590-step certificate and its soundness proof follow Wuille's 2021 Coq development (README; the paper credits the bound to Wuille in Proposition A.3), that the branch-recovery proofs are new, and that the step bound relies on `native_decide` (compiler trust). "A second Lean development concerns DQI" made specific (decoder-error bound) and attributed to the README.

#### Sentence the authors would most object to

None materially wrong. Closest: the "Formal proofs" bullet, which read as if the whole 590-step result were new Lean work from this project. After the edit it separates the reimplemented certificate from the new recovery proofs.

#### Skeptic's strongest objection

The headline gains are measured against the authors' own reconstructions of baselines, in their own evaluator, under a TQ objective and failure budgets that they chose, so "state of the art" holds only for those reconstructions and settings until someone outside re-evaluates. The note equips the reader: baselines as reconstructions (one checked within 2% against Google's released code, note 45), free parameters set in the baseline's favor, the TQ weighting called a simplification, failure budgets, no peer review, released circuits and evaluator.

#### Roles

- Interpretability: skipped, no claims about internals. Mental-state language ("conservative by nature") is quoted and attributed to the post.
- Alignment: no threat model; the dual-use angle (elliptic-curve point addition is the core of attacks on ECC) is stated by the note neutrally; nothing beyond published resource counts.

#### Pre-mortem

Most likely misleading point: reading "Claude found designs that improve on the best published circuits" as eight clean wins. The note's results table and the paragraph on the abstract-versus-post wording, now with the Figure 2 point, address it.

#### Numbers and quotes checked

- Table I, all eight rows (T, Q, G_TQ), against the paper and the repository README table: match.
- Table S3 (the pdftotext layout scrambles the Luo and specialized rows; I resolved it by arithmetic: 7.0×10⁷ × 838 = 5.9×10¹⁰, 2.1×10⁷ × 843 = 1.8×10¹⁰, matching the printed 5.8×10¹⁰ and 1.7×10¹⁰ to rounding of T, and by the post's Table 1 image): note's table correct. 935/838 = 1.116 (12%); 7.0×10⁷/4.0×10⁶ = 17.5 (17x); 4.0/1.9 = 2.1 (about twice); 7.0/2.1 = 3.3 (paper says 3.4, from unrounded counts); 843 − 838 = 5 qubits.
- DQI: 665 qubits for 35 entries, 19 qubits, 1.0×10⁻⁴, 400 million samples, 1.4×10⁻⁴ (SI I.1); 1.9 million and 140,000 (main-text Figure 2 caption); note 45 "within about 2%"; post's 403 million.
- Divsteps: 12.4% (Figure 3); 60 vs 263, 2.4×10⁻⁶ (Figure 3); 533 vs 590 (main text, Prop. A.3); family 3.6M/1,031 to 7.9M/893 (SI II.1); "the first reversible divstep inversion circuit over a prime field" (SI II.1, verbatim, prefixed "To our knowledge").
- Methods: OpenEvolve, Claude Mythos 5, blank program, ideation into families, periodic sharing, fresh session with parent, feedback, oracle, subagents; MAP-Elites; test counts (four tasks 10⁵, three 9×10³, one 2×10⁷); TQ weighting "for simplicity", with a qubit-weighted alternative.
- Quotes: abstract "in seven of the eight tasks..."; "produces the discovered circuits without substantive human intervention"; "some apparent costs of quantum arithmetic..."; Ext. Data Fig. 1 "From the task specification alone, propose up to five distinct circuit architectures", "the evaluator is ground truth", "DISCOVERY:"; post quotes ("limited to the initial brief...", "conservative by nature", "expand the Pareto frontier", "both fewer qubits and fewer gates..."); Lean README "does not formalize the complete quantum circuit or its resource count". All verbatim.
- Acknowledgments: six names. Affiliations match the frontmatter.

#### Evidence-map items, verified

- "Hand-written task specs plus fixed ideation and rewrite instructions (Ext. Data Fig. 1). The post credits requiring several approaches, and occasional 'think more broadly' prompts, with more ambitious ideas. That is an anecdote; the wording was not varied under control." Confirmed: Extended Data Figure 1; post section "What we learned". Not varied under control. Note that the paper's Methods describe the multi-family ideation as part of the design, and give no ablation of it.

#### Writer's report: claims checked

- Post "all eight" vs paper "seven of eight" vs Table I "six published baselines": confirmed at both locations (post section introducing Figure 2; abstract and Discussion; Table I and its note). Already in the note at the right strength.
- Divsteps circuit about 2x Schrottenloher's Toffolis and higher TQ: confirmed (Table S3).
- 403M (post) vs 400M (SI I.1): a rounding difference, not a contradiction; the note reports both without calling it a discrepancy. Kept.

#### Proportion

Source: about 3,000-word post plus a 46-page paper. Note: about 3,000 words, within the long-paper range. No cuts made; the four additions are each one or two sentences.

#### Not verified / found but not read

- Google's OPI estimate (three months on Frontier, about an hour on a quantum computer): from the post; arXiv:2510.10967 not read (the note says so).
- FeMoco figures in the post: not used in the note.
- Coverage found by search, not read: Quantum Computing Report ("up to 9100x lower resource costs", which may compute a Hermitian gain the paper does not report), Quantum Zeitgeist, Interesting Engineering, braindetox.kr. None is an expert critique; no outside replication found.
- Other SI sections (III to V) skimmed, not checked line by line; the note uses only their Table I numbers.

#### Contradictions

- Collection page and evidence map: none from my edits.
- Outside this batch: none found.
- Batch links: claude-computes-a-nine-loop-amplitude and llms-are-making-formal-software-verification-feasible are marked as the note's own; how-claude-is-uplifting-biomolecular-modeling is linked by the post (anchor "classical"); long-running-claude marked as not cited by the post. No vault-particles link.

designing-more-efficient-quantum-circuits-with-claude	research-1	New note reviewed: post Fig. 2 labels a naive baseline as prior work (added), RS decoder test failures, Lean certificate provenance (Wuille) and trust base, Table 1 wording


## formalizing-fermats-last-theorem

### Review memo: formalizing-fermats-last-theorem (W3)

**Verdict:** ship after fixes made.

#### Versions of record read

- Post (live, 4 Sep 2026). Wayback comparison not possible: the Wayback Machine returned its bot-block page (620 bytes) for both captures tried (20260904184403, 20260904184720); not retried further.
- Companion PDF "A timeline and selected excerpts from Claude's reasoning" (17 pp), Sections 1 to 4 read, excerpts skimmed.
- Repository anthropics/fermats-last-theorem at its first commit aa2d8b3 (3 Sep 2026): README, PROOF-PATH.md, ATTRIBUTION.md; README at main (6e837e7, 24 Sep) differs only by a hosted-docs link.
- Outside: Buzzard, Xena, 4 Sep 2026, with comment replies of 5 Sep (read in full); Avigad, Buzzard, Commelin, Degenne, Morrison, Nash and Topaz, Xena guest post 16 Oct 2026 (read in full); Buzzard, Xena, 12 Nov 2026 (the FLT passage read). Prove2Me arXiv:2608.28433: v1 28 Aug, v2 31 Aug (metadata checked; abstract only).

#### Blind summary

1. Can Claude formalize a complete proof of FLT in Lean?
2. An internal research model (roughly Fable 5.1) in a multi-agent Claude Code harness on the Prove2Me statement graph, following Darmon-Diamond-Taylor; 11 days; about 6B output tokens; occasional priority comments from Tianyi Peng.
3. 13M lines, 29,511 theorems in the final tree (30,300 on the platform), three standard axioms; comparator and nanoda checks; Buzzard compiled and checked it; earlier attempts without the platform failed; Vinogradov three primes in three days on consumer plans.
4. Proof much longer than needed and not Mathlib-ready; deep theorems only in the strength needed; no new mathematics; trust in the kernel and the statement.
5. Takeaway: autoformalization of large proofs is now feasible and may lighten refereeing.

The note matched closely.

#### Mathematical scope, checked against PROOF-PATH.md

- Reduction: exponent 4 and 3 from Mathlib (FermatLastTheorem.of_odd_primes, fermatLastTheoremThree); primes p ≥ 5 via Frey packages. Added to the note.
- Irreducibility: p ≥ 17 by Mazur's Eisenstein-ideal argument; p = 5 by descent in Z[(1+√5)/2]; 7, 11, 13 by Kummer's theorem for regular primes (flt-regular port) with PID proofs. The note's "descent argument and Kummer" was right but did not say which prime used which; fixed.
- Modularity: every semistable integral Weierstrass model with Δ ≠ 0 is modular in the a_ℓ-matching sense; Ribet only for the Frey representation; Langlands-Tunnell only the octahedral case needed. Note correct.
- Statement: elementary, n ≥ 3, positive naturals; FinalCheck derives Mathlib's FermatLastTheorem. Comparator checks identity with a challenge statement written with Mathlib alone. The note had attributed "matches Mathlib's own statement" to comparator (the post's wording); corrected to what README says each check does.

#### Edits made

1. Small exponents: which method for which prime; exponents 3 and 4 from Mathlib.
2. Checks bullet: FinalCheck derives Mathlib's statement; comparator compares against a Mathlib-only reference statement, checks axioms and replays the kernel.
3. Buzzard's soundness reply: he inspected the roughly 100 non-mathematical lines with Claude and found a convenience tactic (comment, 5 Sep 10:19).
4. Added his 12 Nov account (needed Anthropic's 96-core, 500 GB machine to compile).
5. Added the 16 Oct guest post's judgment: "although the accomplishment is impressive, this piece of AI-generated code probably has little ongoing value", set against the post's quoted Buzzard remark that such artefacts "are now robust enough to be built upon"; stated that I did not search for later reuse.
6. References for the two further Xena posts.

Length: post about 2,400 words plus a 17-page companion; note body about 2,350 words. Acceptable.

#### Quotes and numbers checked

All post numbers (11 days, 13M lines, 29,500/30,300, 6B tokens, 7%, over 5x Mathlib, Fable 5.1, two Tianyi quotes, Buzzard quotes, three-primes in three days) against the live post; companion (Day 1 = 7 Aug, 10:00:57 pm ET 17 Aug, 29,511, 10.5M, "chosen mostly by Claude", "not independently verified", "not yet in a form Mathlib would accept", "proved on prove2me, pending the independent re-check"); README (60,475 modules, 1,052,234 declarations, four nanoda patches, 5 h 32 min/153 GB, 14 h 46 min/230 GB, 106 + 23 files, "What no tool can check..."); Buzzard ("it checks out", "over 13.4 million lines", "tells us essentially nothing", "just faithfully follows ... adds nothing", Zulip errors comment). Italics in "*verification*" confirmed as the post's emphasis. All correct.

#### Sentence the authors would most object to

None materially wrong. Closest: "the comparator tool ... confirmed that the proved statement matches Mathlib's own statement" (the post's own claim, but not what comparator itself does); now precise.

#### Skeptic's strongest objection

The artifact is a one-off, unreadable 13-million-line proof of a theorem nobody doubted, with "little ongoing value" (guest post); the note now gives this view and the opposing one.

#### Panel

Interpretability skipped (no internals claims). Methodologist: one run, no repeated attempts; cost in tokens only; noted. Alignment: model is internal; "roughly comparable" model naming is the post's.

#### Pre-mortem

A reader takes "machine-checked FLT" to mean general formalizations of Mazur, Ribet and Wiles. The "special cases only" bullet and PROOF-PATH detail cover this.

#### Who verified, human contribution, novelty

Lean kernel, comparator, nanoda (README); Buzzard compiled and ran comparator and inspected non-mathematical code. Human: two priority comments; humans "wrote no mathematics and no Lean beyond the one-line statement" (companion, Section 1); 106 files adapted from human projects. Novelty "first complete computer-checked proof": consistent with Buzzard (the last theorem on Wiedijk's list).

#### Evidence-map items

Writer listed none. Agreed: no instruction text varied.

#### Dates

4 Sep 2026 confirmed; matches folder.

#### Not read

Lean Zulip threads on literature errors; DDT paper; Prove2Me full text; secondary coverage.

#### Contradictions with other pages

None.

formalizing-fermats-last-theorem	research-1	Batch 7 review: small-exponent routes and Mathlib inputs; comparator scope; Buzzard replies; Oct 16 Xena guest-post critique added


## llms-are-making-formal-software-verification-feasible

### Review memo: llms-are-making-formal-software-verification-feasible (W3)

**Verdict:** ship after fixes made.

#### Versions of record read

- Post (live, 22 Oct 2026, Frontier Red Team, 15-name byline) and its appendix PDF (6 pp, dated 22 Oct; the post links it at assets.claude.com, which the note now cites instead of a www-cdn path).
- theorem-labs/oss-verify-proofs at release commit 8f5f467 (22 Oct, "OSS Verify proofs 2026.10.0"): README, docs/statements.md, docs/origin.md, release.yaml (pins LPS commit f1006fe, confirmed). Also README at main (10 Nov).
- Google OSS-Fuzz projects/lzo/lzo_compress_target.c (read in full; last changed 7 Dec 2023).
- Wayback comparison not attempted after the bot block met on the FLT post.

#### Blind summary

1. Can LLMs make formal verification feasible for production software at scale?
2. With Theorem: OSS-Fuzz harnesses compiled to RISC-V become Rocq theorems over Theorem's RISC-V/Linux process semantics; Claude writes proofs; Rocq checks. Plus zlib on x86, a Python interpreter in Rust/Verus, and token-efficiency tasks.
3. 239 entry points in 123 libraries, about 180M lines of Rocq (about 1B written), typical proof about 600k lines; hundreds of bugs found and some patched; 99.95% CPython agreement on 1.7M programs; Opus 5.5 about 40% fewer tokens than Opus 5 to prove half of 36 tasks; shared workspace 17% fewer tokens.
4. Trusted base (semantics, statements, Rocq), static single-threaded musl RISC-V model, ASan's coverage, entry points only, reward hacking through patches; only a subset released.
5. Takeaway: verification will soon be as practical as fuzzing.

The note matched, with the scope issues below.

#### Theorem scope, checked

- Appendix theorem: for all inputs under 64 MiB and all memory layouts, neither binary faults, aborts or leaves the model, and both produce the same trace and end state. This does not exclude non-termination (the appendix itself explains that a loop and a crash both end the trace). The post's introduction says the programs "will always exit normally". Confirmed contradiction at the claim level: post (Introduction) vs appendix ("What our OSS-Fuzz proofs prove") and release README ("No proof in this release proves a halts statement, so none of them rules out a run that never ends"). Added to the note.
- Release README: agreement statements cover inputs on which the plain build stays within a memory budget (2 GiB ASan, 16 GiB UBSan) as a premise; the 64 MiB limit is the driver's (files of 64 MiB or more exit with status 2; statements.md). Added.
- LZO example (writer's suspicion 1): confirmed from the full OSS-Fuzz harness. The asserts check return codes and decompressed_len == size only; there is no byte comparison; the decompression check is skipped when compressed_len >= size; inputs are truncated to 1 MiB. The post's "the result is the same as the original" and "equivalent to proving the property itself", and the appendix's "round-trip correctly", are stronger than the asserted property. Stated in the note as the note's reading, with both locations.
- Python interpreter: the proved theorem is partial correctness ("Whenever the interpreter returns a result, that result is the one the formal semantics prescribes"). Added.
- Released subset: 60 entry points in 25 libraries at release (60/239, about a quarter, marked as our arithmetic in the draft); origin.md says Theorem wrote some proofs and adapted others from Anthropic's. By 10 Nov: 90 in 32 and 179 proved halting statements under their own premises. Added.

#### Edits made

1. LZO paragraph rewritten with the harness facts and the gap between asserted and described property.
2. Termination bullet: the post's "always exit normally" vs the appendix and README; driver-enforced 64 MiB; later repository growth and halting statements.
3. Python theorem's partial-correctness scope.
4. Unfound critique named (Cornford and Cross, 23 Oct, per secondary coverage; one search, not found).
5. Exploit-evals link described by its actual anchor (the opening sentence).
6. Appendix URL corrected; OSS-Fuzz harness reference added; summary carries the model and termination scope.
7. One banned word ("proves") removed from our prose.

Length: post about 4,400 words plus a 6-page appendix; note body about 2,750 words. Acceptable.

#### Numbers and quotes checked

seL4 2 vs 20 person-years; 239/123; about 180M lines; 600k typical; median 18,000 instructions; "Over the span of a few weeks"; about 1B lines written; 330k to 900k; about 1,400 files; cJSON a tenth (391-line entry, 630k-line proof); over half machine-emitted; 30 min to hours; about 20 MB underflow; 64 MB / 2 GB; CVE-2026-56132; 1 MB fuzzer cap; 17 tiers; 7 injected bugs, 5 survive tests; 1.7M programs, 99.95%; 36 tasks in three groups of 12; 283 to 2,491 instructions; 64-byte inputs; three attempts at 5M tokens; about 40%; 17%; 30 of 34; 110-line median spec vs 86 KB; MachCSL; footnotes 5, 6, 7 quotes; Limitations quotes. All correct.

#### Sentence the authors would most object to

None in the draft overstated the post; the risk ran the other way (the post overstates). The new LZO and termination sentences are the ones the authors might contest; both cite the post's own appendix, the release README and the OSS-Fuzz source.

#### Skeptic's strongest objection

The guarantee is about a model of a platform users do not run (static musl RISC-V, single-threaded), for one entry point, under budgets, without termination, and with partner-written proofs in the released subset, while the post's prose says "always exit normally". The note now equips the reader with each of these.

#### Panel

Interpretability skipped (no internals claims). Methodologist: 36-task comparison, three attempts each, no intervals; noted. Alignment: reward-hacking risk via patches is the post's own footnote 6; no audit results reported.

#### Pre-mortem

A reader cites "proved never to crash, and to round-trip LZO correctly" for x86 deployments. Addressed.

#### Who verified, human contribution

Rocq kernel; unnamed expert section in the appendix; no outside replication found. Humans set up the pipeline and penalties; Theorem wrote some released proofs.

#### Evidence-map items

Writer listed none directly; agreed. The incentive design (footnote 6) is described with no reported outcome; the Claude skill file was not evaluated. Not varied under control.

#### Dates

22 Oct 2026 confirmed; matches folder.

#### Not read

Cornford and Cross analysis (not found); MachCSL; LPS repository in detail; Mozilla hardening post; theorem.dev roadmap.

#### Contradictions with other pages

None.

llms-are-making-formal-software-verification-feasible	research-1	Batch 7 review: LZO harness checks length not bytes; termination not covered vs post's "always exit normally"; Python theorem partial; release scope and later growth


## making-claude-a-chemist

### making-claude-a-chemist (reviewer W5, batch new7)

**Verdict:** ship after fixes made.

**Version of record.** Kamber white paper, "How Claude performs on NMR prediction and structure elucidation" (13 pp., 5 June 2026; fetched myself to dl/new7-review/making-claude-a-chemist/wp.pdf, byte-identical to the writer's copy), rendered pp. 7-11 for Figures 2-9. Post (live page, fetched 13 Nov) for framing and limitations. Post and white paper agree on every number; the post alone has the "loop without committing" limitation and the claim that the preprints postdate the training cutoff. Date 5 June 2026 confirmed (post and PDF title page); matches vault folder. Source length: post about 1,500 words, white paper about 2,900; note now about 2,450 words.

**Blind summary.** (1) Can general Claude models match ChemDraw/MestReNova on forward 1H/13C NMR shift prediction, and do 1D inverse elucidation? (2) 20 compounds, 4 scaffold classes from 4 ChemRxiv preprints, locked in advance; 3 Claude models x 3 runs vs deterministic tools; Hungarian matching; 401 H / 225 C denominators; inverse: Opus 4.7 only, 15 problems, 3 attempts, up to 3 candidates; 7 dense problems given the starting-material SMILES. (3) Opus 4.7 1H MAE 0.079 (lowest), 13C 1.37 vs MestReNova 1.48; J within 0.5 Hz 80-84% vs 26-35%; inverse 8/8 at 3/3, dense 4 at 3/3 and 3 at 2/3. (4) Small n, single author, no peer review, unequal coverage (MestReNova 267/401), hint needed for dense targets. (5) Opus 4.7 "as good as or better than" the tools on average and makes 1D elucidation "tractable". The note matched this; it added nothing I had missed except the post-only limitation, which it had.

**Edits.**
- Preprint dates: replaced the white paper's year-only list with Crossref posting dates (21, 22, 27 April 2026; Strong et al. 7 March 2025), labeled as our check; the pairing of Strong et al. with the spiroketones marked as our inference.
- Training-data bullet: March 2025 preprint stated; added that recency addresses contamination, not the "selection bias" the post names (the white paper handles selection bias by locking compounds).
- Quoted the post's "so as to avoid selection bias" where the cutoff claim is reported.
- Hint condition: "after the paper had found it was needed" (unsupported timing) replaced with "on the paper's statement that these scaffolds 'required' it".
- MestReNova tolerance share: "likewise computed over the full 401" (stated as fact) relabeled as our reading, with the 67% cap arithmetic.
- Cut a sentence restating the post's J-coupling summary.

**Sentence authors would most object to.** Before: "The decision to add the hint was made per problem ... after the paper had found it was needed". After: the paper's own word "required", attributed.

**Skeptic.** A single Anthropic chemist chose, transcribed and scored 20+15 compounds for a model the company sells, with unpublished prompts and no code or data release. The note gives the reader all of these facts.

**Roles skipped.** Interpretability (no internals claims). Alignment: threat model n/a; "later work" checked (claude-accelerates footnote 9 cites this post).

**Pre-mortem.** A reader cites "after the training cutoff" as a contamination guarantee; now corrected with the March 2025 date.

**Checked.** Figure 2 MAEs (all 10), Figure 4 tolerance shares (10) and win rates (11.7, 8.0, 5.3), Figure 7 multiplicity (85/83/78/54 with 33% missing/41 with 42% lenient), Figure 8 J (80-84 vs 26-35; n 82/79/90/23/31; 33 anchors), 12.4 Hz in 5/31, NH 6.8-7.9 and 10-13 ppm, carbonyl bias, Figure 9 and p. 11 Q-lists, 42/45 arithmetic, 401/225/267, all quotations. Writer's "most compounds" discrepancy: confirmed as worded (8.0/20 = 40% is a plurality, Figure 4 bottom vs p. 6 text); the note gives both readings, which is the right strength.

**Not verified / not read.** Prompts unpublished; the four preprints (only Crossref metadata read); no outside commentary found or searched beyond Crossref.

**Evidence-map items, verified.** Writer listed none; I agree (task inputs, not governing text).

**Contradictions (collection page, evidence map, other notes).** None found.

making-claude-a-chemist	research-1	new note reviewed (W5): preprint dates from Crossref (one March 2025), hint-timing claim softened, inference labels


## teaching-ai-to-build-scientific-models

### teaching-ai-to-build-scientific-models (W6 review)

**Verdict:** ship after fixes made.

**Version of record read.** Live post (fetched 13 Nov 2026; "Published Nov 6, 2026", matches vault folder 2026-11-06); post figure image "Building models by searching the space of all models" (fetched, read: clusters Na,K,L 41%; Na,K,L,M 39%; Na,K,M 11%; Na,K 9%). Wahl et al., ICML 2026, PMLR 306:124224-124278 (PMLR site PDF link returned a bot page; fetched the PMLR GitHub asset, sha256 15981b17..., identical to the writer's copy; 55 pp): Sections 3-5, Appendices A, D.2, F.4-F.6, G.1-G.2, H.1 task prompt read; rest of H skimmed. arXiv:2602.18266 history: v1 20 Feb, v2 24 Jun 2026. Footnote-2 papers: arXiv:2607.17540 (Mishra-Sharma) and 2608.09696 (Murphy) title/author pages only. Hodgkin-Huxley 1952: PMC and Europe PMC PDFs blocked (bot pages); not read, the note keeps "not checked".

Source length: post about 3,000 words plus a 55-page paper; note body about 2,580 words.

**Blind summary.** (1) Question: what does a scientist get from model building if AI can fit models fast? (2) Method: an essay using Hodgkin-Huxley to split modeling into building, constraining, interpreting; reviews SBI and LLM model-discovery agents; cites the authors' own work in footnote 2. (3) Results: none of its own; one illustrative figure with shares 41/39/11/9%; 100,000 simulations for HH (linked paper); fly connectome 124,635 cells. (4) Limitation stated by the authors: such systems mostly tested on rediscovering known models; evidence on unknown answers "sparse". (5) Takeaway: AI should deliver a distribution over models, with what failed, not a single best fit. The note matched, plus a full account of the ModelSMC paper.

**Edits.**
- Summary and intro: the post does not present ModelSMC as "its method"; now "the approach it describes is developed in" the paper, and the post neither names ModelSMC nor reports its results.
- Restored the post's hedge: machines have "arguably" made the most progress in constraining; interpretation quoted.
- 100,000 simulations: attributed to the post (it linked an eLife paper), not to the paper.
- Figure: added cluster labels; stated the shares are not in the paper (base model 0.7% of particles there).
- F.5: the 75.0/14.9/5.5/2.4/0.7% are particle counts, not posterior weight; "M-type family alone" first in 9 of 10 seeds (Fig. F-2).
- Section 4.5 "lowest weights": the writer's "hard to reconcile" replaced by the confirmed reading: the text calls the plotted negative log marginal likelihoods "weights", so "lowest" means best; consistent with the ranking.
- Ablations: default has ten seeds, variants five (Appendix F.6).
- Prompts section: added the task prompt's content (two channel slots; tonic spiking; avoid bursting channels) and, labeled as the note's reading, that this narrows the search; the reduced-prompt ablation compares only best fit.

**Sentence the authors would most object to.** Before: "its method is the authors' ModelSMC paper". After: "the approach it describes is developed in the authors' ModelSMC paper".

**Skeptic.** The essay's case for model distributions rests on the authors' own method, whose headline table shows a simpler single-particle baseline fitting better on every task and whose family analysis was labeled by an LLM without human check, all on tasks with known answers. The note reports each of these; equipped.

**Roles skipped.** Interpretability: not about model internals. Alignment: no threat model; checked for later work (none).

**Pre-mortem.** A reader takes the 41/39/11/9% figure, or the 75% M-type share, as posterior evidence; the note now labels the figure as illustration and the shares as particle counts.

**Checked.** Post quotations: "simply knowing ... did not work", "arguably made the most progress in constraining models", "the hardest to hand over to AI", "perhaps 100,000 times for a model like Hodgkin-Huxley", "So far, these systems ...", "Evidence that they work on problems with no known answer is sparse" (italic "no" confirmed in HTML), "improvement was not considered to be worth the additional complication", "All models are wrong but some are useful."; numbers three weeks, 1951, 1963, >100,000, 124,635, six systems in footnote 1, three papers in footnote 2; acknowledgments (Balwit, Chivers, Mishra-Sharma). Paper: Table 1 and G-1 (all medians and kidney intervals non-overlapping: 42.85 [41.54, 45.62] vs 36.54 [34.95, 38.31]); "comparable" (4.2); ~80% (4.1/G.1); four scenarios x five time points (4.3); 10 Allen mouse-cortex recordings (F.4.1); 1,445 particles and counts (F.5); 9 of 10 (F.5/F-2); Table 2 values; Sonnet 4.6 / GPT-5 mini (App. A); "primary contribution is methodological", "depends on the application" (5); limitations (5); API credits acknowledgment; "while maintaining model parsimony" (H.1).

**Writer's suspected discrepancies.** (1) Figure shares not in paper: confirmed. (2) N=1 baseline best on all three medians vs "comparable": confirmed as the note's reading of Table 1. (3) "lowest weights": resolved as terminology, not a contradiction (see edits). (4) Default interval [255.05, 262.03] (Table 2) vs [255.05, 260.50] (Table G-1), both stated as ten seeds: confirmed internal inconsistency; does not affect a result the note reports; memo only.

**Not read.** H&H 1952 (blocked); eLife 2020 SBI paper; footnote-2 papers beyond title pages; ModelSMC GitHub repository. No critique search was run in this review; the writer reports none found, and the note says none was read.

**Evidence-map items, verified.**
- Wahl et al. 2026, Section 4.6 / Table 2 / Appendix F.6: reduced ("minimal") task prompt vs full prompt on Hodgkin-Huxley; 262.18 [249.96, 282.15] (5 seeds) vs 256.00 [255.05, 262.03] (10 seeds); paper: no significant degradation. Corrected: default had ten seeds, not five. Text varied under control (one task, small n, best-fit metric only); a task prompt for code proposals, not principles governing behavior.
- Added: Appendix H.1 task prompt steers channel choice (avoid bursting channels); described, not varied.
- Post itself: none.

**Dates.** Post 6 Nov 2026 = vault folder. Paper: arXiv v1 20 Feb, v2 24 Jun 2026; PMLR PDF created 30 Jul 2026.

**Contradictions (collection page / evidence map / other notes).** None; neither slug appears on the collection page or evidence map. No existing note shown outdated.

**Tests.** test_search 604 articles, 0 failures; test_parity 1860 queries, 0 differ; checks.py CHECKS OK (em-dash warnings only in other notes).

teaching-ai-to-build-scientific-models	research-1	W6 new7 review: attribution of ModelSMC to the post softened, hedge restored, particle counts vs weights, Sec 4.5 wording resolved, seeds and task-prompt steering added


## using-claude-science-to-map-the-sky-in-uv-light

### using-claude-science-to-map-the-sky-in-uv-light (reviewer W5, batch new7)

**Verdict:** ship after fixes made.

**Version of record.** The post (live page fetched 13 Nov; h1 "The missing map of the sky"; published 8 Oct 2026, matches vault folder) and the map page menard.pha.jhu.edu/uvmap/. Live map page: Cloudflare block on my one attempt (not worked around). Read through Wayback id_ captures fetched myself: 20261010154619 (sha256 733b5766...45d7, 49,144 bytes, map dated 16 Sept 2026) and 20261021070444 (sha256 908e053d...1f79, 164,961 bytes, map dated 14 Oct 2026); identical hashes to the writer's copies. The 42-page draft paper (docs/uvsky_paper_DRAFT_2026-10-14.pdf) was not read: site blocked, and the Wayback CDX service was "Temporarily Offline" when I tried, so I could not confirm the writer's "not archived". Source length: post about 1,500 words, map page about 3,700; note about 2,330.

**Version differences (map page).** 10 Oct capture lists H I among the prediction templates (build-up step 3); 21 Oct lists HI4PI as "Consistency check only; not an input". 10 Oct: "the first detailed version with no holes in it"; 21 Oct drops that sentence. Both carry the 12-14% figure and the no-peer-review statement. The map page adds Santa Fe Institute to the author's affiliations.

**Blind summary.** (1) Build a complete all-sky UV map as a teaching resource with Claude Science agents. (2) Gather GALEX (38,000 pointings, about two-thirds of sky), Swift, FIMS/SPEAR, TD-1; clean, cross-calibrate, merge; fill gaps with a model relating UV to other wavelengths; add Gaia stars. (3) Map with provenance and uncertainty layers; hidden-patch test "within about 10%" (post) vs 12-14% filled-sky error (map page); a human caught a footprint artifact agent review missed twice. (4) About a third predicted, not measured; no peer review; validated by the building system. (5) Claude makes backlog projects affordable. The note matched and went further (map-page detail).

**Edits.**
- Marked "therefore refers to detailed imaging" as the note's reading.
- Added our arithmetic: 0.047 dex is about 11%, 0.057 dex about 14%.
- "no archived copy exists" changed to "no archived copy was found" (unverifiable while the archive was offline).
- Residual footprints: added that the map page's caveat is an edge-to-center falloff of 2 to 7% in post-May-2010 near-UV fields, not the post's field-to-field level offset, so post and page need not conflict (our reading). Spelling "center".

**Writer's discrepancies.** 10% vs 12-14%: confirmed as two figures from two documents; the note states it cannot resolve them, correct strength. Inpainting ("trained on millions of photos") vs "ordinary statistical regression ... not an image generator": confirmed, both locations. "Circles were gone" vs "remain at the few-% level": not a contradiction once read (different artifact); note now says so.

**Sentence authors would most object to.** Before: "no archived copy exists" (asserted absence). After: "was found".

**Skeptic.** "First complete map" is the author's own claim, filled from dust/Hα/starlight templates and validated only by the system that built it. The note quotes the page's own "nothing here has been peer-reviewed by humans yet" and the provenance warnings, and gives Murthy 2014 (abstract read in full) as earlier partial work.

**Roles skipped.** Interpretability (no internals claims).

**Pre-mortem.** A reader quotes "within about 10%" as the map's accuracy; the note sets it beside the page's 12-14% and the 0.047/0.057 dex.

**Checked.** All post numbers (38,000; two-thirds; a third; 10%; 100 million; dozen versions; several days; two review rounds), map-page numbers (64/76%; 81%; 28/27%; 12-14% and 0.05-0.06 dex; about 5%; 0.047/0.057/0.08 dex; 45 to 12%; 118.9/119 million; 90 features; six-fold CV; 2-7% after May 2010; dates 16 Sept/14 Oct), all quotations, Murthy abstract "over the entire observed sky".

**Not read.** Draft paper; news coverage the writer mentions.

**Evidence-map items, verified.** None listed; agree.

**Contradictions.** None found.

using-claude-science-to-map-the-sky-in-uv-light	research-1	new note reviewed (W5): inference labels, dex-to-percent arithmetic, footprint caveat clarified, archive claim softened


## Final check

### Batch 7 (Claude for science): final check

Worktree `wt-lib-new7`, merged with origin/main before the pass (already up to date).

#### Scope

Ten reviewed notes (normal checker work), six findings reports written under the owner's decision of
13 November 2026, one slug listed only (how-claude-designed-protein-binders-against-scorpion-neurotoxins,
draft removed by the writer; the file deletion was already staged).

#### Spot-checks on the reviewed notes (three each, 30 total)

All passed against the sources in `dl/new7-review/` and the posts fetched to `dl/new7-check/`.

- claude-can-design-electronic-prototypes: PCB Gym 69% against 25% (post); 83.5% present in the system
  card alongside 75.4, 36.3 and 44.4, so the with-tools reading holds; the OpenAI post's 0.875 against
  0.594 for GPT-6 Astra, verbatim there.
- claude-computes-a-nine-loop-amplitude: Zenodo 22800071 title, creators He, Jing and Li, date
  2026-09-17; data-page figures 1,014,476 / 3,821 / 99.62% and 107,053 / 3,401; the "about 0.4%" in the
  limitations bullet was unsourced as written and is 3,821 of 1,018,297 = 0.375% (edited, below).
- claude-improves-a-lower-bound-for-riemann-zeta-zeros: 2 - R = 0.67250 and (3 - R)/2 = 0.83625 for
  R = 1/2 + (1/sqrt 2) cot(1/sqrt 2), recomputed; PRZZ's 0.417293 and 0.407511 in their own paper;
  referee credences in the 95-page account (X: lemma "at least 0.99", "2/3 unconditionally" overall
  about 0.4; Y: 0.93 for the claim given the one-half theorem's analytic input), exactly as the note
  splits them.
- claude-shaped-science: 30 integrals = 15 reproductions + 15 new (post); 4,452 replication packages;
  6,072 languages in AccStack.
- designing-more-efficient-quantum-circuits-with-claude: the paper's "seven of the eight"; 665 qubits
  for the 35-entry case (post); the 12.4% history-stack figure.
- formalizing-fermats-last-theorem: 11 days, 13 million lines, 29,500 and 30,300 in the post with
  29,511 in the companion and README; "about six billion output tokens"; Buzzard's "it checks out"
  (4 September blog) and the 16 October guest post's "probably has little ongoing value", both verbatim.
- llms-are-making-formal-software-verification-feasible: 239 entry points in 123 libraries and "always
  exit normally" in the post; the release README's "No proof in this release proves a halts statement,
  so none of them rules out a run that never ends"; 60 entry points in 25 libraries at release against
  90 in 32 on 10 November.
- making-claude-a-chemist: 0.079, 1.37 and 1.48 in post and white paper; eight simpler targets
  (Q1 to Q5, Q9, Q10, Q14) against seven denser ones, with the white paper's own word "required" for
  the starting-material anchor; the 401, 225 and 267 denominators.
- teaching-ai-to-build-scientific-models: 124,635 cells; "Evidence that they work on problems with no
  known answer is sparse" verbatim; Table 1 medians 42.85 against 36.54.
- using-claude-science-to-map-the-sky-in-uv-light: 38,000 pointings; the map page's quoted sentence on
  a typical filled-sky error of 12 to 14% (0.05 to 0.06 dex) against about 5% for photographed sky,
  verbatim; 0.047 and 0.057 dex are 11.4% and 14.0% recomputed, matching the note's "about 11%" and
  "about 14%".

#### Findings reports (six)

Checked only as the addendum directs. The "Not reviewed" paragraph is identical to the agreed wording
and is the first paragraph in all six. Every number in each body appears in the live post (14, 20, 14,
14, 11 and 24 distinct numbers per note), and every quotation matches the post. Nothing goes past the
post's own summary level: no sequences, structures, target sites, design methods, protocols or
conditions. No held slug is linked; the scorpion post is linked from nothing.

#### Edits made

1. claude-computes-a-nine-loop-amplitude, "Verification so far": "about 0.4% of the main symbol
   representation's coordinates are known only modulo two primes" became "3,821 of the main symbol
   representation's 1,018,297 nonzero coordinates, about 0.4% (our arithmetic), did not reconstruct to
   certified rational numbers and are known only modulo the primes". The figure was right but unsourced
   and read as if it were the 3,401 coefficients compared modulo two primes.
2. claude-improves-a-lower-bound-for-riemann-zeta-zeros: blank line inserted before "## Who checked the
   result", which ran straight on from a list.
3. Em-dashes removed from the six findings reports (21 occurrences), with the "How it connects" bullets
   rewritten as sentences to match house form. None occurred inside a quotation.
4. British spellings in the six findings reports changed to American: behaviour, favour, modelling
   (twice), programme (five times), tumours, reanalysed, analysing.
5. paving-the-way-for-ai-agents-in-biology: the Karpathy quotation's closing comma moved outside the
   quotation marks, since the post's sentence ends in a period.

#### Collection page

Added "## Thread: Claude for science" to `app/content/library/anthropic-research.md`, after the cyber,
CBRN and dangerous-capability thread and before the opinions thread. The intro is 153 words: what the
thread covers, the June to November 2026 span, the six findings reports marked "(not reviewed)" with
one neutral sentence on why, the listed-only entry, and links to introducing-our-science-blog and
long-running-claude-for-scientific-computing. Seventeen entries in date order, one sentence each; entry
12 is the scorpion post as plain text with its title, date, "listed only, not reviewed" and the post
URL. No batch slug appeared on the collection page or in the evidence map before this pass, so there
was nothing to reconcile, and the evidence map cites none of these notes.

#### Ledger line for a page outside the batch

anthropic-research	research-1	Batch 7: added the Claude for science thread (17 entries, six marked not reviewed, one listed only)

#### Ledger lines for the six findings reports (for the coordinator)

The ledger does support a free-text note, but `docs/review-ledger.tsv` is out of bounds for this pass,
so the lines are listed here rather than added. Verdict `pass` for each:

paving-the-way-for-ai-agents-in-biology	research-1	findings report, not reviewed (owner decision 2026-11-13)
how-claude-is-uplifting-biomolecular-modeling	research-1	findings report, not reviewed (owner decision 2026-11-13)
investigating-vault-particles-with-claude	research-1	findings report, not reviewed (owner decision 2026-11-13)
early-progress-on-accelerating-drug-development	research-1	findings report, not reviewed (owner decision 2026-11-13)
claude-discovers-a-novel-enzyme-system	research-1	findings report, not reviewed (owner decision 2026-11-13)
claude-accelerates-protein-design-and-analytical-chemistry	research-1	findings report, not reviewed (owner decision 2026-11-13)

The ten reviewed notes' ledger lines are at the end of their own memos.

#### Style and tests

No em-dashes, banned words, nested lists, British spellings or dead links in any batch note or in the
new thread section; blank lines around headings and between paragraphs. The one em-dash left on the
collection page is inside a cited title (the Anthropic and OpenAI pilot evaluation).

checks.py: pages 618, bad none; assets 629, none missing; no unexpanded visuals, control characters or
quoted titles; CHECKS OK. test_search 604 articles, 0 failures. test_parity 1,860 typed queries,
0 differ. The em-dash warnings are all pre-existing files outside the batch.

Nothing committed.

#### For the owner

- The six findings reports and the listed-only entry ship as decided. The scorpion post has no note;
  its collection entry carries the post's own title, date and URL.
- The nine-loop note's "about 0.4%" was the only numerical claim in the batch that could not be traced
  as written; it now carries its two source numbers.

#### Hand-offs

`new7-emap-items.md` (eight items from five reviewed notes; the findings reports contribute none) and
`new7-constitution-items.md` (none).


