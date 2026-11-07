---
title: Index Compression
summary: Making the inverted index small and fast. Why compression speeds up search, compressing the dictionary as a string with blocking and front coding, storing postings as gaps, variable byte and Elias gamma codes with worked examples, and modern word-aligned and SIMD codecs.
tags: information retrieval, indexing, compression, algorithms
topic: text-processing-and-indexing
---

The postings of the Reuters RCV1 collection contain about 100 million document identifiers. Stored as 32-bit integers, they occupy 400 megabytes. Encoded with the two simple codes described in this article, the same postings occupy about 116 megabytes with variable byte codes and about 101 megabytes with Elias gamma codes, roughly a quarter of the original size (Manning, Raghavan, and Schütze, 2008, §5.3). The dictionary can be reduced from 11.2 megabytes to about 5.9. None of this loses any information.

Compression matters for speed as well as space. A compressed index lets more of the postings stay in memory, and the parts that must be read from disk transfer faster. Decompressing simple codes is quick, so reading compressed postings and decoding them is usually faster than reading uncompressed postings. This article covers the classic methods for the dictionary and the postings, following Manning, Raghavan, and Schütze (2008, ch. 5), and then the codes used in current systems.

## Lossless and lossy

The compression in this article is **lossless**: the original index can be reconstructed exactly. Several earlier steps in text processing are, in effect, **lossy** compression. [[stop-words|Stop-word removal]], [[token-normalization|case folding]], and [[stemming-and-lemmatization|stemming]] each discard distinctions to make the index smaller, and the discarded information cannot be recovered. **Static index pruning** goes further, removing postings that are unlikely to affect the top results of any query (Carmel et al., 2001). Lossy methods change what the index can answer. Lossless methods only change how it is stored.

## Compressing the dictionary

The dictionary is small compared with the postings, but it should stay in memory, since every query consults it. The RCV1 dictionary has about 400,000 terms.

**Fixed-width entries.** The simplest layout is an array of fixed-size entries, each with 20 bytes for the term, 4 bytes for its document frequency, and 4 bytes for a pointer to its postings list. At 28 bytes per entry, the dictionary needs $400{,}000 \times 28 = 11.2$ megabytes. Most of that is wasted, because the average English term is about 8 characters long, while the 20-byte field must fit the longest terms, and still cannot fit some.

**Dictionary as a string.** Store all the terms, sorted, in one long string, and give each array entry a pointer into that string instead of the term itself. A pointer to one of about 3.2 million character positions needs 3 bytes. Each entry now needs 4 bytes for frequency, 4 for the postings pointer, 3 for the term pointer, and an average of 8 characters in the string, a total of 19 bytes, or $400{,}000 \times 19 = 7.6$ megabytes.

**Blocking.** Group the terms into blocks of $k$ and keep a string pointer only for the first term of each block, storing each term's length as a single byte before it in the string. With $k = 4$, each block saves three 3-byte pointers (9 bytes) and adds four 1-byte lengths (4 bytes), a net saving of 5 bytes per four terms. That removes $400{,}000 / 4 \times 5 = 500{,}000$ bytes, bringing the dictionary to 7.1 megabytes. The cost is lookup speed: binary search finds the right block, and then the terms within the block are scanned in sequence.

**Front coding.** Sorted terms share prefixes with their neighbors, so within a block the shared prefix can be written once. The four terms *automata*, *automate*, *automatic*, and *automation* are stored with blocking as

```text
8automata8automate9automatic10automation
```

which is 40 characters. With front coding, the common prefix *automat* is written once, followed by each term's remaining characters:

```text
8automat*a1◊e2◊ic3◊ion
```

Here `8automat*a` gives the first term, of length 8, with `*` marking the end of the shared prefix *automat*. Each later term is then given by the number of extra characters, a `◊`, and those characters: `1◊e` is *automate*, `2◊ic` is *automatic*, and `3◊ion` is *automation*. The block shrinks from 40 characters to 22. Front coding brings the RCV1 dictionary to about 5.9 megabytes (Manning, Raghavan, and Schütze, 2008, §5.2).

