---
title: The Key-Value Cache
summary: What a key-value (KV) cache stores while a decoder generates text, and why reusing it is exact, proved for the walkthrough's character-level GPT and measured on a saved checkpoint of it. Derives the cache's size per position, the operations it saves per step and why decoding with it waits on memory rather than arithmetic; shows what the walkthrough's crop at 256 characters does to it and measures four ways past the window's edge; then the cache-shrinking designs (multi-query, grouped-query and latent attention, quantization, eviction), paged storage, and reuse of a cached prefix across requests.
tags: language models, transformers, key-value cache, KV cache, inference, decoding, attention, grouped-query attention, prefix caching, PyTorch
type: article
parent: language-models-from-scratch
---

A key-value cache stores the keys and values that attention has computed for past positions, so that a decoder runs only the newest position through the model at each step. For the walkthrough's character-level GPT this is exact while positions stay fixed: on a saved checkpoint, cached and uncached next-character scores differed by at most $8.6 \times 10^{-6}$ in 32-bit floats, and all 180 seeded samples agreed. The cache takes 18,432 bytes per character and divides the operations of generating 256 characters by 125.8, yet on this machine's CPU the generation ran only 2.4 times faster, since a cached step still took 8 to 10 ms. Past the 256-character window the walkthrough's crop renumbers every position, so nothing stored can be reused: stale keys raised the loss by 1.7 to 3.7 nats per character, while refilling the cache from the last 128 characters cost 0.0054 nats per character for 0.78% of the crop's operations.

To write its 256th character, the walkthrough's `generate` loop passes all 255 characters before it through six Transformer blocks and the language-modeling head, about 5.73 billion arithmetic operations, and keeps one row of the result: the 65 scores for the next character. One step earlier it had computed the states of the first 254 of those positions in exactly the same way. Almost all of each step repeats the step before.

A **key-value cache** (KV cache) keeps, for every past position and every attention head in every layer, the key and value vectors that attention computed there, so that each new character is run through the model alone and its query is compared with the stored keys. Whether that is allowed depends on one property of the model: a position's states must not depend on anything that comes after it, and must not change once computed. Causal masking provides the first half; fixed positions provide the second, and the walkthrough's crop at 256 characters takes them away.

This page assumes [[building-self-attention|Building Self-Attention Step by Step]] (queries, keys, values, the causal mask and the crop) and [[assembling-the-transformer-block|Assembling the Transformer Block]] (pre-norm blocks and layer normalization), and uses a saved checkpoint of the model of [[scaling-the-shakespeare-gpt|Scaling the Shakespeare GPT]]. It is the home of the cache's exactness, its size and the window's edge. It follows Shazeer (2019, Section 2) and Pope et al. (2023, Section 2) for the analysis of decoding. The operation counts follow the convention of [[long-context-versus-retrieval|Long Context versus Retrieval]], which measures prefill and decoding times for a larger model on a GPU.

## What the walkthrough's generate loop recomputes

The walkthrough's `generate` (in `train_gpt.py`) builds each new character from scratch. It crops the text to its last `block_size = 256` characters, runs the whole model on them, takes the scores at the last position, samples a character and appends it. Every step therefore costs a full forward pass over the current text.

Counting operations makes the waste exact. Take a multiply-add as two operations, as [[long-context-versus-retrieval|Long Context versus Retrieval]] does, and leave out the element-wise work (layer normalization, softmax, biases, the ReLU), which the script puts at 0.5% of a cached step at 255 characters. Each position passes once through the matrix-multiply weights of the six blocks, $P_\text{mm} = 10{,}616{,}832$ of them (queries, keys and values, the attention projection and the two feed-forward layers), and through the head's $C \times V = 384 \times 65 = 24{,}960$ weights. Each position $i$ (counting from 1) also forms a score with each of the $i$ positions up to it and sums $i$ value vectors, $4\, d_\text{attn}\, i$ operations per layer with $d_\text{attn} = 6 \times 64 = 384$. The file's forward applies the head at every position, so a step on $n$ characters costs

$$U(n) = 2nP_\text{mm} + 2nCV + 2\, n_\text{layer}\, d_\text{attn}\, n(n+1),$$

which is 5,728,124,160 operations at $n = 255$, with $n_\text{layer} = 6$. This counts only the scores the mask keeps, as [[long-context-versus-retrieval|Long Context versus Retrieval]] does; the file's matrix products also compute the masked half, about 0.30 billion more operations at $n = 255$. Of that, the new position needs only its own pass through the weights and its own row of attention:

$$S(n) = 2P_\text{mm} + 2CV + 4\, n_\text{layer}\, d_\text{attn}\, n,$$

23,633,664 operations, 0.41% of $U(255)$. The rest recomputes states that the step before had already found. The two formulas are linked by an identity that holds term by term: $U(n) - U(n-1) = S(n)$. Running the model on one more character costs exactly what computing the new position alone costs, provided nothing about the earlier positions has to be recomputed. The next section shows when that proviso holds.

## Why past keys and values never change

The proviso holds whenever positions keep their numbers. The argument follows the model's structure from the embeddings up.

**Theorem 1 (cached decoding is exact).** Consider the walkthrough's model in evaluation mode (dropout off): token embedding plus a learned position embedding, with the character at index $i$ given position $i$; $n_\text{layer}$ pre-norm blocks $x \leftarrow x + \text{MHA}(\text{LN}_1(x))$, $x \leftarrow x + \text{FFN}(\text{LN}_2(x))$ with a causal mask; then a final layer normalization and the head. For every layer $\ell$ and position $i$, the hidden state $h^{(\ell)}_i$ depends only on the characters $a_0, \dots, a_i$. Consequently, appending a character changes no key or value at any earlier position, and computing the new position alone, against the stored keys and values of the earlier positions, gives exactly the hidden states and scores of the full forward pass.

