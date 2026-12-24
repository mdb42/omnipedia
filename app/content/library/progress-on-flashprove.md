---
title: Progress on FlashProve: new features and improved efficiency
summary: A December 2026 post and repository release (FlashProve 0.20.0) updating Anthropic's zero-knowledge prover for model inference, adding a variant that hides the model's architecture within a declared class, proofs that committed safeguards ran, 10-bit, 12-bit and bf16 weights, contexts up to 256k tokens and a Rust verifier proved in Lean to accept only what the Lean verifier accepts; the post reports up to 3,680 tokens per second per H100 on Llama 4 Maverick at an estimated 3 to 5 times vLLM's prefill cost, against 110 tokens per second in the November release, while a proof now bounds a divergence score rather than certifying an exact token, and the protocol, mostly designed and written by Claude, has had no independent security audit.
tags: provable inference, zero-knowledge proofs, zkSNARK, formal verification, Lean, model weights, architecture hiding, safeguards, security, Frontier Red Team
parent: anthropic-research
date: 2026-12-17
authors: Alex Allain, Alessandro Chiesa, Miranda Christ, Rahul Dalal, Giacomo Fenzi, Ben Mayer, Roy Rinberg (lead author), Guy Weissenberg (Anthropic, EPFL, MIT, StarkWare, RESI; Anthropic Fellows Program)
source: https://www.anthropic.com/research/progress-on-flashprove
---

Allain, Chiesa, Christ, Dalal, Fenzi, Mayer, Rinberg and Weissenberg (Anthropic with EPFL, MIT, StarkWare and RESI; post of 17 December 2026 and repository version 0.20.0) update FlashProve, the zero-knowledge prover for model inference that Anthropic released in November. The release adds proofs that hide a model's architecture within a declared class, proofs that a committed safeguard ran on a request and reply, 10-bit, 12-bit and bf16 weights, and contexts up to 256k tokens. On Llama 4 Maverick the post reports up to 3,680 tokens per second per H100 (prompt and reply, proved in one pass) at an estimated 3 to 5 times vLLM's prefill cost, against 110 tokens per second before. The guarantee is weaker than an exact match: a proof bounds a divergence score, so close variants of a model can pass. The authors say Claude designed and wrote most of the protocol and code; Lean proofs cover the protocol and a Rust verifier's core, and no independent security audit has been done.

The post, "Progress on FlashProve: New features and improved efficiency" (about 9,000 words, nine numbered sections and six footnotes), was published on 17 December 2026 under Anthropic's Frontier Red Team. The page records an update on 22 December 2026 that added a sentence to Section 3 crediting VerInf's earlier work on the mismatch between floating-point inference and integer proofs. The authors are listed alphabetically, with Roy Rinberg marked as lead author; the affiliations are those of the [[progress-on-provable-inference|November release]] except that Rahul Dalal is now listed as Anthropic. The code is in the FlashProve repository at commit cb71ef0 ("FlashProve 2 (0.20.0)", 18 December 2026 UTC), followed the same day by commit c0b9013; its README calls it "Released as research: it isn't maintained, and takes no contributions" (Apache 2.0 with exceptions). This note follows the post, and the repository's README and RESULTS.md at c0b9013, read on 23 December 2026. No new technical report accompanies the release.

## What the release adds

