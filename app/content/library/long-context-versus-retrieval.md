---
title: Long Context versus Retrieval
summary: When to put a whole collection in a language model's window and when to retrieve from it. Derives the cost per query of each in tokens, in prefill compute (with the length at which attention overtakes the weights) and in money with a cached prefix, giving a break-even collection size; reads the comparisons of Xu et al. (ICLR 2024) and Li et al. (EMNLP 2024), with an exact accuracy and cost identity for Self-Route; and measures both routes with Qwen2.5-3B-Instruct on collections of 20 to 160 passages, where long-context reading fell from 46% to 34% while dense retrieval held at 52%.
tags: information retrieval, long context, context window, retrieval-augmented generation, prompt caching, Self-Route, cost model, attention, language models
parent: long-context-and-context-management
---

Reading a whole collection costs about $N/k$ times the tokens of retrieving $k$ of its $N$ passages. Below a crossover length $n^* = P/(n_{\text{layer}} d_{\text{attn}})$, 37,635 tokens for Qwen2.5-3B, the weights dominate prefill compute. A cached collection is cheaper to read whole exactly when it is shorter than $Q\, m_{\text{RAG}}/(\omega + (Q-1)\rho)$, and never beyond $1/\rho$ times the retrieved prompt (Proposition 1). Published comparisons split: retrieval helped Llama2-70B at every window (Xu et al., 2024), while frontier models read long contexts better than retrieval on average (Li et al., 2024). In our run with Qwen2.5-3B-Instruct, pooled over 1,200 question instances, growing the collection from 20 to 160 passages cut long-context accuracy from 45.8% to 33.9%. Dense top-5 retrieval held at 52.4%.

Twenty passages stand in front of a language model in [[assembling-the-context|Assembling the Context]]. One answers the question; the other nineteen are the passages most similar to it, by a dense retriever, among those that do not. Put eight such sets together and the collection holds 160 passages. With instructions and question that is about 24,466 tokens for the Qwen2.5 tokenizer, inside the models' window of 32,768. A system can search the 160 passages and hand the model the best five, about 806 tokens. Or it can hand the model all 160 and let attention do the searching. The second reads 30.4 times as many tokens and never misses the passage; the first is cheap and misses it whenever the retriever does. When should a system read the whole collection, and when should it retrieve?

Two routes are compared throughout. **Long-context reading** (LC) puts the entire collection of $N$ documents, $L$ tokens in all, into the prompt together with the question $q$. It requires $L$, the instructions and the question to fit in the window of $W$ tokens. **Retrieval** (RAG, for retrieval-augmented generation) ranks the collection for $q$ and puts only the top $k$ passages $p_1, \dots, p_k$ into the prompt. Xu et al. (2024, Section 1) describe the second as a sparse form of the first. A retrieval-augmented decoder attends over the whole collection with a sparsity pattern chosen by the retriever, in which "unretrieved context is treated as irrelevant and has zero-valued attention weights." The comparison is therefore between attention over everything and attention over what a cheaper model chose.

Here is the route. First we count what a query costs on each route, in three currencies:

- tokens;
- the compute of reading them, derived for a decoder Transformer and checked against measured times;
- money when a fixed prefix is cached, which gives a break-even collection size.

Then we turn to accuracy. We ask what retrieval must get right to match reading everything, and what two published studies found when they compared the routes on long-document benchmarks. Next comes the hybrid route, which retrieves first and reads everything only when the passages do not suffice; an exact identity gives its accuracy and cost. Finally a recorded run measures both routes on collections of 20 to 160 passages. The article assumes [[assembling-the-context|Assembling the Context]] for the decomposition of reader accuracy and the position effect, and [[building-self-attention|Building Self-Attention]] for what attention computes. Every number from the run is computed by `tools/experiments/long-context/long-context-versus-retrieval.py`, which asserts each value shown here.

## What a query costs in tokens

**The idea in plain words.** Both routes read the instructions and the question. Retrieval adds $k$ passages; long-context reading adds the whole collection. The token count is the first bill, because providers price by the token and because every later cost grows with it.

Write $n_0$ for the tokens of the instructions and the question, $\ell$ for the mean length of a passage in tokens, and $L = N\ell$ for the collection. A query costs

$$n_{\text{RAG}} = n_0 + k\ell, \qquad n_{\text{LC}} = n_0 + L,$$

input tokens, and the ratio $n_{\text{LC}}/n_{\text{RAG}}$ approaches $N/k$ as the passages come to dominate the prompt. Retrieval adds its own cost: an index to build once and a query to run each time. For the collections of this article that cost is milliseconds of CPU, and it is not counted in tokens.

**Check on the run.** In the run below, the median long-context prompt for Qwen2.5-3B-Instruct, chat template included, is 3,099 tokens with 20 passages and 24,466 with 160. The difference gives $\ell = (24{,}466 - 3{,}099)/140 = 152.6$ tokens per passage and leaves $n_0 = 3{,}099 - 20\ell \approx 47$ tokens of instructions, template and question. The formula then predicts $n_{\text{RAG}} = n_0 + 5\ell \approx 810$ tokens for a top-5 prompt; the measured median is 806. At 160 passages the long route reads 30.4 times as many tokens as retrieval, close to $N/k = 32$.

The ratio grows with the collection and does not depend on how well either route answers. A bill that is linear in tokens would end the comparison here for any collection much larger than $k$ passages, unless reading the long context buys enough accuracy. Two things complicate the bill: the compute behind a token is not constant, and a fixed prefix can be stored and reused.

## What a query costs in compute

**The idea in plain words.** A decoder reads a prompt in one pass, the prefill. Each token passes through every weight matrix once, which costs the same per token. Each token's attention also compares it with every token before it, which costs more for later tokens. The first part is linear in the prompt length and the second quadratic, so the cost per token rises with length. The length at which the two parts are equal is a property of the model's shape.

**The formal version.** Count floating-point operations, a multiply-add being two. Let the model have $P$ non-embedding parameters, $n_{\text{layer}}$ layers, and $d_{\text{attn}} = h \cdot d_{\text{head}}$, the number of query heads times the dimension of a head. In each layer, a token passes through the query, key, value and output projections and the feed-forward network. That is one multiply-add per weight, $2P$ operations per token over the whole model; Kaplan et al. (2020, Table 1) count the forward pass the same way. The embedding lookup costs no multiplications. The unembedding (the language-model head, which maps the final hidden state to the vocabulary) is needed only for the last token of a prompt. Neither grows with the length.

Attention adds what the weights do not. In one layer, a token at position $i$ forms a score with each of the $i$ keys at or before it. A score costs $d_{\text{head}}$ multiply-adds per head, so the scores cost $d_{\text{attn}}\, i$ in all. The token then sums the $i$ value vectors weighted by the scores, another $d_{\text{attn}}\, i$ multiply-adds. That is $4\, d_{\text{attn}}\, i$ operations per layer. A prompt of $n$ tokens, each attending causally to itself and the tokens before it, costs

