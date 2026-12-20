---
title: Index Compression
summary: Making the postings of an inverted index small without loss, and why that also makes search faster. Postings stored as gaps, worked by hand on two Reuters-21578 lists; variable byte, Elias gamma and delta codes bit by bit; a proof that gamma's expected length is at most 2H + 1 bits when smaller gaps are at least as probable, and a distribution where the unconditional claim fails; the index size predicted from Zipf's law; Golomb and Rice codes, from Golomb's roulette problem to fitted parameters; every code measured on Reuters-21578; byte-aligned, word-aligned and SIMD codes for decoding speed; docID reassignment; four worked problems.
tags: information retrieval, indexing, compression, algorithms
parent: text-processing-and-indexing
---

Storing each sorted postings list as the gaps between its docIDs, and encoding the gaps with variable-length codes, shrinks the postings without loss to about a quarter of their size. On the 725,793 postings of Reuters-21578, 2.903 MB of 32-bit integers become 0.868 MB with variable byte codes (9.57 bits per posting), 0.783 MB with Elias gamma codes (8.63) and 0.733 MB with delta codes (8.08), against a pooled gap entropy of 7.19 bits. Gamma wins on frequent terms and loses on rare ones. Its expected length is provably at most $2H + 1$ bits when smaller gaps are at least as probable as larger ones, not for every distribution. Limits: one small newswire collection in filing order; decoding speed, where byte- and word-aligned codes usually win, is cited, not measured.

The word *oil* occurs in 1,038 of the 10,788 Reuters-21578 news stories. Numbered in order of their Reuters identifiers, which is roughly the order they were filed, the first ten stories that contain it are 3, 39, 80, 91, 94, 95, 101, 119, 121 and 126. Stored as 32-bit integers, those ten numbers take 320 bits. Yet the list is sorted, so each entry can be stored as its distance from the one before: 3, 36, 41, 11, 3, 1, 6, 18, 2, 5. None of these exceeds 41. Written with one byte each they take 80 bits, and written in the gamma code worked below they take 58. Adding the distances back up returns the original numbers, so nothing is lost. Applied to every list in the collection, the same steps take the postings from 2.903 megabytes to 0.783.

**Index compression** stores the dictionary and postings of an [[inverted-index|inverted index]] in less space. The compression on this page is lossless: the original index can be reconstructed exactly (Manning, Raghavan and Schütze, 2008, §5.1, p. 87). It matters for speed as much as for space. A compressed index lets more postings stay in memory, so a query on a frequently used term may need no disk seek, and decompression is fast enough that reading a compressed list and decoding it usually takes less time than reading the same list uncompressed (ch. 5, pp. 85–86). Because memory costs more than disk, the same authors add, faster responses through caching, rather than saved disk space, are often the main reason to compress (p. 85).

This page assumes [[inverted-index|The Inverted Index]], which defines postings lists and docIDs and measures the uncompressed Reuters-21578 postings, and it uses Zipf's law from [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]]. [[dictionary-compression|Dictionary Compression]] shrinks the other part of the index. This page is the home of gap encoding, of the variable byte, Elias gamma and delta, Golomb and Rice codes for postings, of the bound on the gamma code's expected length, and of the index size estimated from Zipf's law. It follows Manning, Raghavan and Schütze (2008, §5.1 and §5.3, pp. 85–87 and 95–104) and Croft, Metzler and Strohman (2010, §5.4, pp. 140–151), with Zobel and Moffat (2006, §8) and the original papers for the codes and their history. Every Reuters-21578 number is computed by `tools/experiments/indexing/reuters_compression.py` and `compression_examples.py`.

## Lossless and lossy compression of an index

Lossless compression of an index changes only how the index is stored: the original docIDs come back exactly. Several earlier steps in text processing are, in effect, **lossy** compression, because they discard information that cannot be recovered (Manning, Raghavan and Schütze, 2008, §5.1, p. 87). [[stop-words|Stop-word removal]], [[token-normalization|case folding]] and [[stemming-and-lemmatization|stemming]] each discard distinctions to make the index smaller. The same authors count the vector space model and dimensionality reduction among lossy representations too, and they argue that lossy compression makes sense when the lost information is unlikely ever to be used: web searchers look at the first few pages of results, so postings that would only produce hits far down the list can be discarded (p. 87). **Static index pruning** does that to the index itself. Carmel and colleagues (2001) remove the index entries whose contribution to relevance scores is bounded by a threshold, set for each term or for the whole index, and report that their term-based scheme can prune the index greatly while the results stay almost as good as those of the full index. Croft, Metzler and Strohman (2010, §5.4, pp. 141–142) note that such pruning "could be considered a lossy compression technique", while compression in the usual sense means lossless methods. Lossy methods change what the index can answer; lossless methods change only how the index is stored.

An index has two parts. The dictionary is the smaller, and it is compressed by changing its layout: the terms are stored as one string, in blocks, with shared prefixes written once. That takes the dictionary of the Reuters RCV1 collection from 11.2 megabytes to about 5.9 (Manning, Raghavan and Schütze, 2008, Table 5.6, p. 103), and the 29,187 terms of Reuters-21578 from 817.2 kilobytes to 422.5. [[dictionary-compression|Dictionary Compression]] works each step. The postings are where the bytes are, and the rest of this page is about them.

## Fixed-width docIDs waste space

A postings list stored as fixed-width integers spends the same number of bits on every docID, whatever its value. The usual width is 32 bits, which any compiler supports and which holds any likely docID. Zobel and Moffat (2006, §8, p. 19) observe that a fixed width, "whether 32 or 20", both limits the largest value that can be stored and wastes space when most numbers are small. On Reuters-21578 the 725,793 postings take 2.903 megabytes as 32-bit integers. The postings of Reuters RCV1 hold about 100 million docIDs, which take 400 megabytes as 32-bit integers (Manning, Raghavan and Schütze, 2008, §5.3, Table 5.6, p. 103). Every merge during [[index-construction|index construction]], every query and every byte of memory pays for that size.

The fewest bits that can hold any Reuters-21578 docID is 14, since $2^{14} = 16{,}384$ exceeds the 10,788 stories, and a fixed 14-bit width takes the postings to 1.270 megabytes. For RCV1's 800,000 documents the width is 20 bits, and its postings would take 250 megabytes (p. 96). A fixed width of the smallest sufficient size treats every docID from 1 to the number of documents as equally likely, and the docIDs of a postings list are spread across that whole range. Coding the docIDs themselves with a variable-length code does not escape this: on Reuters-21578, variable byte codes on the raw docIDs take 1.445 megabytes and gamma codes 2.173, both more than the fixed 14-bit width. Zobel and Moffat (2006, §8, p. 22) give the reason: the median docID in a list is about half the number of documents, so a code that favors small numbers finds few to favor. The numbers to be coded have to be made small first.

## Storing gaps instead of docIDs

A sorted list can be stored as the differences between consecutive entries. These differences are called **gaps**, or *d*-gaps, and the original list is recovered by adding them up, starting from the first entry, which is stored as it is. The four Arctic sentences of [[inverted-index|The Inverted Index]] give `arctic` the list 1, 2, 4, which becomes the gaps 1, 1, 2. Manning, Raghavan and Schütze (2008, §5.3, Table 5.3, p. 96) give three larger lists from RCV1:

| Term | docIDs | Gaps |
|---|---|---|
| the | 283042, 283043, 283044, 283045 | 283042, 1, 1, 1 |
| computer | 283047, 283154, 283159, 283202 | 283047, 107, 5, 43 |
| arachnocentric | 252000, 500100 | 252000, 248100 |