- **Architecture hiding** (Section 4). The provider declares a class of architectures in FlashCard, a domain-specific language with attention, feed-forward, mixture-of-experts and state-space (Mamba) blocks and upper bounds on layer counts and sizes. The commitment and proofs are designed to hide which member of the class is used. The worked example is a class of 2^108 members containing Llama 4 Maverick and NVIDIA's Nemotron 3 Super. The technique extends the November release's way of hiding which expert ran: the provider commits to binary selector vectors, and the verifier checks the largest allowed model with absent parts multiplied by zero. The Lean proofs cover the protocol only; the post states that replies, their scores, safeguard results and timing "can still be used to identify the model."
- **Proof of safeguards** (Section 5). The provider commits to a safeguard, either a linear probe on activations or a model-based judge, and fixes in advance which results are revealed; the proof shows that the committed safeguard produced those results on the request and reply. The safeguards in the repository "are placeholders," and a proof "confirms that the committed safeguard ran, but not how effective it is."
- **Three protocol variants** (Section 2). A fast variant commits to 10-bit integer weights with a public architecture and some public summary statistics "enough to fingerprint the model"; an architecture-hiding variant uses 12-bit weights; a bf16 variant commits to the released weights and computes each sum of products exactly before rounding once, a rule that differs from GPU arithmetic and that the post calls "a research proof of concept."
- **Longer contexts.** Up to 8k tokens per request in short mode and up to 256k (fast variant) or 128k (the other two) in long mode, where one proof covers about 128k tokens.
- **A proved fast verifier** (introduction and Section 8). Beside the Lean verifier, a Rust verifier whose core logic is proved, through the Aeneas translation tool, to accept only what the Lean verifier accepts; "surrounding code and low-level speed optimizations are tested but carry no such guarantee." It also compiles to WebAssembly for browsers.

The post describes the efficiency gains as coming from a changed protocol (Section 6): the computation trace is written in bits, most bits are committed through short random checksums with a sampled-column check rather than encoded in full, and a one-time indexer gives clients a short verification key.

## What a proof now guarantees

The November release proved that the next token after a prompt was the integer model's greedy choice. The new release takes whole replies from an unmodified vLLM, greedy or sampled from a seed fixed in advance, and produces a proof of an upper bound on their Divergence-From-Reference (DiFR) score, a capped sum of logit gaps between the token sent and the token proved inference would choose (Section 3). The client compares the average score over a group of replies with an empirically chosen threshold. The post states the consequences:

- A proof "does not guarantee a token-for-token match," and an attacker "could still steer outputs in subtle ways while remaining close to the proved inference" (Sections 1 and 3).
- Confidence about which model was served requires proofs over many tokens and varied prompts. Replies from a 4-bit version of Maverick checked against the committed 10-bit version "generally passed" on English text, while replies from an entirely different model "almost never did" (Section 1). The post reports no rates for either test.
- The bound limits how much information a compromised server can hide in its choice of tokens, to the logarithm of the number of passing replies (Section 1).

The opening describes a proof "that its replies are consistent with the model it committed to in advance, without revealing information about the weights." Against the design: "consistent" means the DiFR bound above; soundness holds in the random oracle model, for verifier programs from the authors' trusted Lean generator; footnote 1 assumes "some external check" ties a commitment to a real model, since pathological weights would let any greedy token stream pass; the recomputation server is run by the provider; and zero knowledge is proved for the idealized protocol, not the GPU code (Section 8). The fast variant also makes public summary statistics of the weights "enough to fingerprint the model" (Section 2), which RESULTS.md at c0b9013 counts as "over 400,000 numbers fitted to them."

**Deviation from native inference** (Section 3, Figure 4). Measured as the largest difference in any token's probability between vLLM's bf16 distribution and each variant's, the 99.5th percentile falls from 0.64 at 4 bits to 0.22 at 10 bits, against 0.19 for vLLM recomputing its own replies on a second server. The post adds that "These results come from a single run on a single model," that code can fare worse, and that the grey baseline depends on the deployment. It states that it cannot rule out models built to misbehave at 10 or 12 bits.

## What it measures

All figures are for Llama 4 Maverick and come from the post's table in Section 2; the post gives no run counts or intervals for them.