$$F(n) = 2Pn + 4 n_{\text{layer}} d_{\text{attn}} \sum_{i=1}^{n} i = 2Pn + 2 n_{\text{layer}} d_{\text{attn}}\, n(n+1).$$

Grouped-query attention, in which several query heads share one key and value head, saves memory but not these operations: every query head still forms its own scores. The two terms are equal when $2Pn = 2 n_{\text{layer}} d_{\text{attn}} n^2$ (dropping the $+1$), at

$$n^* = \frac{P}{n_{\text{layer}}\, d_{\text{attn}}}.$$

Below $n^*$ the weights dominate the cost of a prompt and above it attention does. Kaplan et al. give the attention term per token as $2 n_{\text{layer}} n_{\text{ctx}} d_{\text{attn}}$, charging every token the full context. Per token at the end of a prompt, the count here is twice theirs, because that token attends to all $n$ positions. Summed over a causal prompt, though, the two agree: $4 n_{\text{layer}} d_{\text{attn}} \sum_i i \approx 2 n_{\text{layer}} d_{\text{attn}} n^2$, which is Kaplan et al.'s term with $n_{\text{ctx}} = n$ for each of $n$ tokens. So $n^*$ also agrees with their criterion. They note that the context-dependent cost per token is small when $d_{\text{model}} > n_{\text{ctx}}/12$ (Section 2.1); for their standard shape, with $P = 12\, n_{\text{layer}} d_{\text{model}}^2$ and $d_{\text{attn}} = d_{\text{model}}$, $n^* = 12\, d_{\text{model}}$ exactly.

**The two models of the run.** Qwen2.5-3B-Instruct (Qwen Team, 2024) has 36 layers of 16 query heads of dimension 128, so $n_{\text{layer}} d_{\text{attn}} = 73{,}728$. Counting the weights from its configuration gives $P = 2.77$ billion non-embedding parameters, so $n^* = 37{,}635$ tokens. For Qwen2.5-1.5B-Instruct, $n^* = 30{,}467$. Both windows end at 32,768 tokens. For the 3B model attention never dominates a prompt that fits; for the 1.5B model it does so only in the last 2,301 tokens of the window. Once the $+1$ is dropped, the share of attention in $F(n)$ is $n/(n^* + n)$. At the largest collection of the run, 24,466 tokens, attention is $24{,}466/(37{,}635 + 24{,}466) = 39.4$% of the prefill operations of the 3B model.

**Reading after a cached prefix.** When the collection is a fixed prefix shared by many questions, its keys and values can be computed once and kept. This is the **key-value cache**, whose size and management are the subject of [[key-value-cache|The Key-Value Cache]]. A question of $s$ tokens after a cached prefix of $L$ tokens then costs

$$F(s \mid L) = 2Ps + 4 n_{\text{layer}} d_{\text{attn}} \sum_{i=1}^{s} (L + i) = 2Ps + 4 n_{\text{layer}} d_{\text{attn}}\Big(sL + \tfrac{s(s+1)}{2}\Big),$$

linear in $L$, not quadratic. Generating each answer token costs the same with $s = 1$. On a GPU its time is set less by operations than by memory traffic, since each step reads every weight once and the whole cache once. The cache holds a key and a value vector of $d_{\text{head}}$ numbers for each key-value head in each layer. With $g$ key-value heads and $b$ bytes per number it grows by

$$B_{\text{KV}} = 2\, n_{\text{layer}}\, g\, d_{\text{head}}\, b$$

bytes per token of context. For the 3B model, with $g = 2$ and 16-bit numbers, that is $2 \cdot 36 \cdot 2 \cdot 128 \cdot 2 = 36{,}864$ bytes per token, against about 6.2 GB of weights. A cached collection of 24,466 tokens adds 0.90 GB to what every decoding step reads.

**Check against measured times.** The run's timing experiment measured Qwen2.5-3B-Instruct on one GPU, 30 times per length in a random order. It timed three things for $n$ from 512 to 32,000:

- the prefill of $n$ tokens from scratch;
- a 32-token question after $n$ cached tokens;
- each generated token after $n$ cached tokens.

If every operation took the same time, $F(n)$ would predict a prefill time $a + bn + cn^2$ with $c/b = n_{\text{layer}} d_{\text{attn}}/P = 1/n^*$. A quadratic describes the median times well: its largest deviation is 1.3% for $n \ge 2{,}048$, over the nine lengths from 2,048 to 32,000 (0.73 s at 4,096 tokens, 12.4 s at 32,000). That is a description, not a test of the model. Its ratio $c/b$ is 1.88 times the predicted one (95% bootstrap interval over the 30 repetitions, 1.84 to 1.92). The quadratic part of the measured time is thus about twice what the operation count predicts. It absorbs everything that grows with the square of the length: the score products, but also the softmax, the masking and the memory traffic of the score matrix under these kernels. The measured crossover is therefore 20,049 tokens rather than 37,635. Qwen2.5-1.5B-Instruct gives the same picture: a largest deviation of 3.3%, a ratio 1.83 times the predicted one (bootstrap interval 1.79 to 1.84), and a measured crossover of 16,681 tokens rather than 30,467. At the run's largest collection, 24,466 tokens, the quadratic part takes 55% of the measured prefill time against the 39.4% of operations that attention performs. The shape of the model holds; its constants depend on the hardware and the kernels. A 32-token question took 51 ms after 512 cached tokens and stayed between 50 and 58 ms up to 8,192, a fixed cost per call. Beyond that it grew linearly in the cached length, as $F(s \mid L)$ says: 121 ms after 24,576 and 149 ms after 32,000. Prefilling those 24,576 tokens took 8.2 s, so the cache saved 98.5% of the time spent reading the prompt.

{{figure: prefill-time.svg | Measured times for Qwen2.5-3B-Instruct and Qwen2.5-1.5B-Instruct on one GPU (medians of 30 repetitions): prefill of n tokens with a fitted quadratic (solid) and its linear part (dashed); a 32-token question after n cached tokens; one generated token after n cached tokens. Prefill bends upward as attention grows; a cached question and each generated token grow only linearly in the cached length.}}

## What a query costs with a cached prefix

**The idea in plain words.** Providers charge for a cached prefix differently from fresh input: more than the input price the first time it is written, much less each time it is read. Long-context reading with a cached collection pays the read price on the whole collection for every question. Retrieval pays the full price on a few passages. The cached route is cheaper while the collection is shorter than the retrieved passages multiplied by the ratio of the two prices.