## Compressing the postings: gaps

A postings list is a sorted sequence of docIDs, and docIDs in a large collection are large numbers. The key observation is that a sorted list can be stored as the differences between consecutive entries, called **gaps** or *d*-gaps, from which the original list is recovered by adding them up. Manning, Raghavan, and Schütze (2008, §5.3) give three lists:

| Term | docIDs | Gaps |
|---|---|---|
| the | 283042, 283043, 283044, 283045 | 283042, 1, 1, 1 |
| computer | 283047, 283154, 283159, 283202 | 283047, 107, 5, 43 |
| arachnocentric | 252000, 500100 | 252000, 248100 |

Frequent terms, which have the longest lists, have the smallest gaps, often 1. Rare terms have large gaps, but their lists are short. This is the distribution described by [[term-statistics|Zipf's law]], and it is what makes postings compressible: most of the numbers stored in an index are small. A **variable-length code**, which uses few bits for small numbers and more bits for large ones, exploits it.

## Variable byte codes

**Variable byte** (VB) encoding uses a whole number of bytes for each gap. The low 7 bits of each byte carry data, and the high bit, the **continuation bit**, marks the last byte of a number. In the convention of Manning, Raghavan, and Schütze, it is set to 1 on the last byte and 0 on the others. Many implementations use the opposite convention, setting the bit to 1 when more bytes follow. Either works, as long as the encoder and decoder agree. To encode a gap, split its binary representation into 7-bit groups:

| Gap | VB encoding |
|---|---|
| 1 | `10000001` |
| 5 | `10000101` |
| 130 | `00000001 10000010` |
| 824 | `00000110 10111000` |
| 214577 | `00001101 00001100 10110001` |

For 824, the binary representation is `110 0111000`, which splits into the 7-bit groups `0000110` and `0111000`. The first byte carries `0000110` with continuation bit 0, and the last carries `0111000` with continuation bit 1. A decoder reads bytes, accumulating 7 bits at a time, until it reads a byte whose high bit is 1. Gaps below 128 take one byte, and gaps below 16,384 take two.

VB codes are simple and fast to decode, because they work on whole bytes, and they reduce RCV1's postings from 400 to about 116 megabytes.

## Elias gamma codes

Byte alignment wastes space on small gaps: a gap of 1, the most common value in many lists, still takes eight bits. **Bit-level codes** can do better. The **Elias gamma code** (Elias, 1975) represents a positive integer $G$ in two parts:

- the **offset**: $G$ in binary with the leading 1 removed, since every positive integer's binary form begins with 1;
- the **length**: the number of bits in the offset, written in **unary**, as that many 1s followed by a 0.

The code is the length followed by the offset. For 13, binary `1101`, the offset is `101`, three bits long, so the length is `1110`, and the code is `1110101`:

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

A gamma code for $G$ takes $2\lfloor \log_2 G \rfloor + 1$ bits, about twice the minimum needed to write $G$ in binary. The code is **prefix-free**, meaning no code is the beginning of another, so a sequence of codes can be decoded without separators: read 1s until a 0 to learn the length, then read that many bits of offset. It is also **parameter-free**, so it needs no tuning to a particular collection. Gamma codes reduce RCV1's postings to about 101 megabytes, smaller than VB. Codes that encode the length itself more efficiently, such as Elias **delta** codes, do better for large gaps. **Golomb** and **Rice** codes, which take a parameter fitted to each list, do better still when gaps follow a geometric distribution (Witten, Moffat, and Bell, 1999).

## Size against speed

Bit-level codes produce smaller indexes, but decoding them means extracting individual bits, which processors do slowly. Scholer, Williams, Yiannis, and Zobel (2002) found that byte-aligned codes gave faster query processing than bit-aligned ones despite being larger, because decoding speed mattered more than the size difference. Later work has pushed further in the same direction, toward codes designed for how processors actually work:

- **Word-aligned codes** such as Simple-9 pack as many small gaps as fit into each 32-bit word, using a few bits of the word to say how they are packed (Anh and Moffat, 2005).
- **PForDelta** encodes blocks of, typically, 128 gaps with a fixed bit width chosen to fit most of them, and stores the few large exceptions separately, so that most values can be decoded with no branching (Zukowski, Héman, Nes, and Boncz, 2006).
- **SIMD codecs** decode several integers at once using the vector instructions of modern processors, reaching billions of integers per second (Lemire and Boytsov, 2015).

Pibiri and Venturini (2021) survey these and other methods. Production search engines typically use block-based codes of this kind, often combined with skip information that lets a query jump over blocks it does not need, which connects compression to the [[boolean-retrieval|skip pointers]] used in postings intersection.

## Making gaps smaller

Gaps depend on how docIDs are assigned. If documents that share many terms receive nearby docIDs, the postings lists of those terms contain runs of small gaps, which compress better. **DocID reassignment** reorders the collection before indexing, for example by clustering similar documents or, on the web, sorting pages by URL so that pages from the same site are adjacent (Silvestri, 2007). Reassignment can substantially reduce index size without changing any code.

The same gap technique applies to the positions in a positional index: positions within a document are stored as gaps between successive occurrences, and term frequencies, which are mostly small numbers, are encoded with the same variable-length codes.

## Summary

| Structure | Method | RCV1 size |
|---|---|---|
| Dictionary | Fixed-width entries | 11.2 MB |
| | Dictionary as a string | 7.6 MB |
| | String with blocking, $k = 4$ | 7.1 MB |
| | Blocking and front coding | 5.9 MB |
| Postings (docIDs) | 32-bit integers | 400 MB |
| | Variable byte codes on gaps | 116 MB |
| | Elias gamma codes on gaps | 101 MB |

The first three dictionary sizes and the uncompressed postings size are computed in this article. The front-coding and compressed postings sizes are those reported by Manning, Raghavan, and Schütze (2008, §§5.2–5.3).

Compression is what makes many other design decisions affordable. It is one reason web engines can keep [[stop-words|stop words]] in the index, since their long lists of small gaps compress to very little, and it lets a large share of a production index be served from memory, as described in [[search-at-scale|search at scale]].

## References

- Anh, V. N., and Moffat, A. (2005). Inverted index compressed using word-aligned binary codes. *Information Retrieval*, 8(1), 151–166.
- Carmel, D., Cohen, D., Fagin, R., Farchi, E., Herscovici, M., Maarek, Y. S., and Soffer, A. (2001). Static index pruning for information retrieval systems. In *Proceedings of SIGIR 2001*, 43–50.
- Elias, P. (1975). Universal codeword sets and representations of the integers. *IEEE Transactions on Information Theory*, 21(2), 194–203.
- Lemire, D., and Boytsov, L. (2015). Decoding billions of integers per second through vectorization. *Software: Practice and Experience*, 45(1), 1–29.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 5. Cambridge University Press.
- Pibiri, G. E., and Venturini, R. (2021). Techniques for inverted index compression. *ACM Computing Surveys*, 53(6), article 125.
- Scholer, F., Williams, H. E., Yiannis, J., and Zobel, J. (2002). Compression of inverted indexes for fast query evaluation. In *Proceedings of SIGIR 2002*, 222–229.
- Silvestri, F. (2007). Sorting out the document identifier assignment problem. In *Proceedings of ECIR 2007*, 101–112.
- Witten, I. H., Moffat, A., and Bell, T. C. (1999). *Managing Gigabytes: Compressing and Indexing Documents and Images*, 2nd edition. Morgan Kaufmann.
- Zukowski, M., Héman, S., Nes, N., and Boncz, P. (2006). Super-scalar RAM-CPU cache compression. In *Proceedings of ICDE 2006*, 59.