Gaps are smaller than docIDs, but storing them saves nothing by itself, since a gap stored in 32 bits takes as much room as a docID (Croft, Metzler and Strohman, 2010, §5.4.2, pp. 144–145). The saving comes from how the gaps are distributed. Frequent terms, which have the longest lists, have the smallest gaps; for the most frequent terms, such as *the*, gaps are mostly 1 (Manning, Raghavan and Schütze, 2008, p. 96). Rare terms have large gaps, as large as the docIDs themselves, but their lists are short. The skew of term frequencies described by [[term-statistics|Zipf's law]] therefore makes most of the numbers stored in an index small. A **variable-length code**, which uses few bits for small numbers and more bits for large ones, turns that into saved space.

Index compression did not start with gaps. Zobel and Moffat (2006, §13, p. 43) describe the early approaches as compressing each inverted list read as a bitmap, one bit per document, and judge that all of them "at best, simply approximate the Golomb code and its excellent behavior when the appearances of each term are random in the set of documents". The representation they describe, gaps coded with Golomb and Elias codes, was developed in a sequence of papers in the early 1990s (p. 43). Both codes appear below.

### Two Reuters-21578 lists

Two lists from Reuters-21578 (Lewis, 1997) carry through the rest of this page. The stories are numbered 1 to 10,788 in order of their Reuters identifiers. *Palladium*, a rare term, occurs in five stories. *Oil* occurs in 1,038, and its first ten postings are shown:

| Term | docIDs | Gaps |
|---|---|---|
| palladium | 1467, 1521, 1792, 1795, 8079 | 1467, 54, 271, 3, 6284 |
| oil (first ten) | 3, 39, 80, 91, 94, 95, 101, 119, 121, 126 | 3, 36, 41, 11, 3, 1, 6, 18, 2, 5 |

The gaps of *palladium* are mostly large, since five postings are spread over ten thousand stories, though two of them, 3 and 54, are small. The gaps of *oil* are small, with a mean of 10.4 over the whole list (rounded to one decimal), because a story that mentions oil appears every few stories. Across the whole collection, 15 percent of all gaps are exactly 1, and 80 percent are below 128. No gap can reach 16,384, since there are only 10,788 stories. The last two thresholds are where the first code below moves from one byte to two, and from two to three.

## Variable byte codes

Gaps that are mostly small call for a code that spends less on small numbers, and the simplest such code works in whole bytes. **Variable byte** (VB) encoding uses a whole number of bytes for each gap. The low 7 bits of each byte carry data. The high bit, the **continuation bit**, marks the last byte of a number. Manning, Raghavan and Schütze (2008, §5.3.1, p. 96) and Croft, Metzler and Strohman (2010, §5.4.4, p. 148) set it to 1 on the last byte and 0 on the others, and this page follows them. Pibiri and Venturini (2021, §2.9, p. 10) describe the opposite convention, with the bit set to 1 when more bytes follow. Either works, as long as the encoder and decoder agree. To encode a gap, write it in binary, pad it on the left with zeros to a multiple of 7 bits, cut it into 7-bit groups, and put a continuation bit in front of each group:

| Gap | Binary | 7-bit groups | VB encoding |
|---|---|---|---|
| 1 | `1` | `0000001` | `10000001` |
| 5 | `101` | `0000101` | `10000101` |
| 130 | `10000010` | `0000001` `0000010` | `00000001 10000010` |
| 824 | `1100111000` | `0000110` `0111000` | `00000110 10111000` |
| 214577 | `110100011000110001` | `0001101` `0001100` `0110001` | `00001101 00001100 10110001` |

For 824, the binary representation `1100111000` has ten digits. Padded to fourteen, it splits into the 7-bit groups `0000110` and `0111000`. The first byte carries `0000110` with continuation bit 0, and the last carries `0111000` with continuation bit 1. For 214577, the eighteen binary digits are padded to twenty-one and give three groups; the first two bytes have continuation bit 0 and the third has 1. A decoder reads bytes, accumulating 7 bits at a time, until it reads a byte whose high bit is 1. The code is old: Lemire and Boytsov (2015, §2.4) and Pibiri and Venturini (2021, §2.9, p. 10) trace its first description to Thiel and Heaps (1972), and it survives under many names, among them v-byte, varint and VInt.

The length of a VB code follows from the construction. A gap $G$ has $\lfloor \log_2 G \rfloor + 1$ binary digits and each byte carries 7 of them, so the code takes

$$8 \left\lceil \frac{\lfloor \log_2 G \rfloor + 1}{7} \right\rceil$$

bits. Gaps below $2^7 = 128$ take one byte, and gaps below $2^{14} = 16{,}384$ take two. A gap of 16,384 needs three bytes: it is $2^{14}$, which has 15 binary digits, one more than two 7-bit groups can hold, and the formula agrees, $8 \lceil 15/7 \rceil = 24$ bits. No Reuters-21578 gap reaches that size, because no gap can exceed the 10,788 stories, so every gap there takes one byte or two.

VB codes are simple and fast to decode, because they work on whole bytes. They reduce RCV1's postings from 400 to about 116 megabytes (Manning, Raghavan and Schütze, 2008, §5.3.1, p. 98). The same authors note that the idea works with other units, 32-bit or 16-bit words or 4-bit nibbles: larger units need less bit manipulation and compress less, smaller units compress better and need more, and bytes are their compromise (p. 98).

### Variable byte on the palladium list

The gaps of *palladium*, encoded one at a time:

| Gap | Binary | 7-bit groups | VB bytes |
|---|---|---|---|
| 1467 | `10110111011` | `0001011` `0111011` | `00001011 10111011` |
| 54 | `110110` | `0110110` | `10110110` |
| 271 | `100001111` | `0000010` `0001111` | `00000010 10001111` |
| 3 | `11` | `0000011` | `10000011` |
| 6284 | `1100010001100` | `0110001` `0001100` | `00110001 10001100` |

The 7-bit groups are taken from the right, so the leftmost group is padded with zeros. Each group then receives its continuation bit: 0 on every byte but the last of a number, 1 on the last. The five gaps take 8 bytes, 64 bits, against 160 bits as 32-bit integers. The stored stream is

```text
00001011 10111011 10110110 00000010 10001111 10000011 00110001 10001100
```

Decoding the stream needs no separators.

1. Start with $n = 0$. The first byte, `00001011`, has high bit 0, so it is not the last: $n = 128 \times 0 + 11 = 11$.
2. The second, `10111011`, has high bit 1, so it ends the number. Its low 7 bits are 59, and $n = 128 \times 11 + 59 = 1467$.
3. Reset $n$ to 0 and continue. `10110110` ends at once, giving 54, and so on.

Adding the gaps back up, $1467$, $1467 + 54 = 1521$, $1521 + 271 = 1792$, and so on, recovers the docIDs.

For the first ten postings of *oil*, every gap is below 128, so each takes exactly one byte, 80 bits in all. One byte per gap is also the floor for VB: a gap of 1 costs as much as a gap of 127. By its lengths, VB treats every gap from 1 to 127 as equally likely, though in the *oil* list small gaps such as 1, 2 and 3 occur far more often than gaps near 127.

## Elias gamma codes

The one-byte floor is where variable byte codes waste space. A gap of 1, the most common gap in the lists of frequent terms (Manning, Raghavan and Schütze, 2008, §5.3, p. 96) and 15 percent of all Reuters-21578 gaps, still takes eight bits; Croft, Metzler and Strohman (2010, §5.4.4, p. 148) note that the number 1 takes eight times as much space in v-byte as in the gamma code below. **Bit-level codes** let a codeword end at any bit. The **Elias gamma code** (Elias, 1975) represents a positive integer $G$ in two parts:

- the **offset**: $G$ in binary with the leading 1 removed, since every positive integer's binary form begins with 1;
- the **length**: the number of bits in the offset, written in **unary**, as that many 1s followed by a 0.

The code is the length followed by the offset. For 13, binary `1101`, the offset is `101`, three bits long, so the length is `1110`, and the code is `1110101` (Manning, Raghavan and Schütze, 2008, §5.3.2, pp. 98–99):

| Gap | Length | Offset | Gamma code | Bits |
|---|---|---|---|---|
| 1 | `0` | | `0` | 1 |
| 2 | `10` | `0` | `100` | 3 |
| 5 | `110` | `01` | `11001` | 5 |
| 9 | `1110` | `001` | `1110001` | 7 |
| 13 | `1110` | `101` | `1110101` | 7 |
| 24 | `11110` | `1000` | `111101000` | 9 |
| 511 | `111111110` | `11111111` | `11111111011111111` | 17 |
| 1025 | `11111111110` | `0000000001` | `111111111100000000001` | 21 |

A gamma code takes about twice the bits of $G$ itself, because the unary length spends one bit for every bit of the offset.

**The formal version.** $G$ has $\lfloor \log_2 G \rfloor + 1$ binary digits, so its offset has $\lfloor \log_2 G \rfloor$. The unary length spends one 1 for each offset bit plus a closing 0, which is $\lfloor \log_2 G \rfloor + 1$ bits. Adding the two parts gives

$$2\lfloor \log_2 G \rfloor + 1$$

bits, about twice the minimum needed to write $G$ in binary (p. 99). For 13, $\lfloor \log_2 13 \rfloor = 3$, and the code has $2 \times 3 + 1 = 7$ bits, as in the table.

The code is **prefix-free**, meaning no codeword is the beginning of another. A sequence of codes can therefore be decoded without separators: read 1s until a 0 to learn the length, then read that many bits of offset.

*Proof that the code is prefix-free.* Suppose the code of $G$ is a prefix of the code of $G'$. Let $k$ be the number of offset bits of $G$. The code of $G$ begins with $k$ ones and then a 0, so the code of $G'$ begins the same way: its first 0 is also in position $k + 1$. The position of the first 0 is the unary length, so $G'$ has $k$ offset bits too. Both codes then have $2k + 1$ bits, and a string that is a prefix of another string of the same length is equal to it. Equal codes have equal offsets, and restoring the leading 1 gives $G = G'$. So no code is a proper prefix of another. $\blacksquare$

The code is also **parameter-free**: its definition mentions no property of the collection, so nothing has to be measured or tuned before encoding, and an index that grows never needs re-encoding because a parameter has gone stale (Manning, Raghavan and Schütze, 2008, §5.3.2, pp. 100–101). Gamma codes reduce RCV1's postings to about 101 megabytes, smaller than VB's 116 (Table 5.6, p. 103).

The code was not designed for indexes. Elias (1975) introduced it, with the delta code below (Manning, Raghavan and Schütze, 2008, §5.4, p. 106), among sets of prefix codewords for the integers that have a "universal" property: assigning messages in order of decreasing probability to codewords in order of increasing length gives an average length within a constant factor of the optimal one, for any source with positive entropy. How far that property holds for gaps is settled in the section on the best possible code below.

**Example (the gamma code of 6).** The gamma code of 6 is `11010`, 5 bits. 6 is binary `110`, so the offset is `10`, two bits long, and the length is `110`. The formula agrees: $2 \lfloor \log_2 6 \rfloor + 1 = 2 \times 2 + 1 = 5$. The gap of 6 in *oil*'s list takes exactly that.

### Gamma on the palladium and oil lists

For the rare term *palladium*:

| Gap | Length (unary) | Offset | Bits |
|---|---|---|---|
| 1467 | `11111111110` | `0110111011` | 21 |
| 54 | `111110` | `10110` | 11 |
| 271 | `111111110` | `00001111` | 17 |
| 3 | `10` | `1` | 3 |
| 6284 | `1111111111110` | `100010001100` | 25 |

The list takes 77 bits, more than the 64 of variable byte. Large gaps are where gamma is weak. Its unary length grows one bit for every doubling of the gap, so it spends about $2\log_2 G$ bits where VB spends about $\frac{8}{7}\log_2 G$, rounded up to whole bytes. The two exact lengths, $2\lfloor \log_2 G \rfloor + 1$ and $8\lceil (\lfloor \log_2 G \rfloor + 1)/7 \rceil$, divide the gaps into four ranges:

| Gap $G$ | Gamma bits | VB bits | Shorter code |
|---|---|---|---|
| 1 to 15 | 1 to 7 | 8 | gamma |
| 16 to 127 | 9 to 13 | 8 | VB |
| 128 to 255 | 15 | 16 | gamma |
| 256 and above | 17 or more | 16 or more | VB |

The two lengths are never equal, since one is odd and the other even. The last row holds for every larger gap. Write $k = \lfloor \log_2 G \rfloor \ge 8$. For $k = 8$ the lengths are 17 and 16. For $k \ge 9$, VB takes at most $8(k + 7)/7$ bits, and $2k + 1 > 8(k+7)/7$ is the same as $14k + 7 > 8k + 56$, that is $6k > 49$, which holds from $k = 9$ on. The script checks all four rows for every gap up to $2^{22}$. For the first ten postings of *oil* the comparison reverses:

| Gap | Gamma code | Bits | VB bits |
|---|---|---|---|
| 3 | `101` | 3 | 8 |
| 36 | `11111000100` | 11 | 8 |
| 41 | `11111001001` | 11 | 8 |
| 11 | `1110011` | 7 | 8 |
| 3 | `101` | 3 | 8 |
| 1 | `0` | 1 | 8 |
| 6 | `11010` | 5 | 8 |
| 18 | `111100010` | 9 | 8 |
| 2 | `100` | 3 | 8 |
| 5 | `11001` | 5 | 8 |

Gamma needs 58 bits for these ten gaps, against 80 for VB. Over the whole list of 1,038 postings it needs 5,728 bits, 5.5 bits per posting, against VB's 8.

Decoding the stream `10111111000100...` shows that the codes need no separators. Read 1s up to the first 0: there is one 1, so the offset has one bit. Read that bit (`1`) and restore the leading 1 to get binary `11`, which is 3. Then `111110` announces a five-bit offset, `00100`, giving binary `100100`, which is 36.

### How far a gamma code is from the best possible code

Whether twice the bits of $G$ is a good price depends on which gaps occur how often. A code can be short for some integers only by being long for others, so the best code for a collection depends on the probabilities of its gaps. A gamma code is fixed in advance and is not the best code for most collections. But whenever smaller gaps are at least as probable as larger ones, and the entropy defined below is above one bit, it is within a factor of 3 of the best code, whatever the probabilities are.

**Against writing $G$ in binary.** Manning, Raghavan and Schütze (2008, §5.3.2, p. 99) first take $\log_2 G$ bits as the benchmark: if the $2^n$ gaps from 1 to $2^n$ were equally likely, the optimal code would use $n$ bits for each. The gamma length satisfies $2\lfloor \log_2 G \rfloor + 1 \le 2\log_2 G + 1$, so a gamma code is at most one bit longer than twice that benchmark. Gaps are not equally likely, though, so the right benchmark is the [[entropy|entropy]].

**The lower bound (cited).** Let $P$ be a probability distribution on the positive integers, with $P(G)$ the probability of the gap $G$. Its **entropy** is

$$H(P) = -\sum_{G} P(G) \log_2 P(G),$$

measured in bits, where terms with $P(G) = 0$ are left out. A code that gives the gap $G$ a codeword of $\ell(G)$ bits has expected length $E[\ell] = \sum_G P(G)\,\ell(G)$. Manning, Raghavan and Schütze (2008, §5.3.2, p. 100) state that no code has an expected length below $H(P)$ "if certain conditions hold": no such code averages fewer bits per gap than the entropy. [[perplexity-and-source-coding|Perplexity and Source Coding]] proves the bound for every uniquely decodable code, prefix-free codes among them, and accounts for the bits each code of this page spends above it.

**The upper bound (proved here).** Write $\ell_\gamma(G) = 2\lfloor \log_2 G \rfloor + 1$ for the gamma length.

**Theorem.** Let $P$ be a distribution on the positive integers with $P(1) \ge P(2) \ge P(3) \ge \cdots$ and finite entropy. Then

$$E[\ell_\gamma] \le 2H(P) + 1.$$

*Proof.* Fix a gap $G$. The $G$ integers $1, 2, \ldots, G$ each have probability at least $P(G)$, because the probabilities do not increase, and their probabilities sum to at most 1. So $G \cdot P(G) \le 1$, that is, $G \le 1/P(G)$ whenever $P(G) > 0$. Taking logarithms, $\log_2 G \le \log_2 (1/P(G))$. Then

$$\ell_\gamma(G) = 2\lfloor \log_2 G \rfloor + 1 \le 2\log_2 G + 1 \le 2\log_2 \frac{1}{P(G)} + 1.$$

Multiply by $P(G)$ and sum over all gaps with $P(G) > 0$:

$$E[\ell_\gamma] = \sum_G P(G)\,\ell_\gamma(G) \le 2\sum_G P(G) \log_2 \frac{1}{P(G)} + \sum_G P(G) = 2H(P) + 1. \qquad \blacksquare$$

In words: when smaller gaps are never less probable than larger ones, the gamma code spends on average at most twice the entropy plus one bit. Dividing by $H(P)$ and using the lower bound gives the result in the form Manning, Raghavan and Schütze (2008, §5.3.2, p. 100) state it. For a distribution with $1 < H(P) < \infty$,

$$1 \le \frac{E[\ell_\gamma]}{H(P)} \le 2 + \frac{1}{H(P)} \le 3,$$

so gamma encoding is within a factor of 3 of the optimal code, and the factor approaches 2 as the entropy grows. A code with a guarantee of this kind, within a constant factor of optimal for every distribution of a class, is called **universal**. The term is from the paper that introduced the gamma code, "Universal codeword sets and representations of the integers" (Elias, 1975), whose property, as its abstract states it, lets messages be assigned to codewords in order of decreasing probability. For integers that are coded by their own codewords, that ordering is the hypothesis of the theorem above.

**Example (the factor of 3 needs its hypothesis).** "Gamma codes are within a factor of 3 of optimal for any distribution of gaps" is false as it stands. Take the distribution that gives probability $1/4$ to each of the four gaps $2^{20}, 2^{20}+1, 2^{20}+2, 2^{20}+3$. Its entropy is $\log_2 4 = 2$ bits, and a two-bit code is optimal. The gamma code spends $2 \times 20 + 1 = 41$ bits on each of the four, a ratio of 20.5. Manning, Raghavan and Schütze state the bound without proof and add that it "holds for any probability distribution P" (§5.3.2, p. 100), and they define a universal code in the same generality, as one within a factor of optimal "for an arbitrary distribution P". This distribution has entropy above one bit and breaks the bound, so the statement fails in that generality. Elias's property is not affected, because it lets the most probable message take the shortest codeword. A code for gaps cannot reorder its codewords: the gap $G$ must receive the codeword of the integer $G$. What the theorem above proves is the bound $E[\ell_\gamma] \le 2H(P) + 1$ under the hypothesis that probabilities do not increase with the size of the gap, and the example violates that hypothesis: the gap $2^{20}$ has probability $1/4$ and every smaller gap has probability 0.

**The gamma code wastes nothing.** For each $k \ge 0$ there are $2^k$ integers with $\lfloor \log_2 G \rfloor = k$, each with a code of $2k + 1$ bits. So

$$\sum_{G \ge 1} 2^{-\ell_\gamma(G)} = \sum_{k \ge 0} 2^k \cdot 2^{-(2k+1)} = \sum_{k \ge 0} 2^{-(k+1)} = 1.$$

Every infinite binary string begins with exactly one gamma code or consists only of 1s. If its first 0 is at position $k + 1$, the string begins with the gamma code whose offset is its next $k$ bits, and with no other, since the code is prefix-free. The sum equal to 1 says the same thing by weight: no bit pattern is left unused. The sum also identifies the one distribution for which gamma is exactly optimal, $P(G) = 2^{-\ell_\gamma(G)}$, which is between $1/(2G^2)$ and $2/G^2$. For that distribution $\ell_\gamma(G) = \log_2(1/P(G))$ for every $G$, so $E[\ell_\gamma] = H(P)$. Zobel and Moffat (2006, §8, p. 19) read codes this way in general: by Shannon's relation between a symbol's probability and its ideal codeword length, $\log_2(1/P)$, unary is the most efficient code when half of all values are 1, a quarter are 2 and so on, and gamma is the most efficient when $P(G)$ is about $1/(2G^2)$.

**On Reuters-21578.** Pool the 725,793 gaps of all the postings lists into one distribution. It has 8,911 distinct values and an entropy of 7.19 bits. So no single prefix-free code that gives each gap value one codeword can average fewer than 7.19 bits per posting on this index. The gamma code averages 8.63 bits, a ratio of 1.20, far inside the bound $2H + 1 = 15.37$. The measured distribution is not exactly nonincreasing, since counts of neighboring large gaps fluctuate. But the proof used only the inequality $G \cdot P(G) \le 1$, and here the largest value of $G \cdot P(G)$ is 0.308. The bound says nothing about codes that change from list to list, such as the Rice codes below, which can go under the pooled entropy by fitting a parameter to each list.

### The index size predicted from Zipf's law

The size of a gamma-coded index can be estimated from [[term-statistics|Zipf's law]] alone, before any index is built (Manning, Raghavan and Schütze, 2008, §5.3.2, pp. 101–103). Zipf's law gives the frequency of the term of each rank; the frequency gives the number of postings; the number of postings gives the gap size if gaps are assumed equal; and the gap size gives the gamma code length. Summing over all terms gives the size.

Write $N$ for the number of documents, $M$ for the number of distinct terms, and $L$ for the average number of tokens in a document.

1. **Relative frequencies.** By Zipf's law the collection frequency of the term of rank $i$ is proportional to $1/i$. Write its share of all tokens as $c/i$. The shares sum to 1, so $c \sum_{i=1}^{M} 1/i = c\,H_M = 1$, where $H_M$ is the $M$th harmonic number, and $c = 1/H_M \approx 1/\ln M$. For RCV1, $M = 400{,}000$ and $\ln M = 12.9$, which the authors round to $c \approx 1/13$. (The approximation is theirs. The exact value is $H_M = 13.48$, since $H_M$ is about $\ln M + 0.577$.)
2. **Occurrences per document.** A document of $L$ tokens contains the term of rank $i$ an expected $Lc/i$ times. For RCV1, $L = 200$ and $Lc = 200/13 \approx 15$, so the term of rank $i$ occurs about $15/i$ times per document.
3. **Blocks of terms.** Cut the ranked vocabulary into blocks of $Lc$ terms: block $j$ holds the ranks from $(j-1)Lc + 1$ to $jLc$. A term in block $j$ has rank $i \le jLc$, so it occurs at least $Lc/(jLc) = 1/j$ times per document on average. The estimate takes this lower bound and reads it as the fraction of documents that contain the term. A term in block $j$ then has $N/j$ postings.
4. **Equal gaps.** Assume the $N/j$ postings of a term in block $j$ are spread evenly over the $N$ documents. Every gap of the term is then $j$.
5. **Bits for one term.** A gap of $j$ takes $2\lfloor \log_2 j \rfloor + 1 \approx 2\log_2 j$ bits, so the postings list of one term in block $j$ takes about $(N/j) \times 2\log_2 j$ bits.
6. **Bits for the index.** A block has $Lc$ terms and there are $M/(Lc)$ blocks, so the postings take about

$$\sum_{j=1}^{M/(Lc)} Lc \cdot \frac{2N\log_2 j}{j} \ \text{bits}.$$

For RCV1, $N = 800{,}000$, $Lc = 15$ and $M/(Lc) = 400{,}000/15 \approx 26{,}667$ blocks. The sum $\sum_{j \le 26{,}667} (\log_2 j)/j$ is 74.8, so the total is $2 \times 800{,}000 \times 15 \times 74.8 \approx 1.80 \times 10^{9}$ bits, or 224 megabytes, the figure the authors report (p. 103; they round the number of blocks to 27,000, for which the sum gives 225). The measured size of the gamma-coded RCV1 index is 101 megabytes. The authors give two reasons for the difference: Zipf's law is not a very good approximation of RCV1's term frequencies, and gaps are not uniform (p. 103). They also report that the model predicts 251 megabytes with unrounded values, and that an index built for artificial terms whose frequencies follow the Zipf model compresses to 254 megabytes, so that the model's predictions are correct to the extent that its assumptions about term frequencies hold (p. 103).

The same derivation on Reuters-21578 uses $N = 10{,}788$, $M = 29{,}187$ and $L = 1{,}330{,}267 / 10{,}788 = 123.3$ tokens per story. Then $H_M = 10.86$, $Lc = 123.3/10.86 = 11.36$, and there are $29{,}187 / 11.36 \approx 2{,}570$ blocks. The sum gives 1.36 megabytes, or 1.39 with the exact length $2\lfloor \log_2 j \rfloor + 1$ in step 5, against the 0.783 megabytes measured below. The estimate is 1.7 times too large, where for RCV1 it was 2.2 times too large. One cause is visible in the counts. Step 3 counts a term's occurrences as if each fell in a different document, and the model so predicts 1.03 million postings. The collection has 725,793, because a term that occurs in a story occurs there 1.83 times on average. The estimate gives the order of magnitude of the index, not a prediction of its size.

### Delta codes: a shorter length field

The gamma code's weakness on large gaps lies in its unary length field, which grows by one bit for every doubling of the gap. Codes that encode the length itself more efficiently, such as the **delta** codes of Elias (1975), do better for large gaps. A delta code writes the number of binary digits of $G$ as a gamma code, followed by the same offset (Croft, Metzler and Strohman, 2010, §5.4.3, pp. 147–148). For 1467, which has 11 binary digits, that is the gamma code of 11, `1110011`, followed by the 10-bit offset `0110111011`. The result is 17 bits instead of gamma's 21. With $k = \lfloor \log_2 G \rfloor$, the gap has $k + 1$ binary digits, so the delta code takes $2\lfloor \log_2 (k+1) \rfloor + 1 + k$ bits. The delta codes of *palladium*'s five gaps, bit by bit:

| Gap | Binary digits | Gamma code of that count | Offset | Delta code | Bits |
|---|---|---|---|---|---|
| 1467 | 11 | `1110011` | `0110111011` | `11100110110111011` | 17 |
| 54 | 6 | `11010` | `10110` | `1101010110` | 10 |
| 271 | 9 | `1110001` | `00001111` | `111000100001111` | 15 |
| 3 | 2 | `100` | `1` | `1001` | 4 |
| 6284 | 13 | `1110101` | `100010001100` | `1110101100010001100` | 19 |

The list takes 65 bits as delta codes, against 77 as gamma codes and 64 as variable bytes. To decode the first delta code, read a gamma code: `1110011` is 11. The gap therefore has 11 binary digits, so read 10 more bits, `0110111011`, and restore the leading 1 to get `10110111011`, which is 1467.

For small gaps delta can be slightly longer: 2 takes 3 bits in gamma and 4 in delta. Comparing the two length formulas for every gap, the delta code is one bit longer for the gaps 2, 3 and 8 to 15, the same length for 1, 4 to 7 and 16 to 31, and shorter for every gap from 32 on (checked by the script up to $2^{20}$). Manning, Raghavan and Schütze's Exercise 5.9 (pp. 104–105) defines a variant of the delta code that gamma-codes the length of the offset, not the number of binary digits. Its code lengths differ from the delta lengths given here.

## Golomb and Rice codes: fitting the code to the list

Gamma and delta codes assume one distribution for every list, and a rare term's gaps and a frequent term's gaps are distributed very differently. A code with a parameter set from each list can follow the difference. The code that does this came from a problem with no index in it. Golomb (1966, p. 399) told it as a spy story: Secret Agent 00111 is at the roulette table, every spin is a favorable event except a zero, which comes up with probability 1/37, and a bartender with a binary channel charges for every bit sent home. Sending one bit per spin is, in Golomb's words, "shockingly inefficient" when the zero is so rare, and a junior code clerk proposes sending the lengths of the runs between zeros instead. Those run lengths follow the geometric distribution (p. 400).

Golomb's construction rests on one observation (p. 400). Choose $m$ so that $m$ favorable events in a row have probability $1/2$. A run of length $n + m$ is then half as likely as a run of length $n$, so its codeword should be one bit longer, and the code should have $m$ codewords of each length. For $m = 16$ decoding is simple: count the 1s before the first 0, say $A$ of them; the codeword then has $A + 5$ bits, its last five, beginning with that 0, give a number $R$ from 0 to 15, and the run length is $16A + R$. For the agent he takes $m = 25$; the exact solution of $(36/37)^m = 1/2$ is 25.3 (this page's arithmetic).

**Golomb** codes for gaps follow the same plan with a parameter $b$ fitted to each list. Write $G - 1 = qb + r$ with $0 \le r < b$; $G - 1$ is the run of documents without the term before the next document with it, Golomb's run length. The code is the quotient $q$ in unary, as $q$ ones and a zero, followed by the remainder $r$ in **truncated binary**: with $c = \lceil \log_2 b \rceil$, the first $2^c - b$ remainders are written in $c - 1$ bits, and each other remainder $r$ is written as the number $r + 2^c - b$ in $c$ bits (Pibiri and Venturini, 2021, §2.4, p. 8). For $b = 7$, $c = 3$ and $2^3 - 7 = 1$: the remainder 0 is `00`, and the remainders 1 to 6 are `010` to `111`. The gap 54 has $53 = 7 \times 7 + 4$, so its code is seven 1s and a 0 followed by `101`, 11 bits. A decoder reads $c - 1$ bits and reads one more only if their value is at least $2^c - b$.

A **Rice** code is the special case $b = 2^k$, where no remainder is shortened: the remainder takes exactly $k$ bits and the whole code takes $q + 1 + k$ (Zobel and Moffat, 2006, §8, p. 21). Golomb's $m = 16$ code is the Rice code with $k = 4$. For the gap 54 with $k = 5$: $53 = 1 \times 32 + 21$, so the code is `10` followed by `10101`, 7 bits, against 11 for gamma and 8 for VB.

Gaps are run lengths of exactly Golomb's kind when a term's documents are scattered at random. If a term occurs in a random subset of $f_t$ of the $N$ documents, the gaps follow a geometric distribution with parameter $p = f_t/N$, the probability that a document contains the term (Zobel and Moffat, 2006, §8, p. 22; Pibiri and Venturini, 2021, §2.4, p. 8). Golomb codes with a well-chosen $b$ are optimal prefix codes for geometric distributions (Gallager and Van Voorhis, 1975). ([[maximum-entropy-distributions|Maximum Entropy Distributions]] proves that the geometric distribution has the greatest entropy among distributions on the positive integers with a given mean, and compares it with the gaps of one Reuters term.) Golomb's rule then fixes the parameter: $b$ should satisfy $(1 - p)^b = 1/2$, so $b = \ln 2 / (-\ln(1-p))$, and since $-\ln(1 - p)$ is close to $p$ when $p$ is small, $b \approx 0.69/p$. The mean gap of the geometric distribution is $1/p$, so a good $b$ is about 0.69 times the mean gap (Zobel and Moffat, 2006, §8, p. 21; Pibiri and Venturini, 2021, §2.4, p. 8). Rice codes, restricted to powers of two, come close.

On the two lists the fitted parameter pays off:

- *Palladium*'s mean gap is $8079/5 = 1{,}616$, and $0.69 \times 1{,}616 = 1{,}115$, nearest to $2^{10}$. With $k = 10$ the five codes take 12, 11, 11, 11 and 17 bits, 62 in all, fewer than VB's 64 and the delta code's 65. For example, $1467 - 1 = 1 \times 1024 + 442$ gives `10` followed by `0110111010`.
- *Oil*'s mean gap is 10.4, and $0.69 \times 10.4 = 7.2$, nearest to $2^3$. With $k = 3$ the whole list of 1,038 postings takes 5,000 bits, 4.82 per posting, against 5,728 for gamma and 6,085 for delta. Of the Rice parameters $k = 0$ to 6, $k = 3$ gives the smallest total.

These totals are observations on two lists, not a comparison over the collection. For whole collections, Witten, Moffat and Bell recommend parameterized codes of this kind and show Golomb codes compressing better than gamma codes on large collections (as cited by Manning, Raghavan and Schütze, 2008, §5.4, p. 106). Zobel and Moffat (2006, §8, p. 22) report that an index of all words and numbers in their NewsWire collection, with Golomb-coded gaps and gamma-coded term frequencies, would occupy about 7 percent of the text's size.

The price is the parameter. It must be stored with each list and chosen before encoding, which is what the parameter-free gamma and delta codes avoid (Manning, Raghavan and Schütze, 2008, §5.3.2, pp. 100–101). When new postings are merged into a Golomb-coded list, the list must either be decoded and re-encoded with a new parameter, at a cost that would dominate the update, or keep its old parameter at a small risk of gradually worse compression (Zobel and Moffat, 2006, §8, p. 22).

## Every code on the whole of Reuters-21578

Two lists can mislead, so each code was applied to every postings list of Reuters-21578, 725,793 postings in all. Of the three parameter-free codes, delta is the smallest, then gamma, then variable byte. The sizes are in megabytes of a million bytes, rounded to three decimals, and bits per posting rounded to two:

| Encoding of the docIDs | Size | Bits per posting |
|---|---|---|
| 32-bit integers | 2.903 MB | 32.00 |
| Fixed 14-bit integers, the fewest that can hold 10,788 | 1.270 MB | 14.00 |
| VB on the docIDs themselves, no gaps | 1.445 MB | 15.93 |
| Gamma on the docIDs themselves, no gaps | 2.173 MB | 23.95 |
| VB on gaps | 0.868 MB | 9.57 |
| Gamma on gaps | 0.783 MB | 8.63 |
| Delta on gaps | 0.733 MB | 8.08 |
| zlib (level 9) on the 32-bit gaps | 0.909 MB | 10.02 |

Three comparisons in the table carry the argument.

- **Gaps matter more than the choice of code.** VB on raw docIDs saves half of the 32-bit size; VB on gaps saves 70 percent.
- **Even the simplest gap code beats a fixed-width encoding** sized exactly to the collection, while the same codes on raw docIDs do not.
- **A general-purpose compressor, applied naively, does worse.** zlib, which knows nothing of the structure of postings, loses to every integer code on gaps here.

The last comparison is narrow: it concerns zlib applied to the whole array of 32-bit gaps. Petri and Moffat (2018, Table II) applied newer general-purpose libraries to each long list after variable byte coding, on the Gov 2 collection with docIDs assigned in URL order. Variable byte followed by XZ took 3.39 bits per docID gap, against 8.79 for variable byte alone and 3.37 for interpolative coding, the most compact method in their table, and they report decoding rates only moderately slower than those of the tailored methods.

The delta code is the smallest of the three parameter-free codes, at 8.08 bits per posting, 0.90 bits above the 7.19-bit entropy of the pooled gap distribution. For RCV1, Manning, Raghavan and Schütze (2008, Table 5.6, p. 103) report the sizes below; the 400 megabytes are 100 million postings at four bytes each.

| Structure | Method | RCV1 size |
|---|---|---|
| Postings (docIDs) | 32-bit integers | 400 MB |
| | Variable byte codes on gaps | 116 MB |
| | Elias gamma codes on gaps | 101 MB |

The averages hide a strong dependence on the term.

**Example (terms in a thousand or more stories).** For terms that occur in a thousand or more stories, gamma is smaller than variable byte by a wide margin: 3.4 bits per posting against 8. In those lists two thirds of the gaps are 1, 2 or 3. Gamma spends 1 to 3 bits on each, while variable byte cannot go below 8. The figure groups terms by document frequency:

{{figure: bits-per-posting.svg | Average bits per posting for variable byte and gamma codes on Reuters-21578, grouping terms by document frequency, with each group's share of all postings in parentheses. Compare the two bars of each group from left to right and notice where their order changes. For rare terms the gaps are large, and gamma costs more than variable byte. For terms in a thousand or more stories, two thirds of the gaps are 1, 2 or 3, variable byte cannot go below 8 bits, and gamma averages 3.4. Because terms in a hundred or more stories hold three quarters of all postings, gamma wins overall.}}

The crossover is at document frequencies of about a hundred. Below it variable byte is smaller, and from the 100 to 999 band upward gamma is. Rare terms, which make up most of the dictionary, cost gamma more. Frequent terms, which hold most of the postings, cost it much less. The size of an index is dominated by its long lists, so the code that is better on long lists wins; that is the [[term-statistics|Zipf's law]] skew at work. The same skew decides what a [[stop-words|stop list]] saves. Manning, Raghavan and Schütze (2008, §5.1, p. 86) note that a list of 150 stop words removes a quarter or more of RCV1's postings, but that the reduction does not carry over to the compressed index, because the lists of frequent words need only a few bits per posting after compression.

## Decoding speed: byte-aligned, word-aligned and SIMD codes

Gamma wins on size, and it usually loses on speed. A bit-level code is expensive to decode because the boundaries between codes usually fall in the middle of a machine word, so decoding needs many shifts and masks; query processing is therefore more expensive with gamma codes than with variable byte codes (Manning, Raghavan and Schütze, 2008, §5.3.2, pp. 103–104). Croft, Metzler and Strohman (2010, §5.4.4, pp. 148–149) put it from the processor's side: processors are built to handle bytes, so byte-aligned codes compress and decompress faster, and the Galago engine that accompanies their book uses v-byte exclusively.

Whether saved bits are worth their decoding time depends on the machine. Croft, Metzler and Strohman (2010, §5.4, p. 141) give a model. Suppose a processor can handle $p$ postings per second and memory can supply $m$, so that without compression the system handles $\min(m, p)$ postings per second. A code with compression ratio $r$ lets memory supply $mr$ postings per second, and decoding slows the processor by a factor $d < 1$, so the system handles $\min(mr, dp)$. Compression helps only when the processor is faster than memory, $p > m$, and the best code balances the two, $mr = dp$. A code that saves more bits but decodes much more slowly can lose. The same authors observe that the best choice is therefore tied to the hardware of the day, and that many newer schemes are designed to make decoding more predictable for the processor, and so faster (§5.4.6, p. 151).

The measurements most often cited for byte codes are Scholer, Williams, Yiannis and Zobel's (2002). Their abstract reports that simple byte-aligned codes halved query evaluation time compared with the most compact Golomb–Rice bitwise schemes; that even when the index fit entirely in memory, byte-aligned codes evaluated queries faster than an uncompressed index; and that the cost in space was modest, indexes of about 13 percent of the collection's size against about 10 percent for the most compact schemes. Manning, Raghavan and Schütze (2008, §5.4, p. 106), who base their variable byte section on that paper, summarize it as queries processed twice as fast as with bit-level compressed or uncompressed indexes, with a 30 percent penalty in compression ratio against the best bit-level method. Their own advice is that variable byte codes give most IR systems an excellent trade-off between time and space, and that bit-level codes are for when disk space is scarce (§5.3.1, p. 98).

Later codes keep the speed of byte-aligned codes and recover some of their lost bits, by decoding several gaps at a time.

- **Word-aligned codes** such as Simple-9 (Anh and Moffat, 2005) pack as many small gaps as fit into each 32-bit word, with 4 bits of the word saying how the other 28 are divided: twenty-eight 1-bit numbers, fourteen 2-bit numbers, nine 3-bit numbers and so on, nine arrangements in all (Pibiri and Venturini, 2021, §3.2, p. 15). The authors' abstract reports "extremely fast decoding" with better compression than other high-throughput representations.
- **Patched frame of reference** (PFOR, or PForDelta on gaps; Zukowski, Héman, Nes and Boncz, 2006) codes gaps in blocks of 128 with a small bit width chosen to fit most of them (one width for a whole page of blocks in the original, one per block in later variants such as OptPFD), and stores the few larger values, the exceptions, separately (Lemire and Boytsov, 2015, §2.8). One large gap then no longer forces a wide width on its whole block (Pibiri and Venturini, 2021, §3.3, p. 16).
- **SIMD codecs** decode several integers at once with the vector instructions of current processors. Lemire and Boytsov (2015, §1, Table I) report 2,300 million 32-bit integers per second for their SIMD-BP128 on a 3.4 GHz Core i7, against 1,024 million reported for PFOR in 2006 on a 3 GHz Pentium 4, with the caution that such figures "cannot be directly compared since hardware, compilers, benchmarking methodology, and data sets differ". The same authors state that variable byte is twice as fast to decode as Elias gamma and delta codes, and that Golomb and Rice codes are much slower than variable byte (§2.1 and §2.3).

Pibiri and Venturini (2021) survey these and other methods. [[modern-postings-compression|Modern Postings Compression]] works these codes, and the Elias–Fano representation, bit by bit on the Reuters-21578 postings of this page. Production engines use binary-packed blocks. Lucene 10.0's postings format, for example, stores the difference between each docID and the previous one, which is the gap of this page, in packed blocks of 128 integers that share one bit width, with skip data interleaved between the blocks (Apache Software Foundation, Lucene 10.0.0 documentation). Skip data lets a query jump over blocks it does not need, which connects compression to the [[skip-pointers|skip pointers]] used in postings intersection, and a compressed index lets a large share of a production index be served from memory, as [[search-at-scale|Search at Scale]] describes.

## Making the gaps smaller: docID reassignment

Every code above takes the gaps as given, and the gaps depend on how docIDs are assigned. If documents that share many terms receive nearby docIDs, the postings lists of those terms contain runs of small gaps, which compress better. **DocID reassignment** reorders the collection before indexing, assigning nearby numbers to the documents of one cluster, such as one time period or one web site (Manning, Raghavan and Schütze, 2008, §5.4, p. 106). For web pages a simple and effective order is the lexicographic order of their URLs (Silvestri, 2007), which Pibiri and Venturini (2021, §3, p. 14) use in their experiments. Under that order, half of the gaps in their ClueWeb09 collection are 1 (§2.11, p. 12), against 15 percent in Reuters-21578 in filing order; the two figures come from different collections and orders.

Filing order is itself a weak form of clustering. Zobel and Moffat (2006, §8, p. 23) observe that when documents are chronological, terms tend to cluster; in the Associated Press stories of TREC, *hurricane* has two clusters, one for Hurricane Gilbert in September 1988 and one for Hurricane Hugo in September 1989. Reuters-21578 shows the effect in a mild form. Shuffling its docIDs into a random order, with 30 different random seeds, raises the gamma-coded size from 0.783 to a median of 0.815 megabytes (interquartile range 0.815 to 0.816), about 4 percent. The VB size rises from 0.868 to a median of 0.876 megabytes. Orderings designed to put similar documents together, such as URL order, are what produce the large savings.

The same gap technique applies to the other numbers in a posting. Positions within a document are sorted, so they too are stored as gaps between successive occurrences. Croft, Metzler and Strohman (2010, §5.4.5, pp. 149–151) work an example: the positions 6, 17 and 197 of *tropical* in one document become 6, 11 and 180, while the counts of occurrences per document are not delta-encoded, because they are not in ascending order and their differences could be negative. Term frequencies are mostly small numbers already and are encoded with the same variable-length codes.

All of this compression is lossless, and it applies unchanged to any index whose postings are sorted integers. The vector indexes used for retrieval with learned embeddings are compressed differently: [[product-quantization|product quantization]] represents each vector by a short code made of its quantization indices in low-dimensional subspaces, from which distances are only estimated (Jégou, Douze and Schmid, 2011); quantization discards information, so it belongs with the lossy methods of the first section. [[vector-search-on-disk-and-with-filters|Vector Search on Disk and with Filters]] trains a refinement of it, the anisotropic quantization behind ScaNN, and keeps the full vectors on a solid-state drive for a graph index.

## Terms used on this page

- **Posting**: one docID in a postings list; positions and frequencies are counted separately.
- **Gap** (or *d*-gap): the difference between consecutive docIDs in a sorted postings list; the first docID is stored as it is.
- **Lossless** and **lossy** compression: compression from which the original can, or cannot, be reconstructed exactly.
- **Variable-length code**: a code that gives small numbers short codewords and large numbers long ones.
- **Variable byte (VB) code**: a code in whole bytes, each with 7 data bits and a **continuation bit**.
- **Unary code**: a number $n$ written as $n$ 1s followed by a 0.
- **Elias gamma code**: the length of the offset in unary, followed by the **offset**, the number's binary form without its leading 1.
- **Elias delta code**: the number of binary digits as a gamma code, followed by the offset.
- **Golomb code** with parameter $b$: the quotient of $G - 1$ by $b$ in unary, followed by the remainder in **truncated binary**; a **Rice code** is a Golomb code with $b$ a power of two.
- **Prefix-free**: no codeword is the beginning of another, so codes can be concatenated without separators.
- **Parameter-free**: defined without any property of the collection.
- **Entropy** $H(P)$: the expected value of $\log_2(1/P(G))$, the least average number of bits per gap any prefix-free code can achieve.
- **Universal code**: a code within a constant factor of the optimal expected length for every distribution of a class.
- **Byte-aligned** and **word-aligned** codes: codes whose codewords end on byte boundaries, or that pack several numbers into one machine word.
- **DocID reassignment**: numbering documents so that similar ones receive nearby docIDs.

## Worked problems

The first three problems adapt exercises from chapter 5 of Manning, Raghavan and Schütze (2008) with new numbers, solved in this page's own words. The fourth is posed on the *palladium* list. The exercise on dictionary block sizes is worked in [[dictionary-compression|Dictionary Compression]]. The script `tools/experiments/indexing/compression_examples.py` checks every code and total.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 5.5).** Compute the variable byte and gamma codes for the postings list 905, 18842, 337761, 25600140, using gaps where possible, and write the binary codes in 8-bit blocks.

*Solution.* The first entry has no predecessor and is encoded as it stands. The other three become gaps: $18842 - 905 = 17937$, $337761 - 18842 = 318919$, and $25600140 - 337761 = 25262379$. For variable byte, split each binary form into 7-bit groups from the right, pad the leftmost group with zeros, and prefix each group with a continuation bit, 1 on the last byte and 0 on the others. The four gaps have 10, 15, 19 and 25 binary digits, so they need 2, 3, 3 and 4 groups, 12 bytes in all:

| Number | Binary | 7-bit groups | VB code |
|---|---|---|---|
| 905 | `1110001001` | `0000111` `0001001` | `00000111 10001001` |
| 17937 | `100011000010001` | `0000001` `0001100` `0010001` | `00000001 00001100 10010001` |
| 318919 | `1001101110111000111` | `0010011` `0111011` `1000111` | `00010011 00111011 11000111` |
| 25262379 | `1100000010111100100101011` | `0001100` `0000101` `1110010` `0101011` | `00001100 00000101 01110010 10101011` |

For the gamma codes, drop the leading 1 of each binary form to get the offset, and write the offset's length in unary:

| Number | Offset | Unary length | Bits |
|---|---|---|---|
| 905 | `110001001` (9 bits) | nine 1s and a 0 | 19 |
| 17937 | `00011000010001` (14 bits) | fourteen 1s and a 0 | 29 |
| 318919 | `001101110111000111` (18 bits) | eighteen 1s and a 0 | 37 |
| 25262379 | `100000010111100100101011` (24 bits) | twenty-four 1s and a 0 | 49 |

Each code takes twice its offset length plus one bit, so the four codes take $19 + 29 + 37 + 49 = 134$ bits. Written one after another in 8-bit blocks, with two zero bits of padding in the last block ($17 \times 8 = 136$), they fill 17 bytes:

```text
11111111 10110001 00111111 11111111 10000110 00010001 11111111 11111111
11000110 11101110 00111111 11111111 11111111 11111010 00000101 11100100
10101100
```

With gaps this large the gamma code is the longer one, 134 bits against 96, as the table of ranges in the section on gamma codes predicts for gaps of 256 and more.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 5.6).** The postings list 5, 12, 13, 14, 20, 75, 76, 290, 292, 295, 17000 has the gaps 5, 7, 1, 1, 6, 55, 1, 214, 2, 3, 16705. With variable byte encoding, find the largest gap that fits in one byte, the largest that fits in two, and the number of bytes the list needs.

*Solution.* The answers are 127, 16,383, and 14 bytes. One byte carries 7 data bits, so the largest one-byte gap is $2^7 - 1 = 127$. Two bytes carry 14, so the largest two-byte gap is $2^{14} - 1 = 16{,}383$. Of the eleven gaps, 214 exceeds 127 but not 16,383 and takes two bytes; 16705 exceeds 16,383 and takes three, since three bytes carry 21 bits. The other nine take one byte each. The total is $9 + 2 + 3 = 14$ bytes, 112 bits. For comparison, the gamma codes of the same gaps take $5 + 5 + 1 + 1 + 5 + 11 + 1 + 15 + 3 + 3 + 29 = 79$ bits: most of these gaps are below 16, where gamma is the shorter code. The gap 16705, with 15 binary digits, costs $2 \times 14 + 1 = 29$ bits in gamma against 24 in variable byte, but the small gaps more than make up the difference.

**Problem 3 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 5.8).** Reconstruct the gaps and then the postings from the gamma-coded sequence `110011110100100111110010001110001`.

*Solution.* The gaps are 5, 12, 2, 40, 9 and the postings are 5, 17, 19, 59, 68. Decode one code at a time: count 1s up to the first 0, read that many offset bits, and restore the leading 1.

| Unary length | Offset | Binary with leading 1 | Gap |
|---|---|---|---|
| `110` | `01` | `101` | 5 |
| `1110` | `100` | `1100` | 12 |
| `10` | `0` | `10` | 2 |
| `111110` | `01000` | `101000` | 40 |
| `1110` | `001` | `1001` | 9 |

The five codes use $5 + 7 + 3 + 11 + 7 = 33$ bits, the whole sequence. Adding up the gaps gives the postings: 5, $5 + 12 = 17$, $17 + 2 = 19$, $19 + 40 = 59$, $59 + 9 = 68$.

**Problem 4.** Decode the delta-coded stream of *palladium*, `11100110110111011` `1101010110` `111000100001111` `1001` `1110101100010001100` (written here with spaces between the codes, which the stored stream does not have), and recover the docIDs.

*Solution.* The docIDs are 1467, 1521, 1792, 1795, 8079. Each delta code starts with a gamma code that gives the number of binary digits of the gap.

1. `1110011` is the gamma code of 11. Read $11 - 1 = 10$ offset bits, `0110111011`, and restore the leading 1: `10110111011` is 1467.
2. `11010` is the gamma code of 6. The 5 offset bits `10110` give `110110`, which is 54.
3. `1110001` is the gamma code of 9. The 8 offset bits `00001111` give `100001111`, which is 271.
4. `100` is the gamma code of 2. The single offset bit `1` gives `11`, which is 3.
5. `1110101` is the gamma code of 13. The 12 offset bits `100010001100` give `1100010001100`, which is 6284.

The decoder knew where each code ended without the spaces: the gamma code is prefix-free, and it announces exactly how many bits follow. Adding up the gaps: 1467, $1467 + 54 = 1521$, $1521 + 271 = 1792$, $1792 + 3 = 1795$, $1795 + 6284 = 8079$.

## A code saves space when it expects the right gaps, and time when it suits the machine

Postings shrink without loss to about a quarter of their size because sorted lists become gaps and the gaps are mostly small: on Reuters-21578, variable byte codes on gaps took the postings from 2.903 to 0.868 megabytes, and delta codes reached 0.733. Under that result runs one principle, which this page assembles from its sources' pieces. A code's lengths state the distribution of numbers it expects, $2^{-\ell}$ for a codeword of $\ell$ bits. A fixed width expects every docID to be equally likely; variable byte expects every gap below 128 to be; gamma expects probabilities near $1/(2G^2)$; a Golomb code expects a term's documents to fall at random. A code compresses well as far as its expectation matches the gaps, and the entropy measures the distance: gamma's 8.63 bits per posting against the pooled entropy of 7.19, and gamma's loss on *palladium*, whose large gaps it does not expect; a Rice code whose parameter is fitted to *oil* reaches 4.82. DocID reassignment works from the other side, changing the gaps to fit the codes. The second expectation is the machine's. A saved bit is worth only what decoding it costs, which is why byte-aligned codes, larger than bit-level codes, gave faster queries, and why later codes are built around words, blocks and vector instructions.

[[modern-postings-compression|Modern Postings Compression]] works binary packing, patched coding, Simple-9 and the Elias–Fano representation on the same Reuters-21578 postings, and finds Elias–Fano the smallest code it measures, at 6.91 bits per posting. [[perplexity-and-source-coding|Perplexity and Source Coding]] proves the source coding bound and Kraft's inequality, and works the Kraft sums of the gamma, delta, variable byte and Rice codes and a Rice code's implied distribution. [[dictionary-compression|Dictionary Compression]] roughly halves the other part of the index by its layout alone. [[skip-pointers|Skip Pointers]] shows how a query avoids reading stretches of a list it does not need. [[building-an-indexing-pipeline|Building an Indexing Pipeline]] runs a plain Python indexer built with NLTK over Reuters-21578 and measures what each of its choices costs, among them a dictionary of Python sets that takes about sixty times the space of variable byte postings.

## References

- Anh, V. N., and Moffat, A. (2005). Inverted index compression using word-aligned binary codes. *Information Retrieval*, 8(1), 151–166. Abstract only.
- Apache Software Foundation. *Apache Lucene 10.0.0* documentation: `Lucene912PostingsFormat`. https://lucene.apache.org/core/10_0_0/core/org/apache/lucene/codecs/lucene912/Lucene912PostingsFormat.html. Accessed 20 December 2026.
- Carmel, D., Cohen, D., Fagin, R., Farchi, E., Herscovici, M., Maarek, Y. S., and Soffer, A. (2001). Static index pruning for information retrieval systems. In *Proceedings of SIGIR 2001*, 43–50. Abstract only.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §5.4 (pp. 140–151). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Elias, P. (1975). Universal codeword sets and representations of the integers. *IEEE Transactions on Information Theory*, 21(2), 194–203. Abstract only.
- Gallager, R. G., and Van Voorhis, D. C. (1975). Optimal source codes for geometrically distributed integer alphabets. *IEEE Transactions on Information Theory*, 21(2), 228–230. Abstract only.
- Golomb, S. W. (1966). Run-length encodings. *IEEE Transactions on Information Theory*, 12(3), 399–401.
- Jégou, H., Douze, M., and Schmid, C. (2011). Product quantization for nearest neighbor search. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 33(1), 117–128. Abstract only.
- Lemire, D., and Boytsov, L. (2015). Decoding billions of integers per second through vectorization. *Software: Practice and Experience*, 45(1), 1–29. Authors' preprint (arXiv:1209.2137v6, 2014); section and table numbers follow it.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 5: chapter introduction (pp. 85–86), §5.1 (pp. 86–87), §5.3 with Tables 5.3–5.6 (pp. 95–104), Exercises 5.5, 5.6, 5.8 and 5.9 (pp. 104–105), §5.4 (pp. 105–106). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Petri, M., and Moffat, A. (2018). Compact inverted index storage using general-purpose compression libraries. *Software: Practice and Experience*, 48(4), 974–982. Accepted manuscript.
- Pibiri, G. E., and Venturini, R. (2021). Techniques for inverted index compression. *ACM Computing Surveys*, 53(6), article 125. Authors' preprint (arXiv:1908.10598v2, 2020); section and page numbers follow it.
- Scholer, F., Williams, H. E., Yiannis, J., and Zobel, J. (2002). Compression of inverted indexes for fast query evaluation. In *Proceedings of SIGIR 2002*, 222–229. Abstract only.
- Silvestri, F. (2007). Sorting out the document identifier assignment problem. In *Proceedings of ECIR 2007*, 101–112. Cited from Pibiri and Venturini (2021).
- Thiel, L. H., and Heaps, H. S. (1972). Program design for retrospective searches on large data bases. *Information Storage and Retrieval*, 8(1), 1–20. Cited from Lemire and Boytsov (2015) and Pibiri and Venturini (2021).
- Witten, I. H., Moffat, A., and Bell, T. C. (1999). *Managing Gigabytes: Compressing and Indexing Documents and Images*, 2nd edition. Morgan Kaufmann. Cited from Manning, Raghavan and Schütze (2008).
- Zobel, J., and Moffat, A. (2006). Inverted files for text search engines. *ACM Computing Surveys*, 38(2), article 6, §8 (pp. 19–24) and §13 (pp. 43–44).
- Zukowski, M., Héman, S., Nes, N., and Boncz, P. (2006). Super-scalar RAM-CPU cache compression. In *Proceedings of ICDE 2006*, 59. Abstract only.
