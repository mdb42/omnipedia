---
title: Long Context and Context Management
summary: A unit on the context window as a store of information for a language model. When a long window can replace retrieval and what each costs per query; how to measure what a model actually uses from a long context, beyond the needle-in-a-haystack test; compressing retrieved passages before they are read; and compacting a conversation's history as it outgrows the window. The key-value cache that makes a long context affordable to reuse is treated in the language models collection. Each article says what it proves, what it cites and what its experiment measured.
tags: information retrieval, long context, context window, retrieval-augmented generation, lost in the middle, needle in a haystack, RULER, prompt compression, conversation memory, summarization, language models
type: topic
parent: information-retrieval
---

A language model can be given information in two ways besides training: retrieve a few passages and put them in the prompt, or put a great deal of text in the prompt and let the model find what it needs. Context windows have grown from a few thousand tokens to hundreds of thousands and more, so the second way is now possible for collections that once needed a search engine. This unit asks when it is the better way, how to tell how much of a long context a model really uses, and how to keep the context small when it is not.

The unit treats the context window as a store with a capacity, a cost per use and a retrieval mechanism of its own (attention), and compares it with the external stores of the rest of this collection. The questions are the same ones the collection asks of an index: what it costs to fill and to query, how reliably an item placed in it is found, and what is lost when it is compressed to fit.

## What the unit assumes

[[retrieval-augmented-generation|Retrieval-Augmented Generation]], and in particular [[assembling-the-context|Assembling the Context]], which derives how many passages to give a reader, measures the position effect of Liu et al. (lost in the middle) and treats redundancy under a token budget; that article is the home of the position effect and this unit does not repeat it. [[passages-and-chunking|Passages and Chunking]] for how text is cut into retrievable units, [[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]] for the measures, and [[deciding-whether-to-retrieve|Deciding Whether to Retrieve]] for retrieval as a decision under cost. From the language models collection, [[building-self-attention|Building Self-Attention]] for what attention computes, and [[perplexity-and-source-coding|Perplexity and Source Coding]] for surprisal measured in bits.

## What is proved, cited and measured

Derived or proved on the pages: the token cost of retrieving against reading a whole collection, the prefill operation count of a decoder with the length at which attention overtakes the weights, and the collection size below which a cached long prefix is cheaper than retrieval for a given number of questions per cache write; the identity that says what a router between retrieval and the long context gains in accuracy and spends in tokens; what a run of perfect needle scores bounds, how RULER's effective length behaves under a changed threshold, a coarse grid and noise, and when an all-items score falls below a power of recall; that ranking tokens by surprisal keeps the most bits, what restoring the dropped tokens costs, how question-aware scores telescope, and the compression rate below which a compressor pays for itself; and, for a conversation compacted by recursive summaries, how many summaries each fact has passed through, when keeping recent turns helps, the retention curves that follow from independent loss per pass, and the loss a bounded summary must accept when facts keep arriving. Each article lists its own proofs and citations. Cited and not proved: every published measurement, and the definitions of the methods each article names as cited.