*Proof.* By induction on $\ell$. At $\ell = 0$, $h^{(0)}_i = E[a_i] + P[i]$, a function of $a_i$ and of the index $i$. Suppose the claim holds at layer $\ell - 1$. Layer normalization, the query, key and value projections, the feed-forward layer and the residual additions each act on one position at a time, using only that position's vector, so each preserves the claim. Attention is the only operation that mixes positions. At row $i$, the mask sets the scores for every $j > i$ to $-\infty$, which softmax turns into weights of exactly $e^{-\infty} = 0$, so the output at $i$ is $\sum_{j \le i} \alpha_{ij} v_j$, where the weights $\alpha_{ij}$ depend on the query $q_i$ and the keys $k_0, \dots, k_i$ alone. All of these depend only on $a_0, \dots, a_i$ by the induction hypothesis. Hence so does $h^{(\ell)}_i$. Appending $a_{t+1}$ leaves every $h^{(\ell)}_i$ with $i \le t$ unchanged, and with them every key $k^{(\ell)}_i$ and value $v^{(\ell)}_i$. The new position's own computation reads exactly these, so storing them and computing position $t + 1$ alone reproduces the full pass. $\square$

The theorem says what must be stored and what need not be. The queries of past positions are never read again, since only the newest position asks a question. Past hidden states and outputs are not needed either, since the keys and values already carry everything later positions read from them. The final layer normalization and the head are needed at the last position only.

Three conditions of the theorem matter in practice. Evaluation mode is one: with dropout active, the full pass and the cached step would draw different random masks. Normalization must act within a position, as layer normalization does; a normalization with statistics pooled over positions would let a later character change an earlier state. And the index of each character must stay fixed, which the walkthrough's crop breaks, as the section on the window's edge shows.

**On a saved checkpoint.** The script runs both versions on a checkpoint of the walkthrough's final program (see [[scaling-the-shakespeare-gpt|Scaling the Shakespeare GPT]]), saved in the ml-demos repository as step 10,000 (10,788,929 parameters), from six prompts: the three of the walkthrough's `generate_text` ("A", "The" and "To be, or not to be, that is the ") and validation-text prefixes of 1, 64 and 200 characters, each continued to the full 256 characters. In 32-bit floats the cached and uncached scores differed by at most $8.6 \times 10^{-6}$ at any step of any prompt, against scores of up to 24.4 in magnitude; in 64-bit floats the largest difference was $2.5 \times 10^{-14}$, smaller by more than eight orders of magnitude, about the ratio of the two formats' precisions, which marks the differences as rounding. Greedy continuations were identical for all six prompts in both precisions, and so were the sampled ones, drawn for each version with the same 30 seeds: all 180 runs agreed in each precision. On the same validation text, in 435 non-overlapping windows of 256 characters, the script measures the checkpoint's mean loss at 1.50 nats per character. That is the site's own measurement; nothing ties this checkpoint to the run in which the walkthrough reports 1.48.

**A short history.** The first Transformer paper describes its decoder as "auto-regressive, consuming the previously generated symbols as additional input when generating the next" (Vaswani et al., 2017, Section 3) and says nothing about storing states between steps. By 2019 several groups were doing so. Transformer-XL described the plain Transformer's evaluation, in which the window "is shifted to the right by only one position, and the new segment has to be processed all from scratch", as "extremely expensive" (Dai et al., 2019, Section 3.1). That is the walkthrough's loop. Its remedy cached the previous segment's hidden states, and it reported evaluation up to 1,874 times faster than that baseline at an attention length of 3,800 (Section 4.5 and Table 9). GPT-2's released code, from February 2019, passes each layer's keys and values forward as `past` and stacks them with the new position's (OpenAI, 2019, `src/model.py`). The fairseq toolkit described "incremental decoding, where the model states of previously generated tokens are cached", which it said could speed up "a naïve implementation without caching by up to an order of magnitude" (Ott et al., 2019, Section 3). Shazeer (2019, Section 2.4) wrote the one-step attention with stored `prev_K` and `prev_V` as the standard form of incremental decoding, and made its memory traffic the subject of his paper. None of these sources claims the idea as its own or says who first used it, so this page gives only the order.

## The cached generate loop

The cache needs three changes to `train_gpt.py`, shown below as the diff from the file (at commit `2ae9305` of the ml-demos repository) to the model classes of this page's script, generated from the two files; lines starting with `-` are removed and lines starting with `+` added. Each attention head takes an optional cache, a dictionary that holds its keys and values, prepends the stored ones to those of the new positions and keeps the result.

```diff
--- train_gpt.py
+++ key-value-cache.py
@@ -118,3 +50,3 @@
 
-    def forward(self, x):
+    def forward(self, x, cache=None):
         B, T, C = x.shape
@@ -125,4 +57,12 @@
 
+        if cache is not None:
+            # Prepend the keys and values of the earlier positions, and keep them all for the next call
+            if cache:
+                K = torch.cat([cache['K'], K], dim=1)
+                V = torch.cat([cache['V'], V], dim=1)
+            cache['K'], cache['V'] = K, V
+        S = K.shape[1]  # Positions attended to: the cached ones, then the T new ones
+
         affinities = Q @ K.transpose(-2, -1) / (self.head_size ** 0.5)
-        affinities = affinities.masked_fill(self.mask[:T, :T] == 0, float('-inf'))
+        affinities = affinities.masked_fill(self.mask[S - T:S, :S] == 0, float('-inf'))
 
```

The mask slice changes with it. A call that adds $T$ new positions to $S - T$ cached ones has queries for positions $S - T$ to $S - 1$ and keys for positions $0$ to $S - 1$, so the rows of the mask it needs are the last $T$ of the first $S$, `self.mask[S - T:S, :S]`. Without a cache, $S = T$ and the slice is the file's `[:T, :T]`. For a single new position the slice is a row of ones: every stored key is in the past.

The model passes each block its own part of the cache, and numbers the new positions from where the stored ones end, through an argument `start`:

