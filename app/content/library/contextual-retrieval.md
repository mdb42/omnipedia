---
title: Introducing Contextual Retrieval
summary: Anthropic's September 2024 engineering post (research and writing by Daniel Ford) prepends a short model-written context to every chunk before embedding and BM25 indexing, and reports on its own five test sets that the share of relevant chunks missing from the top 20 fell from 5.7% to 2.9% with contextual embeddings and contextual BM25, and to 1.9% with a re-ranker added, with no repeated runs or intervals.
tags: retrieval-augmented generation, chunking, BM25, embeddings, re-ranking, prompt caching, context engineering
parent: anthropic-research
date: 2024-09-19
authors: Daniel Ford (Anthropic)
source: https://www.anthropic.com/research/contextual-retrieval
---

Anthropic's engineering post of 19 September 2024 (research and writing credited to Daniel Ford) proposes **contextual retrieval**: before a chunk of a document is embedded and added to a BM25 index, a language model (Claude 3 Haiku in the post) reads the whole document and writes a short context for the chunk, "usually 50-100 tokens", which is prepended to it. On the authors' own test sets, averaged over the sets with their best embedding model (Gemini Text 004) and the top 20 chunks retrieved, the share of relevant chunks missing from the top 20 (one minus recall at 20) fell from 5.7% to 3.7% with contextual embeddings alone, to 2.9% with contextual embeddings and contextual BM25, and to 1.9% when a re-ranker (Cohere's) chose the 20 from the top 150. The post reports no repeated runs, no intervals and no measure of answer quality; the cost figure assumes Anthropic's prompt caching. It is a vendor's report, not a peer-reviewed study.

## What the post proposes

The post starts from a standard hybrid pipeline: split a corpus into chunks of "no more than a few hundred tokens", retrieve candidates by embedding similarity and by BM25, merge the two lists by rank fusion, and pass the top chunks to the model (section "A primer on RAG"). Its diagnosis is that chunks lose the context that identifies them. Its example is a chunk reading "The company's revenue grew by 3% over the previous quarter", which names neither the company nor the quarter (section "The context conundrum in traditional RAG").

The method prepends to each chunk a context generated from the whole document. The prompt is printed in full: it gives the model the document and the chunk and asks for "a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk" (section "Implementing Contextual Retrieval"). The contextualized chunk is then used for both the embedding ("contextual embeddings") and the BM25 index ("contextual BM25").

The post separates its method from earlier proposals it links: adding generic document summaries to chunks, which it says it tried and "saw very limited gains", hypothetical document embeddings, and summary-based indexing, which it says it evaluated "and saw low performance". No numbers are given for either comparison.

It also advises that a knowledge base under 200,000 tokens ("about 500 pages") can simply be placed in the prompt, with prompt caching making that cheaper (section "A note on simply using a longer prompt"). The caching figures there ("> 2x" latency, "up to 90%" cost) are product claims; no measurement is described.

## The evidence

**Setup.** Four "knowledge domains" in the methodology paragraph, which the appendix chart splits into five test sets (codebases, codebases with vague questions, fiction, arXiv papers and science papers), so the averages are over five sets; six embedding models; with and without BM25, contextualization and re-ranking (Appendix I). Example questions, answers, gold chunks and generated contexts are in a separate PDF, Appendix II (12 pages, also giving recall at 10 and 5 and NDCG). The post does not say how many questions each set has, how the questions were written, or who wrote them.

**Headline results** (Gemini Text 004, top 20, averaged over the five sets; section "Performance improvements"):

- Embeddings alone: 5.7% of relevant chunks not retrieved.
- Contextual embeddings: 3.7% (the post's "35%" reduction).
- Contextual embeddings with contextual BM25: 2.9% ("49%").
- The same, re-ranked: 1.9% ("67%").

The averages agree with the per-set values printed on the Appendix I chart (this note's arithmetic: for example, (9.6 + 6.9 + 7.4 + 2.7 + 1.9) / 5 = 5.7 for embeddings alone). The same chart shows a comparison the text omits: re-ranking without contextualization ("Reranked Embedding + BM25") averages 3.5% for Gemini Text 004 (this note's arithmetic from the printed labels), so the 67% headline is measured against embeddings alone, without BM25, context or re-ranking. Against re-ranked hybrid retrieval, contextualization lowers the failure rate from about 3.5% to 1.9%. Likewise the 49% compares with embeddings alone; hybrid retrieval without context ("Embedding + BM25") already averages about 5.0% (24.8 / 5, the same arithmetic), so contextualization takes hybrid retrieval from about 5.0% to 2.9%.

The conclusion lists findings ("Embeddings+BM25 is better than embeddings on their own"; 20 chunks better than 10 or 5; "Reranking is better than no reranking"; "All these benefits stack"). These hold for the averages; on single sets the chart has exceptions, such as Gemini Text 004 on the vague codebase questions, where adding BM25 to embeddings moved the failure rate from 6.9% to 7.0%.

**Cost.** Assuming 800-token chunks, 8,000-token documents, 50 tokens of instructions and 100 tokens of context per chunk, the post puts the one-time cost of contextualization at "$1.02 per million document tokens" with prompt caching (section "Using Prompt Caching"). This is a calculation at the prices of September 2024, not a measurement.

## Limitations and open questions

The test sets, question counts and question writers are not described, and the sets are not released, so the results cannot be reproduced. The post does not say how many runs each configuration had; differences of a few tenths of a percentage point on single sets are within what a different sample of questions could produce, and the post gives no basis for judging that. The metric is retrieval recall; the post says generation "may be improved" but does not measure answer quality. The generated contexts come from a Claude model that sees the whole document, so the method assumes documents short enough for one prompt; the post does not test long documents. The comparison with summary-based methods rests on a sentence each.

The author's stake: the cost case depends on Anthropic's prompt caching, and the post recommends Anthropic's cookbook.

## Research questions

1. **Does the gain survive against strong baselines?** Comparing contextual retrieval with re-ranked hybrid retrieval, late-interaction models and learned sparse retrieval on public benchmarks, with intervals over questions, would show how much of the 67% remains.
2. **How much does answer quality change?** Measuring end-to-end answer accuracy, not only recall at 20, with and without contexts would test whether the retrieval gain reaches the user.
3. **What does the context need to contain?** Ablating the generated context (title only, section path only, full sentence) would show whether a cheap structural prefix captures most of the gain.
4. **How does it scale with document length?** Documents longer than the contextualizing model's window need a different procedure; the effect of truncating the document in the prompt is untested.

## How it connects

- **Information Retrieval collection.** [[passages-and-chunking|Passages and Chunking]] reports this post's results as a vendor's report and compares them with the site's own practice of prefixing each passage with its page title and section heading. The pipeline it modifies is described in [[hybrid-retrieval|Hybrid Retrieval]], [[okapi-bm25|Okapi BM25]] and [[cross-encoder-reranking|Cross-Encoder Re-ranking]].
- **Later Anthropic posts.** [[effective-context-engineering-for-ai-agents|Effective context engineering for AI agents]] (September 2025) describes a shift from retrieval before inference toward "just in time" retrieval by agents, the alternative this post's pipeline represents. This connection is the note's.

## References

- Ford, D. (2024, September 19). Introducing Contextual Retrieval. Anthropic. https://www.anthropic.com/research/contextual-retrieval. Read as fetched 23 December 2026 (page now titled "Contextual retrieval in AI systems"); compared with the Internet Archive capture of 19 September 2024 at its original address, https://web.archive.org/web/20240919235036/https://www.anthropic.com/news/contextual-retrieval, which has the same text and numbers.
- Anthropic (2024). Contextual Retrieval Appendix II. https://assets.anthropic.com/m/1632cded0a125333/original/Contextual-Retrieval-Appendix-2.pdf. Read for the test-set examples.