**The price model.** Let $c$ be the price of an input token. A cache write costs $\omega c$ per token and a cache read $\rho c$, with $\omega > 1 > \rho$. At the time of writing (December 2026), Anthropic charges $\omega = 1.25$ for a cache that lives five minutes. Its read multiplier is $\rho = 0.05$ for Claude Opus 5.5 and Claude Sonnet 5.5 and $0.1$ for most of its other models (Anthropic, 2026). Suppose $Q$ questions are asked of one collection per cache write. A cache entry expires after a fixed time to live (five minutes here), but each read refreshes it: Anthropic's pricing page lists a cache hit as "Reading a prompt prefix from the prompt cache, which also refreshes it" (Anthropic, 2026). One write therefore serves every question until a gap between questions exceeds the time to live, and $Q$ counts the questions in such a run. The long-context prompt is a prefix of $m_{\text{LC}}$ tokens (instructions and collection), written once and read $Q - 1$ times, followed by the question's $n_q$ tokens. The retrieval prompt is $m_{\text{RAG}}$ tokens of instructions and passages followed by the same $n_q$. Output tokens are the same on both routes and are left out.

**Proposition 1 (break-even collection size).** With $Q \ge 1$ questions per cache write, long-context reading costs no more input per question than retrieval exactly when

$$m_{\text{LC}} \le m^*(Q) = \frac{Q}{\omega + (Q-1)\rho}\, m_{\text{RAG}}.$$

The bound $m^*(Q)$ increases with $Q$ when $\omega > \rho$ and tends to $m_{\text{RAG}}/\rho$ as $Q \to \infty$; for $Q = 1$ it is $m_{\text{RAG}}/\omega < m_{\text{RAG}}$.

*Proof.* Over $Q$ questions the long-context route pays $\omega c\, m_{\text{LC}}$ once, $\rho c\, m_{\text{LC}}$ for each of the other $Q - 1$ questions, and $c\, n_q$ for each question. Retrieval pays $c(m_{\text{RAG}} + n_q)$ per question. Per question, long-context reading costs no more when

$$\frac{\omega + (Q-1)\rho}{Q}\, c\, m_{\text{LC}} + c\, n_q \le c\, m_{\text{RAG}} + c\, n_q,$$

Cancel $c\, n_q$ and divide by $c(\omega + (Q-1)\rho)/Q > 0$ to get the stated inequality. For the monotonicity, write $m^*(Q)/m_{\text{RAG}} = 1/f(Q)$ with $f(Q) = \rho + (\omega - \rho)/Q$. Since $\omega - \rho > 0$, $f$ decreases in $Q$ toward $\rho$, so $1/f$ increases toward $1/\rho$. At $Q = 1$, $f(1) = \omega$. $\blacksquare$

The proposition turns a pricing table into a collection size. With $\rho = 0.05$ and many questions per write, a collection up to 20 times the length of the retrieved prompt is cheaper to read whole; with $\rho = 0.1$, up to 10 times. With a single question the long route is cheaper only for a collection shorter than $m_{\text{RAG}}/\omega$, four fifths of the retrieved prompt at $\omega = 1.25$, since it pays the write premium and reads nothing back. The break-even size is a statement about input price only. It ignores the time to the first token, which the cache shortens for the long route. It also ignores the accuracy of each route, which is the next question.