```diff
--- train_gpt.py
+++ key-value-cache.py
@@ -144,5 +84,5 @@
 
-    def forward(self, x):
-        # Concatenate the outputs of all heads
-        out = torch.cat([head(x) for head in self.heads], dim=-1)
+    def forward(self, x, cache=None):
+        # Concatenate the outputs of all heads (each head keeps its own keys and values)
+        out = torch.cat([head(x, None if cache is None else cache[i]) for i, head in enumerate(self.heads)], dim=-1)
         # Apply dropout before projecting back to original size
@@ -178,5 +118,5 @@
 
-    def forward(self, x):
+    def forward(self, x, cache=None):
         # Multi-head attention with dropout
-        x = x + self.dropout(self.multi_head_attention(self.ln1(x)))
+        x = x + self.dropout(self.multi_head_attention(self.ln1(x), cache))
         # Feedforward layer with dropout
@@ -204,3 +144,3 @@
 
-    def forward(self, idx, targets=None):
+    def forward(self, idx, targets=None, cache=None, start=0):
         B, T = idx.shape  # B: Batch size, T: Time steps
@@ -210,4 +150,4 @@
 
-        # Positional embeddings (T -> T x C)
-        position_idx = torch.arange(T, device=idx.device) % block_size  # Use modulo to wrap around
+        # Positional embeddings (T -> T x C), counted from position start, the first new one
+        position_idx = (start + torch.arange(T, device=idx.device)) % block_size  # Use modulo to wrap around
         positional_embeddings = self.position_embedding_table(position_idx)  # Shape (T, C)
@@ -217,4 +157,5 @@
 
-        # Pass through stacked Transformer Blocks
-        x = self.transformer_blocks(x)  # Shape (B, T, C)
+        # Pass through stacked Transformer Blocks, each with its own part of the cache
+        for i, block in enumerate(self.transformer_blocks):
+            x = block(x, None if cache is None else cache[i])  # Shape (B, T, C)
 
```

`generate` then runs the whole prompt once, which fills the cache (the **prefill**), and afterwards runs only the newest character at each step (a **decode step**):

```diff
--- train_gpt.py
+++ key-value-cache.py
@@ -229,9 +170,12 @@
 
     def generate(self, idx, max_new_tokens):
-        for _ in range(max_new_tokens):
-            # Crop context if it exceeds block size
-            idx_cond = idx if idx.size(1) <= block_size else idx[:, -block_size:]
-
-            logits = self(idx_cond)
+        # Without the crop the whole text must fit the position table
+        assert idx.size(1) + max_new_tokens <= block_size
+        # One store of keys and values for each head of each block, filled as the text grows
+        cache = [[{} for _ in range(num_heads)] for _ in range(n_layer)]
+        logits = self(idx, cache=cache)  # The whole prompt in one pass
+        for i in range(max_new_tokens):
+            if i > 0:  # Only the newest character goes through the model; the cache holds the rest
+                logits = self(idx[:, -1:], cache=cache, start=idx.size(1) - 1)
             logits = logits[:, -1, :]
             probs = F.softmax(logits, dim=-1)
```

The crop is gone. Without it the whole text has to fit the position table, so this version refuses to generate past 256 characters, the choice GPT-2's released sampling script also made: it raises "Can't get samples longer than window size" (OpenAI, 2019, `src/generate_unconditional_samples.py`). The section on the window's edge shows why a cache cannot simply carry on past it.

## How much memory the cache takes

Every position leaves behind a key and a value of $d_\text{head}$ numbers in each key-value head of each layer. With $g$ key-value heads per layer and $b$ bytes per number, the cache grows by

$$B_\text{KV} = 2\, n_\text{layer}\, g\, d_\text{head}\, b$$

bytes per position, the formula [[long-context-versus-retrieval|Long Context versus Retrieval]] applies to Qwen2.5-3B (36,864 bytes per token there). The walkthrough's model has $g = 6$ heads of $d_\text{head} = 64$ in each of 6 layers, so in 32-bit floats it stores $2 \cdot 6 \cdot 6 \cdot 64 \cdot 4 = 18{,}432$ bytes per character. A full window of 256 characters takes 4,718,592 bytes, which the script also reads off the cache tensors themselves. The weights take 43,155,716 bytes, so a full cache is 10.9% of them. For one sequence the cache would equal the weights only at about 2,341 positions, far past the window. The cache grows with the batch, though, and the weights do not: a batch of ten full windows already stores more cache than weights.

At the scale of deployed models the proportions reverse. Pope et al. (2023, Section 2.1) give a model of 500 billion parameters or more with multi-head attention whose cache, "for batch size 512 and context length 2048", "totals 3TB, which is 3 times the size of the model's parameters". Kwon et al. (2023, Section 3) count 819,200 bytes per token for OPT-13B in 16-bit numbers ($2 \times 5{,}120 \times 40 \times 2$, which they call 800 KB), up to 1.6 GB for one request of 2,048 tokens. The cost is per sequence, so it limits how many requests a server can hold at once.

## How many operations the cache saves

The cache replaces a step's cost $U(n)$ by $S(n)$, the cost of the new position alone. At the walkthrough's longest step that divides the operations by about 242. Over a whole generation the identity $U(n) - U(n-1) = S(n)$ adds up: generating from a one-character prompt to 256 characters with the cache costs $U(1) + S(2) + \dots + S(255) = U(255)$, the operations of one forward pass over the finished text, 5,728,124,160. Without the cache the loop costs $U(1) + U(2) + \dots + U(255) = 720{,}465{,}592{,}320$, 125.8 times as many. The cache turns a cost quadratic in the length (cubic in the attention part) into one linear in the length (quadratic in the attention part): every position's work is done once.

**Measured on this machine.** The script times one step with and without the cache on this machine's CPU (an Intel Core i9-9900K, PyTorch 2.15.0 on 8 threads, Python 3.11.0), 30 interleaved repetitions at each length, with the machine's CPU load between 11% and 25% before and after each timed block. Times are medians in milliseconds with quartiles in brackets; the time ratio divides the uncached time by the cached one, and the operation ratio is $U(n)/S(n)$.