- **Prover speed.** At 1k-token requests: 3,680 tokens per second per H100 for the fast variant (344 requests per proof), 2,900 for architecture hiding (288) and 852 for bf16 (104). At 128k: 430 and 321 tokens per second, one request per proof. The fast variant falls to 247 tokens per second at 256k. The post's "up to 30x" compares 3,680 with 110; the ratio is about 33 (our arithmetic).
- **Overhead against vLLM prefill.** 3 to 5 times for the fast variant at 1k, 4 to 7 for architecture hiding, 12 to 22 for bf16, and 18 to 24 and 24 to 33 times at 128k. The post calls the figures "relatively optimistic": on synthetic loads the fast variant took 6 to 16 times vLLM's serving time for chats and 160 to 190 times for long agent sessions, since requests are padded and chat history is proved again at each turn.
- **Client costs.** One-time downloads of 6 to 15 MB, proofs of 23 to 47 MB, and verification in 0.3 to 0.6 seconds on one CPU core at 1k tokens (0.7 and 0.9 seconds at 128k in the table); RESULTS.md gives proofs of at most 23.2 to 23.9 MB at 1k.
- **Architecture hiding's cost.** About 21% fewer tokens per second and about 16% fewer requests per proof than the fast variant, a comparison the post calls "not exact" because the runs also used 12-bit weights. Nemotron 3 Super runs at about 80% of Maverick's speed per GPU.
- **bf16 in long mode** reports 534 tokens per second at 16k against 374 at 8k because long mode rounds products to a fixed precision (footnote 2); in long multi-turn chats the prover "often falls back to a much slower method," and fell back on over half of test batches at 128k in one run. The verifier can see a fallback, which reveals at most one bit.

## Comparison with the November release