**Example (the run's prompts at Sonnet 5.5 prices).** In the run below, the retrieval prompt without its question is a median of $m_{\text{RAG}} = 784$ tokens of instructions and five passages. At $\omega = 1.25$ and $\rho = 0.05$, no cached collection longer than $784/0.05 = 15{,}680$ tokens can be cheaper per question. At $\rho = 0.1$ the limit is 7,840. The run's smallest collection, 20 passages, is a prefix of $m_{\text{LC}} = 3{,}079$ tokens. It is cheaper to read whole from $Q = 6$ questions per cache write, since $6 \cdot 784/(1.25 + 5 \cdot 0.05) = 3{,}136 \ge 3{,}079$ while $Q = 5$ gives $3{,}920/1.45 \approx 2{,}703$. At $\rho = 0.1$ it takes $Q = 8$. The 80-passage collection needs $Q = 85$ at $\rho = 0.05$ and never pays at $\rho = 0.1$. The 160-passage collection, 24,446 tokens, never pays at either price, whatever the traffic.

{{figure: break-even.svg | Input cost per question, in uncached input tokens, of reading a cached collection whole (blue) against retrieving five passages (red, the run's 784 tokens), at a cache write of 1.25 times and a read of 0.05 times the input price. The dots mark the break-even collection sizes of Proposition 1: with one question per cache write the long route pays the write premium and breaks even only below 627 tokens, ten questions move the point to 4,612, and even with unlimited questions the cached line crosses retrieval at 20 times the retrieved prompt.}}

**Example (caching does not make the long context free).** A common reading of prompt caching is that once the collection is cached, extra context costs nothing. The proposition says otherwise. Each question still pays $\rho c$ on every cached token, so the cost per question grows linearly in $L$, at a twentieth or a tenth of the uncached slope. The measured decoding times say the same about compute. Each generated token took 42 ms with 512 tokens cached and about the same up to 8,192, a fixed cost per step of this implementation. It then grew by about 2.5 microseconds per cached token, to 80 ms at 24,576 and 98 ms at 32,000. With this implementation, a cached collection of 24,576 tokens nearly doubles the time of every answer token. The slope is steeper than the cache's 36,864 bytes per token alone would make it. The implementation used here copies the two key-value heads to sixteen at every step (see the run's README), while a fused kernel for grouped-query attention would read each cached byte once.

## What retrieval must get right

**The idea in plain words.** Long-context reading always has the answering passage in front of the model; retrieval has it only when the retriever finds it. So retrieval wins only if the model reads a short context so much better than a long one that the gain outweighs the passages the retriever misses.

[[assembling-the-context|Assembling the Context]] (Proposition 1 there) writes the accuracy of a reader given the top $k$ passages exactly as

$$P(C_k) = R(k)\, a_1(k) + \big(1 - R(k)\big)\, a_0(k),$$

where $R(k)$ is the probability that an answer-bearing passage is among the $k$, $a_1(k)$ the reader's accuracy when it is, and $a_0(k)$ its accuracy when it is not. Long-context reading of a collection that contains an answering passage has $R = 1$. Its accuracy is a single term, $A_{\text{LC}}(L)$, the reader's accuracy with the answer somewhere in $L$ tokens. Retrieval is at least as accurate exactly when

$$R(k)\, a_1(k) + \big(1 - R(k)\big)\, a_0(k) \ \ge\ A_{\text{LC}}(L).$$

Both sides move as the collection grows. $R(k)$ falls, because more passages compete for the $k$ places. $A_{\text{LC}}(L)$ falls if the model reads a long context less well than a short one, which is what the position effect and its relatives describe. Which falls faster is an empirical matter. For the run's measurements see below; for published ones, the next section.

## What the published comparisons found

Two studies set the terms of the debate, and they reached different conclusions.

### Xu et al. (2024): retrieval helps at every window

Xu et al. (2024) compared the routes with two pretrained models of their own scale, a proprietary 43-billion-parameter GPT and Llama2-70B, both pretrained with a 4,096-token window (Section 3.1). They extended the windows to 16K and 32K tokens by positional interpolation and fine-tuning, and instruction-tuned every variant. They evaluated zero-shot on seven long-document tasks (Section 3.2): QMSum, Qasper, NarrativeQA and QuALITY from SCROLLS, and HotpotQA, MuSiQue and MultiFieldQA-en from LongBench. The average document ranged from 4.9K tokens (Qasper) to 84K (NarrativeQA) (Table 1). The long-context baselines therefore often did not hold the whole document, which was truncated to fit the window (Section 3.2). Retrieval cut documents into 300-word chunks and gave the model the top 5, 2,066 to 2,549 tokens on average depending on the task, from the best of three dense retrievers (Section 3.4, Tables 1 and 2).

Their Table 2 averages the seven tasks:

| Model | Window | Without retrieval | With top-5 retrieval |
|---|---|---|---|
| GPT-43B | 4K | 26.44 | 29.32 |
| GPT-43B | 16K | 29.45 | 29.65 |
| Llama2-70B | 4K | 31.61 | 36.02 |
| Llama2-70B | 16K | 36.78 | 37.23 |
| Llama2-70B | 32K | 37.36 | 39.60 |
| Llama2-7B | 4K | 22.65 | 26.04 |
| Llama2-7B | 32K | 28.20 | 27.63 |

Three findings follow, as they state them. First, a 4K window with retrieval came close to a 16K window without it (29.32 against 29.45 for GPT-43B, 36.02 against 36.78 for Llama2-70B), "while taking much less computation" (Abstract). Second, retrieval improved the long-context models too. Their best model, Llama2-70B with a 32K window and retrieval, averaged 39.60 against 37.36 without retrieval. In their Table 3, where four of the seven tasks are scored on the ZeroSCROLLS test sets, it averaged 43.6, above GPT-3.5-turbo-16k (42.8) and its own 40.9 without retrieval. Third, more chunks did not help monotonically. With Llama2-70B the best averages came from the top 5 or top 10, and 20 chunks did no better even when they fit (Section 4.4, Table 5). The Llama2-7B row points the other way: at 32K, retrieval lowered its average from 28.20 to 27.63. Xu et al. attribute this to the small model's weaker ability to use retrieved chunks zero-shot (Section 4.1). They also reproduce the lost-in-the-middle curve of Liu et al. for Llama2-70B (Figure 1). They suggest it as one reason a long-context model used retrieved chunks better than a 4K model given the same five.

### Li et al. (2024): long context wins on average, at a price

A year of model development later, Li et al. (2024) ran a similar comparison with three models (Section 3.2): Gemini-1.5-Pro, GPT-4O (`gpt-4o-2024-05-13`) and GPT-3.5-Turbo (`gpt-3.5-turbo-0125`), whose windows were one million, 128K and 16K tokens. They used nine English, query-based datasets: seven from LongBench, and En.QA and En.MC from ∞Bench, whose contexts average about 147,000 words (Section 3.3; their Table 6 gives 150,374 for En.QA and 142,622 for En.MC). Retrieval followed Xu et al.: 300-word chunks, the top 5 by Contriever or Dragon. Both routes were told to answer "based only on the provided passage", to limit answers from the model's memory (Sections 3.2 and 5.5).

Their Table 1 (Contriever) averages:

| Model | LC | RAG | Self-Route | Answered at the RAG step | Tokens, share of LC |
|---|---|---|---|---|---|
| Gemini-1.5-Pro | 49.70 | 37.33 | 46.41 | 76.78% | 38.39% |
| GPT-4O | 48.67 | 32.60 | 48.89 | 57.36% | 61.40% |
| GPT-3.5-Turbo | 32.07 | 30.33 | 35.32 | 74.10% | 38.85% |

Long-context reading beat retrieval for all three models on average, by 12.37 points for Gemini-1.5-Pro, 16.07 for GPT-4O and 1.74 for GPT-3.5-Turbo (differences of the table's averages). The exception they single out is the ∞Bench pair for GPT-3.5-Turbo, whose contexts are far longer than its 16K window. There retrieval won: 15.39 against 14.73 on En.QA, 43.67 against 34.50 on En.MC (Section 3.3). Their analysis of retrieval's failures names four kinds of question (Section 5.2, Figure 4):

- multi-step questions whose later hops depend on earlier answers;
- general questions;
- long and complex questions;
- implicit questions that need the whole story.

The paper's prose summarizes Table 1 with figures that the table does not give, in the published version and in both arXiv versions. Examples are "LC surpasses RAG by 7.6%" for Gemini-1.5-Pro and an answerable share of 81.74% (Sections 3.3 and 4.3). The table's averages recompute from its rows, except Self-Route for GPT-3.5-Turbo, whose nine entries average 36.40 rather than the printed 35.32. This article uses the table.

### Why they disagree

Li et al. suggest that the difference is "possibly due to consideration of stronger LLMs and longer contexts" (Section 2). The two studies differ in more than that. Xu et al.'s long-context models were 4K models stretched by interpolation and a short fine-tune, often reading a truncated document. Li et al.'s were trained for long windows and, except for GPT-3.5-Turbo, read whole documents. Both studies agree where they overlap. When the collection exceeds the window, retrieval wins (Xu et al.'s 4K rows, Li et al.'s ∞Bench rows for GPT-3.5-Turbo). And a small model gains little or loses from retrieved chunks it cannot use (Xu et al.'s Llama2-7B). Neither study held the model fixed while varying only the collection's length, which is what the run below does.

A related finding is at home elsewhere on this site. Liu et al. (2024) showed that accuracy can depend on where the answering passage sits in a long context. They also showed that reader accuracy saturates long before retriever recall: 50 retrieved documents instead of 20 improved accuracy by about 1.5 points for GPT-3.5-Turbo and 1 point for Claude-1.3 (Section 5). [[assembling-the-context|Assembling the Context]] treats the position effect in full and replicates it with two current models.

## The hybrid route

**The idea in plain words.** If most questions are answered alike by both routes, a system can try retrieval first and read the whole collection only when retrieval fails. The difficulty is knowing when it failed without the answer key. Self-Route asks the model. Given the retrieved passages, it either answers or says the question cannot be answered from them, and only in the second case is the long context read.

Li et al. (2024, Section 4.1) motivate the design with the overlap of the two routes' predictions. For 63% of queries they were identical, and for 70% their scores differed by less than 10 points, including identical wrong answers (Figure 2). **Self-Route** (Section 4.2) has two steps. In the RAG-and-route step the model gets the query and the retrieved chunks with the instruction "Write unanswerable if the query can not be answered based on the provided text". If it answers, that answer is final. Otherwise the long-context step answers from the whole context.

The accuracy and cost of any such router follow from counting. Draw a question at random. Let $A$ be the event that the route step answers rather than declines, and $\alpha = P(A)$. Let $C_{\text{R}}$ and $C_{\text{LC}}$ be the events that the route-step answer and the long-context answer are correct.

**Proposition 2 (routing identity).** The router's accuracy satisfies

$$P(C_{\text{SR}}) - P(C_{\text{LC}}) = \alpha\,\big[P(C_{\text{R}} \mid A) - P(C_{\text{LC}} \mid A)\big],$$

and its expected input tokens per question are $E[n_{\text{route}}] + E[n_{\text{LC}}\, \mathbf{1}\{\text{not } A\}]$, where $n_{\text{route}}$ and $n_{\text{LC}}$ are the input tokens of the two steps for that question. When the long-context length does not depend on whether the route step declines (in particular, when both lengths are fixed), this is $n_{\text{route}} + (1 - \alpha)\, n_{\text{LC}}$ with the lengths replaced by their means.

*Proof.* The router answers with the route step on $A$ and with the long context off $A$. So $P(C_{\text{SR}}) = \alpha P(C_{\text{R}} \mid A) + (1 - \alpha) P(C_{\text{LC}} \mid \text{not } A)$. By the law of total probability, the long context alone has $P(C_{\text{LC}}) = \alpha P(C_{\text{LC}} \mid A) + (1 - \alpha) P(C_{\text{LC}} \mid \text{not } A)$. Subtracting, the terms off $A$ cancel. The route step is paid on every question and the long-context step on the fraction $1 - \alpha$, so the expected tokens add as stated. $\blacksquare$

Three consequences are worth stating.

1. If the route step answers at all ($\alpha > 0$), the router beats the long context alone exactly when, on the questions it keeps, the retrieved answer is more often right than the long-context answer would have been. The questions it passes on do not matter for the difference.
2. With fixed lengths (or a long-context length independent of declining), its token share relative to long-context reading is $n_{\text{route}}/n_{\text{LC}} + (1 - \alpha)$. It then saves tokens exactly when $n_{\text{route}}/n_{\text{LC}} < \alpha$: the share of questions kept must exceed the relative length of the retrieved prompt.
3. No router that picks one of the two answers per question can exceed $P(C_{\text{R}} \cup C_{\text{LC}})$, the share of questions on which at least one is right.

**Check on Li et al.** If the route step's share of long-context tokens were the same for every question, the token share in Table 1 would be that share plus $1 - \alpha$. Subtracting $1 - \alpha$ from the average token share gives an implied route share of 15.17% for Gemini-1.5-Pro ($38.39 - 23.22$), 18.76% for GPT-4O and 12.95% for GPT-3.5-Turbo. That is consistent with their description of a route step that reads about 1.5K tokens of chunks against full contexts of 10K to 100K (Section 4.2). The averages of ratios are only approximately ratios of averages, so these are estimates. Self-Route's accuracy against LC fell 3.29 points for Gemini-1.5-Pro, which kept the most questions. It rose 0.22 for GPT-4O, and 3.25 for GPT-3.5-Turbo (4.33 from the rows), whose long-context reading was truncated at 16K on the ∞Bench sets.

The number $k$ of retrieved chunks trades the two terms of the cost. In Li et al.'s ablation (Table 7, against a long-context score of 45.53), Self-Route used 39.64% of the long-context tokens at $k = 1$, 38.63% at $k = 5$ and 53.66% at $k = 10$. More chunks cost more at the route step but send fewer questions on, and the total was lowest near $k = 5$ (Section 5.1).

**Example (a synthetic test that favors one route).** The needle-in-a-haystack test hides one sentence in irrelevant text and asks for it; [[measuring-long-context-use|Measuring What a Model Reads in a Long Context]] treats it in full. Li et al. (Section 5.4, Table 3) show how much such a test can decide the comparison by its wording. On ∞Bench's PassKey task with Gemini-1.5-Pro, retrieval scored 80.34 and long-context reading 65.25. The question "What is the passkey" shares words with the hidden sentence. Asked instead for "the special token hidden inside the texts", retrieval fell to 4.58 while long-context reading held at 69.32. A comparison on one synthetic task says more about how its queries were written than about either route.

## A recorded run: both routes as the collection grows

**Design.** The questions are those of Liu et al. (2024): questions from Natural Questions (Kwiatkowski et al., 2019) with short answers, each with 20 Wikipedia passages, one containing an answer and nineteen distractors that a dense retriever ranked highly but that do not contain one. The loader of [[assembling-the-context|Assembling the Context]] supplies them, with its cleaning (2,345 questions). A run draws 40 questions with its own seed. For a collection size $m \in \{1, 2, 4, 8\}$ it groups the 40 questions into groups of $m$, and a group's collection is the union of their passage sets, 20 to 160 passages, in a random order fixed for the collection. Each question is then answered four ways over its own collection:

- **LC**: the whole collection in the prompt, then the question. The collection is a prefix shared by the $m$ questions of the group. Its keys and values are computed once and reused for each question, as a prompt cache would be.
- **BM25**: the top 5 passages by [[okapi-bm25|BM25]] over the collection ($k_1 = 1.2$, $b = 0.75$), most relevant first.
- **Dense**: the top 5 by cosine similarity of BGE-small-en-v1.5 embeddings (Xiao et al., 2024).
- **Route**: the dense top 5 with Li et al.'s instruction to write "unanswerable" when the passages do not answer. **Self-Route** keeps this answer unless it contains "unanswerable", and otherwise takes the LC answer.

Each question is also answered once closed-book (no passages) and once with its answering passage alone (the oracle), which bound what the passages can add. The prompts are Liu et al.'s question-answering template, with a system message asking for a short answer. Decoding is greedy with at most 32 new tokens. An answer is correct when its first line contains one of the gold answers after normalization, the measure of Liu et al. and of [[assembling-the-context|Assembling the Context]].

The reader is Qwen2.5-3B-Instruct (Qwen Team, 2024), run in 16-bit precision on one 16 GB consumer GPU and pinned by revision. Its context was extended to 32,768 tokens during pretraining (Qwen Team, 2024, Section 3.3), so every collection of the run fits its window without interpolation. It is a small model, and the run says how a small 2024 model trades the two routes, not how a frontier model does. Its sibling Qwen2.5-1.5B-Instruct enters only the timing measurements. There are 30 runs, so each size has 1,200 question instances. The table gives the median over runs of each run's accuracy on its 40 questions, with the interquartile range; the paired comparisons pool the 1,200 instances.

**Results for Qwen2.5-3B-Instruct.** For each collection size, the table gives the median input tokens of a long-context prompt and of a dense retrieval prompt. It then gives the median accuracy of each route over the 30 runs (percent, interquartile range in parentheses), and the recall of each retriever: the share of questions whose answering passage was in its top 5. On the same questions the model answered 21.3% closed-book and 82.5% with the answering passage alone (medians over runs).

| Passages | LC tokens | RAG tokens | LC | BM25 | Dense | Self-Route | BM25 recall@5 | Dense recall@5 |
|---|---|---|---|---|---|---|---|---|
| 20 | 3,099 | 806 | 48.8 (40.6–50.0) | 35.0 (30.0–40.0) | 53.8 (45.6–60.0) | 52.5 (45.6–60.0) | 42.5 (37.5–49.4) | 77.5 (72.5–80.0) |
| 40 | 6,155 | 806 | 41.3 (37.5–46.9) | 36.3 (32.5–42.5) | 53.8 (45.6–60.0) | 50.0 (45.0–60.0) | 48.8 (38.1–54.4) | 77.5 (72.5–80.0) |
| 80 | 12,239 | 806 | 40.0 (32.5–47.5) | 36.3 (32.5–44.4) | 53.8 (45.6–60.0) | 51.3 (45.0–60.0) | 47.5 (40.0–55.0) | 77.5 (72.5–80.0) |
| 160 | 24,466 | 806 | 33.8 (28.1–39.4) | 40.0 (33.1–44.4) | 53.8 (45.6–60.0) | 52.5 (43.1–57.5) | 50.0 (40.6–55.0) | 77.5 (72.5–80.0) |

{{figure: accuracy-by-collection-size.svg | Accuracy of Qwen2.5-3B-Instruct on the run's questions as the collection grows from 20 to 160 passages: median of 30 runs with interquartile ranges. Long-context reading falls from about 49% to 34% while dense retrieval stays at 54%, because the dense top 5 almost never changed; BM25 improves as the collection grows. The dotted lines are the closed-book and oracle accuracies of the same questions. These are medians of per-run accuracies, so they differ slightly from the pooled percentages in the text.}}

Three things happened as the collection grew eightfold.

*Long-context reading lost accuracy steadily.* Pooled over all 1,200 question instances of each size, it answered 45.8% correctly with 20 passages and 33.9% with 160. The comparison is paired, since the same questions were asked at both sizes. 245 instances were answered correctly with 20 passages and not with 160, and 102 the other way. An exact McNemar test on these counts gives $p \approx 10^{-14}$ (see [[mcnemars-test|McNemar's Test]]). That test treats the instances as independent, which they are not quite: the 1,200 instances hold 954 distinct questions, and at 160 passages eight questions share each collection. A test at the level of runs avoids both problems. Long-context reading was more accurate with 20 passages than with 160 in 26 of the 30 runs, with 1 tie and 3 the other way; a two-sided sign test gives $p \approx 1.5 \times 10^{-5}$. The model also read the end of a long collection best. With 160 passages it answered 43.3% of the questions whose answering passage lay in the last third of the prompt, against 28.9% in the first third and 30.2% in the middle. With 20 passages the three thirds were close (45.7%, 43.5%, 48.5%). The fall is a fall in reading, not in what was present, because the answering passage was in the prompt every time.

*Dense retrieval almost never changed.* Its top 5 were the same at 20 and at 160 passages for 1,199 of the 1,200 question instances, and its accuracy was 52.4% at every size. The reason is the data. Liu et al.'s nineteen distractors for a question were chosen as the passages most similar to it. The passages that other questions bring are on other subjects, so they almost never (once in 1,200) outrank a question's own distractors. A collection grown from unrelated material is the easy case for a retriever. BM25, by contrast, got better with size (recall from 42.5% to 50.0% in medians), and its top 5 changed for all but 26 of the 1,200 instances. In a collection of one question's 20 passages, every passage shares the question's topic words. Their inverse document frequency is then near zero, and BM25 ranks on incidental words. Passages on other subjects make the topic words rare again.

*The decomposition explains both.* Pooled, the dense retriever found the answering passage for 76.6% of instances. The model was right on 65.5% of those and on 9.6% of the rest, and $0.766 \times 0.655 + 0.234 \times 0.096 = 0.524$, the observed accuracy (the script checks the identity exactly on the counts). The value of $a_0$ is below the closed-book accuracy of the same instances: without passages, the model answered 19.9% of the 281 instances the retriever missed (and 20.1% of those it found). Five plausible passages without the answer pull the model away from what it would otherwise have said. Long-context reading has $R = 1$. Yet even on the questions the retriever got right, its accuracy was 51.3% with 20 passages and 36.8% with 160, below the retriever's $a_1$ of 65.5% in five passages. On the questions the retriever missed, which are harder for every route, it was 28.1% and 24.6%. The retrieval route wins because the model reads five passages much better than twenty, and twenty much better than 160. The retriever's misses (23.4%) cost less than that difference. The paired comparisons agree. Dense retrieval was right and long-context reading wrong on 194 instances with 20 passages, against 115 the other way; with 160 passages the counts were 312 and 90. By runs, dense retrieval was ahead in 22 of 30 with 20 passages (3 ties, 5 behind) and in 28 of 30 with 160 (2 ties, none behind).

*Self-Route bought little here.* The route step declined 100 of the 1,200 instances at every size, so $\alpha = 0.917$, and it read 826 tokens. On the 1,100 it answered, it was right 577 or 578 times depending on the size, while plain dense retrieval was right on 594 of them. The instruction to write "unanswerable" made the answers slightly worse even when they were given. Of the 100 declined, the long context answered 43 correctly with 20 passages and 29 with 160, while dense retrieval would have answered 35. The accuracy identity of Proposition 2 holds exactly on these counts at every size. Pooled, Self-Route scored 51.8% with 20 passages and 50.6% with 160, below dense retrieval alone at both, at 34.9% and 11.7% of the long-context tokens. This model rarely declines, and its route step is a worse reader than plain retrieval. The router's gain over long-context reading is then the dense route's gain, slightly diluted.

{{figure: tokens-and-accuracy.svg | Accuracy of Qwen2.5-3B-Instruct against the input tokens read per question (medians of 30 runs; labels give the collection size in passages). Each doubling of the collection lowered long-context accuracy; Self-Route read 35% of the long-context tokens at 20 passages and 12% at 160, and stayed near dense retrieval, which read 806 tokens at every size.}}


## What is proved here, what is cited, and what the run shows

**Proved here.**

- The token counts of the two routes.
- The prefill operation count $F(n)$ of a decoder and its crossover length $n^* = P/(n_{\text{layer}} d_{\text{attn}})$, and the cost of a question after a cached prefix, linear in the prefix.
- The size of the key-value cache per token.
- Proposition 1, the break-even collection size for a cached prefix, increasing in the number of questions per cache write toward $m_{\text{RAG}}/\rho$.
- Proposition 2, the routing identity: a router's accuracy relative to the long context, exactly, and its expected tokens (in the simple form when prompt lengths are fixed), with the union ceiling.

Both propositions are identities about prices and counts; neither says which route reads better.

**Cited.**

- Xu et al. (2024): with Llama2-70B, retrieval at a 4K window came close to a 16K window, and retrieval improved even a 32K window (Table 2). The best results came from 5 to 10 chunks (Table 5).
- Li et al. (2024): with Gemini-1.5-Pro, GPT-4O and GPT-3.5-Turbo, long-context reading beat retrieval on average (Table 1), and retrieval won when the context exceeded the window. Self-Route kept most of the long-context accuracy at 38% to 61% of its tokens. This article recomputes their averages and notes where their prose and table disagree.
- Liu et al. (2024): the position effect and the early saturation of reader accuracy with more documents.
- Kaplan et al. (2020) for the per-token operation count; Anthropic's price list as of December 2026 for the cache multipliers.

**Shown by the run.** The run used Liu et al.'s questions and one small model, Qwen2.5-3B-Instruct. Long-context reading lost accuracy steadily as the collection grew from 20 to 160 passages (pooled 45.8% to 33.9%). Dense top-5 retrieval held at 52.4%, because the added passages almost never (once in 1,200) displaced a question's own distractors. The model read the end of a long prompt better than its beginning or middle. Retrieval won at every size, by more as the collection grew. Self-Route, whose route step declined only 100 of 1,200 instances, came out slightly below plain retrieval. A quadratic describes the measured prefill times within 1.3%. Its quadratic part is about twice what the operation count predicts, so the measured crossover on this GPU is 20,049 tokens. A cached prefix made a question's prompt 98.5% cheaper to read. With this implementation, which repeats the key-value heads before attention, each generated token after 24,576 cached tokens took nearly twice as long as after 512; a fused kernel would add an estimated 15%. The run does not show anything about larger models, about collections whose added passages compete with the right one, or about windows beyond 32K tokens.

## Worked problems

**Problem 1 (a manual behind a support assistant).** A product manual of 25,000 tokens, instructions included, answers customer questions. Retrieval would send 1,500 tokens of instructions and passages per question. The assistant runs on Claude Sonnet 5.5, with a five-minute cache write at 1.25 times the input price and a cache read at 0.05 times. How many questions must arrive within one cache lifetime for reading the whole manual to cost no more input than retrieval? What if the manual were 60,000 tokens, or the model one whose cache reads cost 0.1 times?

*Solution.* By Proposition 1 the long route costs no more when $25{,}000 \le Q \cdot 1{,}500 / (1.25 + 0.05(Q - 1))$. Multiply out: $25{,}000\,(1.2 + 0.05 Q) \le 1{,}500\, Q$, that is $30{,}000 + 1{,}250\, Q \le 1{,}500\, Q$, so $Q \ge 120$. At $Q = 120$ the long route's input per question is $(1.25 + 0.05 \cdot 119)/120 \cdot 25{,}000 = 7.2/120 \cdot 25{,}000 = 1{,}500$ token-equivalents, exactly retrieval's. The limit as $Q$ grows is $m_{\text{RAG}}/\rho = 1{,}500/0.05 = 30{,}000$ tokens. A 60,000-token manual therefore never pays, however many questions share a cache write. At $\rho = 0.1$ the limit is 15,000 tokens and the 25,000-token manual never pays either. Since every read refreshes the cache, 120 questions need not arrive within five minutes. One write serves them all as long as no gap between consecutive questions exceeds five minutes, so a question every five minutes or faster keeps it alive. The cost per question is set by how often a gap exceeds the time to live and forces a new write. The one-hour cache writes at twice the input price and tolerates gaps of an hour. That changes the inequality to $25{,}000\,(1.95 + 0.05 Q) \le 1{,}500\, Q$, so $Q \ge 48{,}750/250 = 195$ questions an hour.

**Problem 2 (how much of Xu et al.'s long window was attention).** Xu et al.'s Llama2-70B has 80 layers and a hidden size of 8,192 (Section 3.1), so $d_{\text{attn}} = 8{,}192$; take $P \approx 70$ billion. Find $n^*$, the share of prefill operations spent on attention at 4K and 32K tokens, and the ratio $F(16\text{K})/F(4\text{K})$ as an illustration of "much less computation".

*Solution.* $n^* = 70 \times 10^9 / (80 \cdot 8{,}192) = 70 \times 10^9 / 655{,}360 \approx 106{,}812$ tokens. Dropping the $+1$, the attention share of $F(n)$ is $2 n_{\text{layer}} d_{\text{attn}} n^2 / (2Pn + 2 n_{\text{layer}} d_{\text{attn}} n^2) = n/(n^* + n)$: at $n = 4{,}096$, $4{,}096/110{,}908 = 3.7$%, and at $n = 32{,}768$, $32{,}768/139{,}580 = 23$%. The prefill ratio is
$$\frac{F(16{,}384)}{F(4{,}096)} = \frac{16{,}384\,(n^* + 16{,}384)}{4{,}096\,(n^* + 4{,}096)} = 4 \cdot \frac{123{,}196}{110{,}908} \approx 4.44.$$
A 70B model at 16K tokens is still mostly weights. The fourfold longer prompt costs 4.44 times as much: the factor 4 is the linear part, and only the remaining 11% is attention's quadratic growth. The ratio is an upper-end illustration. Xu et al.'s retrieval prompts held 2,066 to 2,549 tokens of chunks on average (Table 1), less than a full 4K window. Their 16K baseline read less than 16K on the shorter documents, such as Qasper's 4.9K. Either way, the saving they claim for 4K with retrieval over 16K without is mostly a saving in tokens, as counted at the start of this article. Only marginally is it a saving from avoiding quadratic attention.

**Problem 3 (Self-Route on the run, by Proposition 2).** At 160 passages the run's route step answered 1,100 of 1,200 question instances and was right on 578 of them. The long context was right on 378 of the same 1,100 and on 407 of all 1,200. The route step read a mean of 826 tokens and the long context 24,502. Predict Self-Route's accuracy and token share from the proposition alone. Then bound what any router choosing between these two answers could reach.

*Solution.* With $\alpha = 1{,}100/1{,}200$, the identity gives $P(C_{\text{SR}}) - P(C_{\text{LC}}) = \frac{1{,}100}{1{,}200}\big(\frac{578}{1{,}100} - \frac{378}{1{,}100}\big) = \frac{200}{1{,}200} = 16.7$ points. So $P(C_{\text{SR}}) = (407 + 200)/1{,}200 = 607/1{,}200 = 50.6$%, the measured value. Treating the lengths as fixed at their means, the token share is $826/24{,}502 + 100/1{,}200 = 0.034 + 0.083 = 11.7$%. The measured share is also 11.7%; the two differ by about 0.01 points, because the declined questions' long-context prompts are not exactly of mean length. The ceiling is the share of instances on which the route step or the long context was right, 695 of 1,200 or 57.9%. A router that always picked the right one of the two answers would gain 7.3 points over Self-Route. Self-Route gets most of its gain by declining rarely. What it leaves on the table is in the 1,100 instances it keeps, where it cannot know that the long context would have been right. On the 100 it passes on, the long context was right only 29 times.

**Problem 4 (GPU time per question on the run's hardware).** A service on the run's GPU answers questions about the 160-passage collection with Qwen2.5-3B-Instruct, each answer 16 tokens long. Reading the collection whole, it prefills the 24,576-token prefix once for every $Q$ questions. Retrieving, it prefills a fresh 806-token prompt per question. Use the measured medians: prefill of 24,576 tokens 8.2 s; a 32-token question after them 121 ms; a generated token 80 ms with 24,576 tokens cached and 42 ms with 512. Use the fitted prefill curve for the 806-token prompt. Compare the time per question. Is there a $Q$ at which the long route is as fast?

*Solution.* The long route costs $8.17/Q$ seconds for its share of the prefill, 0.121 s for the question and $16 \times 0.0803 = 1.28$ s for the answer, so $8.17/Q + 1.41$ s. Retrieval costs 0.12 s to prefill its prompt (the fitted curve at 806 tokens) and $16 \times 0.0421 = 0.67$ s for the answer, 0.80 s in all. As $Q$ grows the long route approaches 1.41 s, still above 0.80 s, so with this implementation no number of questions makes it as fast. The reason is not the prefill, which the cache amortizes, but the decoding: every answer token reads the whole cache, and this implementation copies it from two key-value heads to sixteen first. A fused kernel would read the 2-head cache once. At 24,576 tokens that cache is 0.91 GB against 6.2 GB of weights, about 15% more bytes per step, which would put a token near $42.1 \times 1.15 \approx 48$ ms rather than 80. The long route's floor would then be about $0.121 + 16 \times 0.048 \approx 0.89$ s, against 0.80 s for retrieval: still slower, by about 0.10 s per question, but close. Even that estimate is pessimistic for the long route in one way. The flat 42 ms up to 8,192 cached tokens suggests that a fixed cost per step, not memory bandwidth, dominates decoding here, and extra cache bytes may cost less than their share. Proposition 1 has no such term, because providers price output tokens the same whatever the prompt length. The compute behind them is not the same. A provider's price for long prompts is one place where that cost reappears: Haiku 5.5 charges five times its usual input price for prompts longer than 100,000 tokens (Anthropic, 2026).

## Open questions

**Does the crossover move with model size and window?** The run's model has a window of 32,768 tokens and the collections stop at 160 passages. Li et al.'s frontier models read 100K-token contexts better than retrieval on average, while Xu et al.'s stretched 4K models did not. A run could hold the questions fixed and vary the model across sizes and window lengths. It would show whether the collection size at which long-context reading falls behind grows with the model, and how fast.

**Can a router decide without the model's own answer?** Self-Route pays a full generation at the route step to learn whether to read the long context. Cheaper signals might predict the decline as well: the retriever's top score, the gap between the first and fifth scores, or the agreement of BM25 and dense rankings. [[deciding-whether-to-retrieve|Deciding Whether to Retrieve]] treats the mirror question, whether to retrieve at all. Whether its signals transfer to deciding when to read everything is open.

**What order should a cached collection have?** A prompt cache requires a fixed prefix, so every question sees the collection in the same order. The answering passage of a given question sits wherever the order put it. The position effect of [[assembling-the-context|Assembling the Context]] then applies per question, with no chance to move the right passage to the end, where the run's model read best. An order chosen for the expected questions (by topic, or by the popularity of past questions) might recover some of what per-query ordering gives. As far as we know, neither that gain nor its cost in cache reuse has been measured.

**When does a cached long context pay for a stream of questions?** Proposition 1 takes $Q$, the questions per cache write, as given. Real streams arrive at random times, and a cache expires when a gap between questions exceeds its time to live $T$. Under Poisson arrivals at rate $\lambda$, a gap exceeds $T$ with probability $e^{-\lambda T}$, so a write serves on average $e^{\lambda T}$ questions. Combining this with the choice between five-minute and one-hour caches would turn the break-even size into a function of the arrival rate. Real traffic is burstier than Poisson, and how the break-even size behaves under bursty arrivals is open.

## What we have learned

The choice between reading everything and retrieving is two questions, one of cost and one of accuracy, and only the first has a general answer. In tokens, the long route costs about $N/k$ times as much. In compute, a prompt's cost per token grows with its length. Below the crossover length $n^*$, the weights dominate and attention adds less than half; $n^*$ is 37,635 tokens for the run's 3B model and over 100,000 for a 70B model. In money, a cached collection read by $Q$ questions per cache write is cheaper exactly when it is shorter than $Q\, m_{\text{RAG}}/(\omega + (Q-1)\rho)$. That is never more than $1/\rho$ times the retrieved prompt: 20 times at the read price of 0.05 that Claude Opus 5.5 and Sonnet 5.5 charge.

Accuracy depends on the model. A reader that uses a long context as well as a short one makes the long route win whenever the retriever misses; Li et al.'s frontier models came close to that on their benchmarks. A reader that does not gains from retrieval even when everything fits, as Xu et al.'s stretched models and the run's small model did. It loses more as the collection grows, so retrieval's advantage widens with the collection even when retrieval itself does not improve. A router can split the difference only if it knows when retrieval failed. Its gain is exactly the routed share times the accuracy difference on the questions it keeps.

Both conclusions rest on how well a model reads a long context, which the run measured only through one task. [[measuring-long-context-use|Measuring What a Model Reads in a Long Context]] takes that up directly. It covers the synthetic retrieval tests, the benchmarks of long-context use, and what they show about where in a long window a model actually looks.

## References

- Anthropic (2026). Pricing. *Claude Platform documentation*. https://platform.claude.com/docs/en/about-claude/pricing (accessed 16 December 2026).
- Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. (2020). Scaling laws for neural language models. arXiv:2001.08361.
- Kwiatkowski, T., Palomaki, J., Redfield, O., et al. (2019). Natural Questions: A benchmark for question answering research. *Transactions of the Association for Computational Linguistics*, 7, 453–466. https://doi.org/10.1162/tacl_a_00276
- Li, Z., Li, C., Zhang, M., Mei, Q., and Bendersky, M. (2024). Retrieval augmented generation or long-context LLMs? A comprehensive study and hybrid approach. In *Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing: Industry Track*, 881–893. https://doi.org/10.18653/v1/2024.emnlp-industry.66
- Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., and Liang, P. (2024). Lost in the middle: How language models use long contexts. *Transactions of the Association for Computational Linguistics*, 12, 157–173. https://doi.org/10.1162/tacl_a_00638
- Qwen Team (2024). Qwen2.5 technical report. arXiv:2412.15115. https://arxiv.org/abs/2412.15115
- Xiao, S., Liu, Z., Zhang, P., Muennighoff, N., Lian, D., and Nie, J.-Y. (2024). C-Pack: Packed resources for general Chinese embeddings. In *Proceedings of the 47th International ACM SIGIR Conference on Research and Development in Information Retrieval*, 641–649. https://doi.org/10.1145/3626772.3657878
- Xu, P., Ping, W., Wu, X., McAfee, L., Zhu, C., Liu, Z., Subramanian, S., Bakhturina, E., Shoeybi, M., and Catanzaro, B. (2024). Retrieval meets long context large language models. In *The Twelfth International Conference on Learning Representations (ICLR 2024)*.