| Characters in the context, $n$ | Without the cache (ms) | With the cache (ms) | Time ratio | Operation ratio |
|---|---|---|---|---|
| 1 | 8.0 [7.7, 8.2] | 7.9 [7.8, 8.2] | 1.0 | 1.0 |
| 32 | 12.2 [11.7, 12.8] | 9.3 [8.6, 9.7] | 1.3 | 31.8 |
| 64 | 14.6 [14.2, 15.2] | 8.9 [8.7, 9.9] | 1.6 | 63.2 |
| 128 | 23.0 [21.6, 24.3] | 10.2 [9.5, 11.6] | 2.3 | 124.7 |
| 192 | 27.6 [26.9, 28.9] | 9.8 [9.4, 10.5] | 2.8 | 184.7 |
| 255 | 35.8 [34.3, 37.6] | 10.3 [9.6, 11.1] | 3.5 | 242.4 |

The cache saved time at every length from 32 on (Wilcoxon signed-rank tests on the 30 pairs, Holm-corrected over the six lengths, each p < 0.001) and made no measurable difference at one character (p = 0.31), where the two versions compute the same thing. It saved far less time than operations, though. From one character to 255 a cached step's operations grew by 11% and its time by a factor of 1.30; from 32 characters to 255 an uncached step's operations grew 8.4 times and its time only 2.9 times. The uncached times behave as if each step carried a fixed cost of about 8 ms, the time of a step on one character, on top of its arithmetic; the site's reading, not tested, is that this is the cost of launching the 36 heads' many small operations one at a time from Python. The extra time of the uncached step at 255 characters, 25.5 ms for 5.70 billion more operations, corresponds to about 224 billion operations per second. The cached step does not fit that pattern: its time grew by 2.3 ms from one character to 255, while its 11% more operations would take about 0.01 ms at that rate. Its cause was not tested; one candidate is that the script's cache concatenates and copies every stored key and value at each step. A whole generation from "A" to 256 characters took 5.55 s [5.47, 5.71] without the cache and 2.35 s [2.31, 2.44] with it (medians and quartiles of 30 paired runs; Wilcoxon $p = 1.9 \times 10^{-9}$, a test outside the registered family), 2.4 times faster, while its operations were divided by 125.8. The preregistered predictions had expected an uncached step at 255 characters to take at least four times as long as one at 32, and the cached step at 255 to be more than ten times faster than the uncached one; both failed; the fixed cost accounts for most of the gap.

## Why decoding with a cache waits on memory

With the arithmetic cut to the new position, what is left to wait for is reading. A decode step must bring every weight from memory once, and every stored key and value once. Pope et al. (2023, Section 2) call this the "memory time": "At small batch sizes and sequence lengths, the time to load weights dominates. At larger batch sizes and sequence lengths (e.g. 2048+ tokens with batch size 512+), the time to load the KV cache dominates."

**Proposition 2 (arithmetic intensity of a decode step).** Take a batch of $B$ sequences with $L$ cached positions each, $P$ weights read once per step, $h$ query heads and $g$ key-value heads per layer, and $b$ bytes per number. The step reads about $b\,P$ bytes of weights and $B L \cdot 2\, n_\text{layer}\, g\, d_\text{head}\, b$ bytes of cache, and does about $2BP$ operations on the weights and $4 B L\, n_\text{layer}\, h\, d_\text{head}$ on the cache. The weights' part therefore does $2B/b$ operations per byte read, which grows with the batch. The cache's part does

$$\frac{4 B L\, n_\text{layer}\, h\, d_\text{head}}{2 B L\, n_\text{layer}\, g\, d_\text{head}\, b} = \frac{2}{b} \cdot \frac{h}{g}$$

operations per byte, whatever the batch and the length. *Proof.* Divide the counts; $B$, $L$, $n_\text{layer}$ and $d_\text{head}$ cancel. $\square$

In words: batching shares the weights among sequences but not the cache, because each sequence has its own. With 16-bit numbers and one key-value head per query head ($h = g$, as in the walkthrough's model), attention over the cache does one operation per byte. Shazeer (2019, Section 2.3.1) notes that on the GPUs and TPUs of the time "the computational capacity can be two orders of magnitude higher than the memory bandwidth", so on such hardware a step like this leaves the arithmetic units mostly idle. His own analysis of incremental decoding finds a ratio of memory access to arithmetic of $\Theta(n/d + 1/b)$ over $n$ steps, with $b$ his batch size and $d$ the model width (Section 2.4.1): the $1/b$ term is the weights, which a larger batch helps, and the $n/d$ term is the cache, which it does not. Proposition 2 is the same split, per step. For caches private to each sequence, only two things raise the cache's intensity: fewer key-value heads per query head ($h/g$ larger), and fewer bytes per number. The next section but one takes both up.

The walkthrough's model on this machine's CPU is not in that regime. Its whole cache is at most 10.9% of its weights, and most of a cached step's time is a cost already present on one character, so its timings isolate neither the weights' nor the cache's memory time. The GPU measurements of [[long-context-versus-retrieval|Long Context versus Retrieval]] show a decode step that grows with the cache, from 42 ms per token with 512 tokens cached to 98 ms with 32,000, but that page finds the step flat up to 8,192 tokens and the growth far larger than the cache's share of the bytes read, so they do not isolate memory time either.

## The cache at the edge of the window

Past 256 characters the walkthrough's crop keeps the last 256 and renumbers them $0$ to $255$. The character at text index $j$ sits at position $j - (t - 255)$ in the window that predicts character $t + 1$, and one step later at one position less, while the oldest character leaves.

**Proposition 3 (the crop leaves nothing to reuse).** Under the crop, with learned absolute positions, every character in the window enters the first layer with a different position vector at each step, so by the induction of Theorem 1 every key and value at every layer is recomputed from a different input. An exact implementation of the crop must therefore run the whole window at every step past the edge, about $U(256)$ operations, and a cache saves nothing there. *Proof.* $h^{(0)}_j = E[a_j] + P[p]$ changes with $p$; the claim follows for every layer as in Theorem 1. $\square$

The script measures the change. Shifting the window by one character changed a retained character's layer-1 keys by a median of 1.06 times their own length, and its layer-6 keys by 0.14 (medians over 443,700 key vectors: 255 characters, 6 heads, 290 validation windows). Transformer-XL met the same obstacle when it reused hidden states: with absolute encodings, two segments get "the same positional encoding", so "the model has no information to distinguish the positional difference", "resulting in a sheer performance loss" (Dai et al., 2019, Section 3.3). Its answer was to encode only relative positions.

**What relative positions change, and what they do not.** In rotary position embedding (RoPE), the score between a query at position $m$ and a key at position $n$ depends on the positions only through $m - n$ (Su et al., 2024, Section 3.2.2, Equation 16); ALiBi adds a bias that grows linearly with the distance and adds no position embeddings (Press et al., 2022, Section 3). Shifting every position by one then leaves the first layer's scores among the retained characters unchanged, so keys stored before rotation can be reused there; StreamingLLM does exactly this, assigning positions "within the cache rather than those in the original text" and, for RoPE, caching "the Keys of tokens prior to introducing the rotary transformation" (Xiao et al., 2024, Section 3.2). But the character that left the window was attended to by every retained character when their first-layer outputs were computed, so their second-layer keys and values differ from those of a fresh window that never contained it. For a model of more than one layer, therefore, no position scheme makes a sliding cache equal to recomputing the window; relative positions remove the mismatch of position but not the mismatch of context. (This argument is the site's; the sources state the practice, not this limit.) StreamingLLM accordingly treats the recomputed window as the reference: "Sliding Window with Re-computation rebuilds the KV states from the L recent tokens for each new token", which "performs well on long texts" but is "considerably slow" (Figure 1); its own method keeps four initial tokens, the "attention sinks", beside a rolling window, matched the recomputed window's perplexity on texts of 20,000 tokens across Llama-2, MPT, Falcon and Pythia models (Figure 3), and ran up to 22.2 times faster per token (Figure 10).