Each article runs its own experiment on small open models (Qwen2.5 from 0.5 to 3 billion parameters, and Qwen3-4B for compaction) on one consumer GPU, pinned by revision, with seeded runs reported as a median with quartiles or as pooled paired counts, under the rules every page in this collection follows. The data are public question-answering sets (Liu et al.'s Natural Questions passages) or synthetic tasks and conversations of our own construction. Each run measures these models under these conditions; the articles say where a larger model or a production system could behave differently.

## Notation

A token count is written $n$; a model's context window holds $W$ tokens. A collection of $N$ documents totals $L$ tokens. A query is $q$, a passage $p$, and the $k$ passages retrieved for $q$ are $p_1, \dots, p_k$. Prices are per million tokens, input and output stated separately. In a conversation the turns are $u_1, \dots, u_t$, as in [[conversational-query-rewriting|Rewriting Questions in a Conversation]]. Logarithms are natural unless bits are stated.

## Retrieve, or read it all?

- [[long-context-versus-retrieval|Long Context versus Retrieval]]: when to put a whole collection in the window and when to retrieve from it; the cost per query of each derived, with the break-even point; the published comparisons (Xu et al., 2024; Li et al., 2024) and the hybrid route that retrieves first and falls back to the long context.
- [[measuring-long-context-use|Measuring What a Model Reads in a Long Context]]: the needle-in-a-haystack test and why passing it says little; the synthetic tasks of RULER and the question answering of LongBench; the effective length of a model against its advertised length.

## Keeping the context small

- [[compressing-retrieved-context|Compressing Retrieved Context]]: extractive and abstractive compressors for retrieved passages (RECOMP), dropping tokens a small model finds predictable (LLMLingua), and gist tokens; how much a compressor must save to pay for itself.
- [[compacting-conversation-history|Compacting Conversation History]]: summarizing past turns recursively as a conversation outgrows the window, what such summaries lose, and how long-conversation benchmarks measure it.
- [[key-value-cache|The Key-Value Cache]]: the attention states a model stores while it reads, their size derived, and the reuse that lowers the cost of a long prefix read many times. Its home is the language models collection, unit 4. Planned.

## References

A reading list for the unit; each article cites its own sources.

- Bai, Y., Lv, X., Zhang, J., Lyu, H., Tang, J., Huang, Z., Du, Z., Liu, X., Zeng, A., Hou, L., Dong, Y., Tang, J., and Li, J. (2024). LongBench: A bilingual, multitask benchmark for long context understanding. In *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, 3119–3137. https://doi.org/10.18653/v1/2024.acl-long.172
- Hsieh, C.-P., Sun, S., Kriman, S., Acharya, S., Rekesh, D., Jia, F., Zhang, Y., and Ginsburg, B. (2024). RULER: What's the real context size of your long-context language models? In *Proceedings of the First Conference on Language Modeling (COLM 2024)*.
- Jiang, H., Wu, Q., Lin, C.-Y., Yang, Y., and Qiu, L. (2023). LLMLingua: Compressing prompts for accelerated inference of large language models. In *Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing*, 13358–13376. https://doi.org/10.18653/v1/2023.emnlp-main.825
- Li, Z., Li, C., Zhang, M., Mei, Q., and Bendersky, M. (2024). Retrieval augmented generation or long-context LLMs? A comprehensive study and hybrid approach. In *Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing: Industry Track*, 881–893. https://doi.org/10.18653/v1/2024.emnlp-industry.66
- Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., and Liang, P. (2024). Lost in the middle: How language models use long contexts. *Transactions of the Association for Computational Linguistics*, 12, 157–173. https://doi.org/10.1162/tacl_a_00638
- Mu, J., Li, X. L., and Goodman, N. (2023). Learning to compress prompts with gist tokens. In *Advances in Neural Information Processing Systems 36* (NeurIPS 2023). https://arxiv.org/abs/2304.08467
- Wang, Q., Fu, Y., Cao, Y., Wang, S., Tian, Z., and Ding, L. (2025). Recursively summarizing enables long-term dialogue memory in large language models. *Neurocomputing*, 639, 130193
- Xu, F., Shi, W., and Choi, E. (2024). RECOMP: Improving retrieval-augmented LMs with compression and selective augmentation. In *The Twelfth International Conference on Learning Representations* (ICLR 2024). https://proceedings.iclr.cc/paper_files/paper/2024/hash/bda88ed2892f5e61c9a9bf215c566913-Abstract-Conference.html
- Xu, J., Szlam, A., and Weston, J. (2022). Beyond goldfish memory: Long-term open-domain conversation. In *Proceedings of the 60th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, 5180–5197. https://doi.org/10.18653/v1/2022.acl-long.356
- Xu, P., Ping, W., Wu, X., McAfee, L., Zhu, C., Liu, Z., Subramanian, S., Bakhturina, E., Shoeybi, M., and Catanzaro, B. (2024). Retrieval meets long context large language models. In *The Twelfth International Conference on Learning Representations (ICLR 2024)*.