The post's table and Section 2 restate the first release's figures in a form that differs from the [[progress-on-provable-inference|collection's note on that release]]. Both readings can be reconciled with the first release's own text, as follows.

- **Batch size.** The new table gives the earlier release a batch size of 1, defined as "how many requests share one proof," and Section 2 says it "produced one proof per request rather than per batch." The November post and technical report describe batches of 24 requests proved together, with the weight commitment opened once per batch, while "each client receives only its own part of the proof plus the shared part" (report, Section 5.4), an 18.78 MB proof per request. The earlier note's "batches of 24" counts requests proved together; the new table's 1 counts requests per proof file.
- **Overhead.** The November post gave "~70-95x," and its report gave about 72 times vLLM's prefill of the same 24 requests (66 to 77 across runs) and about 94 times vLLM at the highest load tried. The new table gives "94–170x." Section 2 explains that a faster vLLM configuration for high load (pipeline instead of tensor parallelism) raises the high-load figure "from 95 to about 170." The table's range thus runs from the old high-load figure to the re-baselined one and omits the old low-load figure of about 72; the post's text rounds 94 to 95. The old figure of 94 and the new figures of 3 to 5 were measured against different vLLM setups, and the new release ran the prover on eight H100s rather than one.

## Trust in Claude's work

Section 8 states that the protocol and implementation "were largely designed and written by Claude under human direction," with the protocol's structure and many ideas from Chiesa, Fenzi and Weissenberg, and that "AI agents ran the tests and code audits below, and there has been no independent security audit." Its account of what is covered:

- **Soundness** is proved in Lean in the random oracle model for the stated score and safeguard results, and the Rust verifier's core is proved to accept only what the Lean verifier accepts, for verifier programs produced by the authors' "trusted Lean generator."
- **Completeness** is proved for an idealized Lean prover (except long-context bf16, which can refuse a batch); the GPU prover "is tested, but not proved."
- **Zero knowledge** is proved for the idealized protocol, not the GPU code. Tests found "no clear leaks"; in one of 15 checks at 128k tokens a classifier told two models' proofs apart slightly better than chance, which the post attributes "most likely" to luck.
- **Fiat–Shamir.** The post adds a risk it says the first release did not consider: a protocol secure in the random oracle model can be insecure with a concrete hash, and an optimizing coding agent might find such a protocol. It concludes that "AI-generated cryptographic protocols should not be trusted based only on Lean ROM-based security," and footnote 6 says AI agents "have scanned only parts" of the Lean definitions, parameters and generator "and found no break."

The README at c0b9013 is more qualified still: it states that the GPU prover and planner "are only tested," that few runs stand behind each key, and that the statements must be audited for Fiat–Shamir breaks "which Lean's checks don't do, or their author trusted." This note read the README and RESULTS.md, not the Lean proofs or the audit tool.

## Limitations and open questions

- **The guarantee is closeness, not equality.** A DiFR bound leaves room to steer outputs, and a 4-bit model passed checks against the committed 10-bit model on English text (Sections 1 and 3).
- **Single-run measurements.** The deviation results come from one run on one model; the speed table gives no intervals or run counts, and the overheads depend on a vLLM baseline that the post itself re-tuned between releases.
- **Architecture hiding is partial.** Replies, scores, safeguard results and timing can identify a model, the class is limited to supported blocks, and the GPU prover's hiding is tested, not proved (Section 9).
- **Safeguard proofs show execution, not efficacy**, and the repository's safeguards are placeholders.
- **No independent audit** of the protocol, Lean statements or code; the checks reported were run by AI agents (Section 8).
- **Interest.** The November post presented the system as serving a goal in Anthropic's Frontier Safety Roadmap; it was largely written by Claude, and the post reports the authors' own measurements.

## Research questions

1. **How well does the DiFR threshold separate a substituted model from the committed one?** Pass rates for quantized, fine-tuned and distilled variants of the committed model, across languages and code, at the thresholds clients would use, would show how much substitution the bound excludes.
2. **What does proving cost under real traffic?** Overhead measured on logged chat and agent workloads against a tuned serving baseline, with repeated runs, would test the 3 to 5 times figure against the 6 to 190 times the post reports for synthetic loads.
3. **How much does architecture hiding hide in practice?** Attempts to identify the class member from replies, scores and timing, the channels the post leaves out of scope, would measure the residual leakage.
4. **Can an independent audit find a Fiat–Shamir or specification break?** An outside audit of the Lean statements, parameters and generator, the parts footnote 6 says were only partly scanned, would test the post's caution about AI-written protocols.
5. **Can a proof show that a safeguard is effective, not only that it ran?** Pairing safeguard proofs with committed evaluations of the safeguard, one of the post's "proofs of evaluation," would show whether the two can be tied together.

## How it connects

- [[progress-on-provable-inference|Progress on provable inference for large language models]] (November 2026) is the first release; this post revises its overhead baseline and redefines batch size, as set out above.
- [[confidential-inference-via-trusted-virtual-machines|Confidential Inference via Trusted Virtual Machines]] describes Anthropic's hardware-based approach; the November post called software proofs and trusted hardware "complementary." The connection to this release is the note's.
- [[a-toy-evaluation-of-inference-code-tampering|A Toy Evaluation of Inference Code Tampering]] studies one threat the proofs address, tampering with inference code. The connection is the note's.
- [[llms-are-making-formal-software-verification-feasible|LLMs are making formal software verification feasible at a much larger scale]] reports another large Claude-written body of machine-checked proofs. The comparison is the note's.

## References

- Allain, A., Chiesa, A., Christ, M., Dalal, R., Fenzi, G., Mayer, B., Rinberg, R., and Weissenberg, G. (2026, December 17; updated December 22). Progress on FlashProve: New features and improved efficiency. Anthropic. https://www.anthropic.com/research/progress-on-flashprove
- Anthropic. (2026). FlashProve, version 0.20.0, commit cb71ef0 (18 December 2026) and commit c0b9013 (18 December 2026). https://github.com/anthropics/FlashProve. README.md and RESULTS.md read at c0b9013.
- Rinberg, R., Allain, A., Chiesa, A., Christ, M., Dalal, R., Fenzi, G., Mayer, B., and Weissenberg, G. (2026, November 2). Progress on provable inference for large language models. Anthropic. https://www.anthropic.com/research/provable-inference
- Rinberg, R., et al. (2026, November). FlashProve: an open-source library for provable inference. Technical report, 23 pages. https://www.anthropic.com/document/flashprove-technical-report. Sections 5.4 and 6 read for the comparison.
- Karvonen, A., Reuter, D., Rinberg, R., Marks, L., Garriga-Alonso, A., and Warr, K. (2025). DiFR: inference verification despite nondeterminism. arXiv:2511.20621. Cited in the post; not read for this note.