A model can instead be trained so that the window is part of its definition. In Mistral 7B every layer attends only to the previous $W = 4{,}096$ positions of the layer below (sliding window attention), so a state never depends on anything outside its own window, and a "rolling buffer cache" of fixed size $W$, in which "the keys and values for the timestep $i$ are stored in position $i \bmod W$", is exact by the argument of Theorem 1. The authors report that on a sequence of 32k tokens this "reduces the cache memory usage by 8x, without impacting the model quality" (Jiang et al., 2023, Section 2). The `% block_size` in the walkthrough's position lookup resembles that index but acts on positions, not on storage, and the walkthrough's model was never trained with it.

**Four ways past the edge, measured.** The script scores the next-character loss for characters 256 to 383 of 290 validation segments of 384 characters, under four rules:

- **the crop**, recomputing the last 256 characters at every step (the walkthrough's rule, and the reference);
- **a stale rolling cache**, which drops the oldest stored key and value at each step, keeps the rest as computed, and gives the new character position 255, the position the crop gives it;
- **the file's modulo**, the same, but with the new character at index $i$ given position $i \bmod 256$, the position the file's `% block_size` would give it if the cache simply ran on;
- **refilling from the last $k$ characters**: when the cache is full, start a new one from the last $k$ characters at positions $0$ to $k - 1$, and continue with cached steps until it is full again, for $k = 64, 128, 192$ and $240$.

Refilling is exact for what it computes. By Theorem 1 applied inside each refill, its prediction from a cache of $c$ characters equals the uncached model's prediction from the same last $c$ characters; it changes the context, not the arithmetic. The script checks this on every prediction (largest logit difference $1.4 \times 10^{-5}$ in float32). Its cost follows from the identity of the first section: a cycle from $k$ to 256 characters costs $U(k) + S(k+1) + \dots + S(256) = U(256)$ and yields $257 - k$ predictions, so each prediction costs $U(256)/(257 - k)$, from 0.52% for $k = 64$ to 5.9% for $k = 240$ of the crop's cost.

| Rule | Context seen (mean characters) | Mean loss (nats per character) | Difference from the crop | Segments worse than the crop (of 290) | Holm-corrected p | Operations per prediction (% of the crop) |
|---|---|---|---|---|---|---|
| The crop (recompute) | 256 | 1.487 | | | | 100 |
| Stale rolling cache | 256 | 5.176 | +3.6886 | 290 | < 0.001 | 0.41 |
| The file's modulo | 256 | 3.180 | +1.6928 | 290 | < 0.001 | 0.41 |
| Refill from 64 | 128 | 1.496 | +0.0091 | 171 | < 0.001 | 0.52 |
| Refill from 128 | 192 | 1.492 | +0.0054 | 159 | 0.04 | 0.78 |
| Refill from 192 | 224 | 1.489 | +0.0015 | 150 | 0.67 | 1.54 |
| Refill from 240 | 248 | 1.487 | −0.0004 | 141 | 0.67 | 5.88 |

The p values come from Wilcoxon signed-rank tests on the 290 segments' mean losses, each rule against the crop, Holm-corrected over the six rules. Stale caches fail badly. They attend to the same 256 characters as the crop, yet keeping keys and values computed at other positions raised the loss by 3.6886 nats per character with the crop's position for the new character and by 1.6928 with the file's modulo, and both were worse than the crop on every segment. Under the stale rule every new character gets position 255, so after $j$ steps the last $j + 1$ stored keys were all computed at the same position, while the modulo gives each character its own; why the modulo hurts less was not tested. Refilling cost little. From 64 characters it added 0.0091 nats per character, and from 128 characters 0.0054; from 192 or 240 characters the difference was not distinguishable from zero on these segments. The mean loss fell as $k$ grew, as expected when each prediction sees more context, though the means were not tested against each other in the registered family. On this model and this text, refilling from half the window gave predictions 0.0054 nats per character worse than the crop's for 0.78% of its operations.

Three choices were made after seeing the data. The registered curve of loss against context length on fresh windows is not shown, because on fresh windows each position also holds different characters, so the curve does not separate the length of the context from which characters are predicted. The whole-generation comparison above is reported with a paired test outside the registered family. And the readings of the timings' causes above, marked as untested, were added where the registration had planned to report the gap without a cause.

## Making the cache smaller

The size formula $2\, n_\text{layer}\, g\, d_\text{head}\, b$ names the levers: fewer key-value heads, fewer numbers per position, fewer bytes per number, or fewer positions kept.

**Fewer key-value heads.** Multi-query attention keeps every query head but shares a single key head and value head among them, $g = 1$ (Shazeer, 2019, Section 3), so the cache shrinks by the number of heads and, by Proposition 2, attention over it does $h$ times as many operations per byte. On WMT14 English-German translation, Shazeer's multi-query model reached a development log-perplexity of 1.439 against the multi-head baseline's 1.424 and a BLEU score of 26.5 against 26.7, with the feed-forward layers widened to keep the parameter count equal; incremental decoding took 3.8 µs per token against 46 µs, amortized over a batch of 1,024 on a TPUv2 (Section 4, Tables 1 and 2). Grouped-query attention interpolates, with $g$ key-value heads, each shared by a group of $h/g$ query heads; it includes multi-query ($g = 1$) and multi-head ($g = h$) attention as its extremes (Ainslie et al., 2023, Section 2.2). Ainslie et al. converted multi-head T5 checkpoints by mean-pooling each group's key and value projections and training further for 5% of the original pre-training steps (Section 2.1). Their T5-XXL with 8 groups averaged 47.1 over their summarization, translation and question-answering sets against 47.2 for multi-head and 46.6 for multi-query attention, at 0.28 s per sample against 1.51 s and 0.24 s (Table 1). They note that they did not compare with a grouped-query model trained from scratch (Limitations). Pope et al. (2023, Section 4.2, Table 1) found that, with 30% of memory reserved for the cache, PaLM 540B on 64 chips could hold contexts up to 32 to 64 times longer with multi-query attention and their partitioning than with multi-head attention or multi-query attention partitioned the usual way.

**Fewer numbers per position.** DeepSeek-V2's multi-head latent attention stores, per position and layer, one compressed vector of $d_c$ numbers from which the keys and values of all heads are reconstructed, plus a small key of $d_h^R$ numbers that carries the rotary position (DeepSeek-AI, 2024, Sections 2.1.2 and 2.1.3). With $d_c = 512$ and $d_h^R = 64$ in each of 60 layers (Section 3.1.2), that is 34,560 numbers per token, against 1,966,080 for multi-head attention with its 128 heads of 128, 1.76%; the paper puts it at the size of grouped-query attention "with only 2.25 groups" and reports quality "stronger than MHA" (Section 2.1.4, Table 1). The position key is kept apart because RoPE would otherwise stand between the compressed vector and the queries (Section 2.1.3), a cost of relative positions that learned absolute ones, added once at the input, do not have.

**Fewer bytes per number.** KIVI quantizes the cache to 2 bits, keys per channel and values per token, after finding a few key channels of very large magnitude (Liu et al., 2024, Section 3.2, Figure 2); its abstract reports "almost the same quality" for Llama, Falcon and Mistral models with 2.6 times less peak memory, weights included, and 2.35 to 3.47 times the throughput.

**Fewer positions.** H2O evicts from the cache all but the recent tokens and the "heavy hitters" that receive most of the attention; with 20% heavy hitters on OPT-6.7B and OPT-30B its abstract reports throughput up to 29 times that of DeepSpeed Zero-Inference and Hugging Face Accelerate and 3 times that of FlexGen, and latency up to 1.9 times lower at the same batch size (Zhang et al., 2023). StreamingLLM's attention sinks, above, are a fixed rule of the same kind. Unlike the other levers, eviction changes what the model attends to, so by Theorem 1's logic its outputs are no longer those of the full model; the sources measure how much quality survives.

**Less waste in storing it.** A cache grows one position at a time to a length nobody knows in advance. Kwon et al. (2023, Section 1 and Figure 2) found that serving systems that reserved a contiguous block per request for its maximum length used only 20.4% to 38.2% of their cache memory for actual token states. PagedAttention stores the cache in fixed-size blocks mapped through a table, as an operating system pages memory, and shares blocks between sequences with copy-on-write (Sections 4.1 and 4.4); their vLLM served 2 to 4 times the throughput of FasterTransformer and Orca "with the same level of latency" (abstract; Section 6).

## Reusing a cache across requests

Theorem 1 says more than that a cache is exact within one generation. The stored keys and values of characters $a_0, \dots, a_{p-1}$ at positions $0$ to $p - 1$ are exact for any later input that begins with the same characters at the same positions, because they depend on nothing else. A server that sees many requests sharing a long beginning, a system prompt, a set of examples or a document, can compute that beginning once.

Kwon et al. (2023, Section 4.4) let a provider reserve blocks for "a set of predefined shared prefixes". SGLang keeps the cache of every finished request in a radix tree keyed by tokens, evicts least-recently-used leaves, and proves that visiting a batch's requests in depth-first order of that tree maximizes the hits when the cache holds at least the longest request (Zheng et al., 2024, Section 3, Theorem 3.1); after a month serving Chatbot Arena, its hit rate was 52.4% for LLaVA-Next-34B and 74.1% for Vicuna-33B (Section 6.2). Both reuse a prefix at its own positions, within the theorem's condition. Prompt Cache goes further, reusing segments that appear at different places in different prompts. Its authors state the obstacle in the theorem's terms, "attention states of a text segment can only be reused if the segment appears at the same position" (Gim et al., 2024, Section 3.1), and work around it by giving each reusable module fixed position IDs in a schema, with gaps allowed (Section 3.3), on their empirical finding that "as long as the relative position of tokens is preserved, output quality is not affected" (Section 3.1); each module's states are also computed without attention to the rest of the prompt. Outside the theorem's condition such reuse is an approximation, whose accuracy they report as maintained while time to the first token fell by 8 times on a GPU and 60 times on a CPU (abstract).

What reuse saves and what it still costs per question is the subject of [[long-context-versus-retrieval|Long Context versus Retrieval]], which derives the cost of a question after a cached prefix, linear in the prefix, and the collection size below which reading a cached collection costs less than retrieval. The other pages of [[long-context-and-context-management|Long Context and Context Management]] take up what a model does with a long context once it can afford one.

## Terms used on this page

- **Key-value (KV) cache**: the keys and values of every past position, for every key-value head of every layer, kept between decoding steps.
- **Prefill**: the pass that runs a whole prompt at once and fills the cache.
- **Decode step**: one step that runs only the newest position against the cache.
- **Crop**: the walkthrough's rule of keeping only the last `block_size` characters and renumbering them from 0.
- **Multi-query and grouped-query attention**: attention in which one, or $g$, key-value heads are shared by all, or by groups of, the query heads.
- **Prefix caching**: keeping a cache after a request ends, to reuse for later requests that begin with the same tokens.

## Worked problems

**Problem 1 (the cache of the subword model).** The subword model of [[bpe-tokenized-shakespeare-gpt|BPE Tokenization for the Shakespeare GPT]] keeps the same six blocks of six heads of 64, the same 256 positions, and changes only the vocabulary. Tiny-shakespeare becomes 306,651 of its tokens for 1,115,394 characters. How large is its cache per token and for a full window, how much text does a full window cover, and how much cache does each character of text cost?

*Solution.* The cache depends on the blocks, not the vocabulary, so it is still $2 \cdot 6 \cdot 6 \cdot 64 \cdot 4 = 18{,}432$ bytes per token in 32-bit floats, and 4,718,592 bytes for 256 tokens. On average a token stands for $1{,}115{,}394 / 306{,}651 \approx 3.64$ characters, so a full window covers about $256 \times 3.64 \approx 931$ characters, and each character of text costs $18{,}432 \times 306{,}651 / 1{,}115{,}394 \approx 5{,}067$ bytes of cache, 0.27 times the character model's 18,432. The same memory reaches about 3.6 times further back. Both are averages over the whole text; a passage of rare words splits into more tokens and gets less.

**Problem 2 (storing each layer's input instead of its keys and values).** Instead of the keys and values, a decoder could store each layer's input at every position, $C = 384$ numbers per layer, and recompute the keys and values from them at every step, as Transformer-XL stores hidden states (Dai et al., 2019, Section 3.2). For the walkthrough's model, what does this save in memory and cost in operations at a step with 255 stored positions?

*Solution.* Memory halves: 384 numbers per layer instead of $2 \times 384$, so $6 \times 384 \times 4 = 9{,}216$ bytes per position instead of 18,432. But every step must now project every stored position to keys and values again, in every layer: two $C \times C$ maps (all six heads together), $2 \times 2C^2 = 589{,}824$ operations per position per layer, leaving out the layer normalization before them. With 255 stored positions and 6 layers that adds $255 \times 6 \times 589{,}824 = 902{,}430{,}720$ operations to a step of $S(256) = 23{,}642{,}880$, about 39 times as many. Which store is better depends on the ratio. Each position and layer saves $C b$ bytes and costs $4C^2$ operations, so the recomputation spends $4C/b$ operations per byte it saves: 384 here in 32-bit floats and 768 in 16-bit numbers, several times the two orders of magnitude by which Shazeer (2019, Section 2.3.1) puts the arithmetic capacity of the hardware of the time above its memory bandwidth. Even a step that waits on memory would then wait longer on the arithmetic, and on this CPU the extra arithmetic would only add time.

**Problem 3 (Mistral 7B's cache against its weights).** Mistral 7B has 32 layers with 8 key-value heads of dimension 128 and 32 query heads (Jiang et al., 2023, Table 1). In 16-bit numbers, how large is its cache for a batch of 16 sequences of 8,192 tokens, its context length in that table? How does it compare with the roughly 14 GB that its about 7 billion parameters take at 16 bits, and what would it be with one key-value head per query head?

*Solution.* Per token, $2 \cdot 32 \cdot 8 \cdot 128 \cdot 2 = 131{,}072$ bytes. For $16 \times 8{,}192 = 131{,}072$ tokens that is $131{,}072^2 = 17{,}179{,}869{,}184$ bytes, about 17.2 GB, more than the weights. With 32 key-value heads it would be four times as much, about 68.7 GB. The rolling buffer of Mistral's 4,096-position window caps each sequence at 4,096 positions, about 8.6 GB for the batch; for these sequences of 8,192 tokens that halves the cache, and the 8 times of the authors' 32k-token example comes from the same cap.

**Problem 4 (a long generation past the window).** The walkthrough's model is to write 1,000 characters after its window has filled. Compare the operations of the exact crop with those of refilling from the last 128 characters, using the counts of this page.

*Solution.* The crop runs the full window for every character: $1{,}000 \times U(256) = 1{,}000 \times 5{,}751{,}767{,}040 \approx 5.75 \times 10^{12}$ operations. Refilling from the last 128 costs $U(256)$ per cycle of $257 - 128 = 129$ predictions, so about $1{,}000 / 129 \times U(256) \approx 4.46 \times 10^{10}$, 0.78% of the crop's. The price is context: each prediction sees between 128 and 256 characters instead of always 256, which the measurement above puts at 0.0054 nats per character on the validation text.

## A stored past must stay the past

A key-value cache rests on one assumption: that the past it stores will not change. In a causal model in evaluation mode, whose normalization acts within each position, a position's keys and values depend only on the characters up to it and on the numbers of their positions. While both stay fixed, the stored states are exactly the ones the model would compute again, so reusing them is exact, within one generation, as a saved checkpoint of the walkthrough's model shows to rounding, and across requests that share a beginning at the same positions. What the cache saves is arithmetic: it turns the operations of a generation from quadratic in its length to linear (attention's share from cubic to quadratic), but every step still reads all the weights and the whole cache, so on accelerators whose arithmetic far outpaces their memory bandwidth decoding waits on memory, and for the walkthrough's small model on this CPU most of a cached step's time was a cost already present on a step of one character. The designs that shrink the cache change the model, its stored numbers or what it attends to, and each comes with a measured effect on quality. Where the past does change, as under the walkthrough's crop, which renumbers every position, or, in a model of more than one layer, under a sliding window that drops a character later states had attended to, the stored states describe a context the model no longer has. An implementation must then recompute, refill from a shorter context that it can compute exactly, or accept an approximation whose cost has to be measured, as the stale caches' 1.7 to 3.7 nats per character show. What reuse saves per question is worked out in [[long-context-versus-retrieval|Long Context versus Retrieval]], and what a model does with a long context once it can afford one in [[long-context-and-context-management|Long Context and Context Management]].

## In Python

- **One query against many keys.** PyTorch's `torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)` builds its causal mask aligned to the top left: with one query and several keys, the query sees only the first key. The script checks this on PyTorch 2.15.0 (with one query and five keys, the output equals the first value vector). For a decode step, all stored keys are in the past, so pass no mask; for a chunk of new positions after cached ones, pass the bottom rows of the mask, as `self.mask[S - T:S, :S]` does above.
- **Evaluation mode.** Theorem 1 holds with dropout off: call `model.eval()` before generating, as the walkthrough's final program does.
- **Keep the cache with the positions.** A cache is valid only with the positions its keys were computed at; if positions are renumbered, as by the walkthrough's crop, refill it rather than slide it.

## References

- Ainslie, J., Lee-Thorp, J., de Jong, M., Zemlyanskiy, Y., Lebrón, F., and Sanghai, S. (2023). GQA: Training generalized multi-query Transformer models from multi-head checkpoints. In *Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing*, 4895–4901. https://doi.org/10.18653/v1/2023.emnlp-main.298. Locations follow arXiv:2305.13245v3.
- Dai, Z., Yang, Z., Yang, Y., Carbonell, J., Le, Q. V., and Salakhutdinov, R. (2019). Transformer-XL: Attentive language models beyond a fixed-length context. In *Proceedings of the 57th Annual Meeting of the Association for Computational Linguistics*, 2978–2988. https://doi.org/10.18653/v1/P19-1285. Locations follow arXiv:1901.02860v3.
- DeepSeek-AI. (2024). DeepSeek-V2: A strong, economical, and efficient mixture-of-experts language model. arXiv:2405.04434v5.
- Gim, I., Chen, G., Lee, S., Sarda, N., Khandelwal, A., and Zhong, L. (2024). Prompt Cache: Modular attention reuse for low-latency inference. In *Proceedings of Machine Learning and Systems 6* (MLSys 2024). Locations follow arXiv:2311.04934v2.
- Jiang, A. Q., Sablayrolles, A., Mensch, A., Bamford, C., Chaplot, D. S., de las Casas, D., Bressand, F., Lengyel, G., Lample, G., Saulnier, L., Renard Lavaud, L., Lachaux, M.-A., Stock, P., Le Scao, T., Lavril, T., Wang, T., Lacroix, T., and El Sayed, W. (2023). Mistral 7B. arXiv:2310.06825v1.
- Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J. E., Zhang, H., and Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. In *Proceedings of the 29th Symposium on Operating Systems Principles (SOSP '23)*, 611–626. https://doi.org/10.1145/3600006.3613165. Locations follow arXiv:2309.06180v1.
- Liu, Z., Yuan, J., Jin, H., Zhong, S., Xu, Z., Braverman, V., Chen, B., and Hu, X. (2024). KIVI: A tuning-free asymmetric 2bit quantization for KV cache. In *Proceedings of the 41st International Conference on Machine Learning* (ICML 2024). Locations follow arXiv:2402.02750v2.
- mdb42. (2026). ml-demos [Software repository], `gpt_text_model/train_gpt.py` at commit 2ae9305 (10 November 2026). https://github.com/mdb42/ml-demos
- OpenAI. (2019). gpt-2 [Software repository], `src/model.py`, `src/sample.py` and `src/generate_unconditional_samples.py` (first commit 11 February 2019; checked 23 December 2026). https://github.com/openai/gpt-2
- Ott, M., Edunov, S., Baevski, A., Fan, A., Gross, S., Ng, N., Grangier, D., and Auli, M. (2019). fairseq: A fast, extensible toolkit for sequence modeling. In *Proceedings of the 2019 Conference of the North American Chapter of the Association for Computational Linguistics (Demonstrations)*, 48–53. https://doi.org/10.18653/v1/N19-4009
- Pope, R., Douglas, S., Chowdhery, A., Devlin, J., Bradbury, J., Levskaya, A., Heek, J., Xiao, K., Agrawal, S., and Dean, J. (2023). Efficiently scaling Transformer inference. In *Proceedings of Machine Learning and Systems 5* (MLSys 2023). Locations follow arXiv:2211.05102v1.
- Press, O., Smith, N. A., and Lewis, M. (2022). Train short, test long: Attention with linear biases enables input length extrapolation. In *The Tenth International Conference on Learning Representations* (ICLR 2022). arXiv:2108.12409v2.
- PyTorch. (2026). `torch.nn.functional.scaled_dot_product_attention` (version 2.15.0, checked 23 December 2026). https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html
- Shazeer, N. (2019). Fast transformer decoding: One write-head is all you need. arXiv:1911.02150.
- Su, J., Ahmed, M., Lu, Y., Pan, S., Bo, W., and Liu, Y. (2024). RoFormer: Enhanced transformer with rotary position embedding. *Neurocomputing*, 568, 127063. https://doi.org/10.1016/j.neucom.2023.127063. Locations follow arXiv:2104.09864v5.
- Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., and Polosukhin, I. (2017). Attention is all you need. In *Advances in Neural Information Processing Systems 30*. arXiv:1706.03762.
- Xiao, G., Tian, Y., Chen, B., Han, S., and Lewis, M. (2024). Efficient streaming language models with attention sinks. In *The Twelfth International Conference on Learning Representations* (ICLR 2024). arXiv:2309.17453v4.
- Zhang, Z., Sheng, Y., Zhou, T., Chen, T., Zheng, L., Cai, R., Song, Z., Tian, Y., Ré, C., Barrett, C., Wang, Z., and Chen, B. (2023). H2O: Heavy-hitter oracle for efficient generative inference of large language models. In *Advances in Neural Information Processing Systems 36* (NeurIPS 2023). arXiv:2306.14048v3.
- Zheng, L., Yin, L., Xie, Z., Sun, C., Huang, J., Yu, C. H., Cao, S., Kozyrakis, C., Stoica, I., Gonzalez, J. E., Barrett, C., and Sheng, Y. (2024). SGLang: Efficient execution of structured language model programs. In *Advances in Neural Information Processing Systems 37* (NeurIPS 2024). Locations follow arXiv:2312.07104v2.
