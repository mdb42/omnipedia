---
title: Modern Postings Compression
summary: Codes that encode a postings list or block together: binary packing, patched coding with its choice of width derived, Simple-9 and the Elias–Fano representation, worked bit by bit on the Reuters-21578 lists of *oil* and *palladium*, with Elias–Fano's space bound, its gap to the counting bound and its skipping derived; layouts for vector instructions are described from their sources. Eleven encodings are measured in bits per posting on Reuters-21578 (five by document frequency, four under shuffled docIDs), and gamma and Elias–Fano on this site's index. Worked problems encode a short list by hand, compare Elias–Fano with gamma codes on evenly spaced lists, and find where a bitmap is smaller.
tags: information retrieval, indexing, compression, Elias-Fano, algorithms
parent: efficient-query-processing
---

On the 725,793 postings of Reuters-21578, the Elias–Fano representation is the smallest code measured: 6.91 bits per posting, against 8.08 for the delta code and 7.83 for patched blocks of 128. Only for terms in 1,000 or more stories do the gamma and delta codes average less (3.36 and 3.73 bits against 3.79). The page proves that an Elias–Fano list of $n$ docIDs up to $u$ takes at most $2 + \lceil \log_2(u/n) \rceil$ bits per docID, at most three bits per docID above the worst list's cost under any code, and that its size depends on docID order only through each list's last docID. Limits: one small collection in filing order, where 28,248 of 29,187 lists are shorter than one block of 128; decoding speeds are cited, not measured.

The word *oil* occurs in 1,038 of the 10,788 Reuters-21578 news stories. Stored as gaps under the gamma code, its postings take 5,728 bits, and they can only be read in order: a gamma codeword announces its length in its leading ones, so a decoder cannot start on one gap until it has finished the one before. The first 128 gaps of the list can instead all be written in six bits each, because the largest of them, 62, has six binary digits. Every gap's position in the block is then known before any is read. The block takes 776 bits, more than the 714 the gamma code spends on the same gaps. Written in the Elias–Fano representation, the whole list takes 5,499 bits, fewer than any gap code on this page spends on it, and a search for a docID can enter the middle of the list without decoding what comes before.

Codes of this kind are **list compressors**: they encode a list of integers, or a block of it, together, instead of giving each integer its own codeword (Pibiri and Venturini, 2021, §3, p. 13). Each makes its decisions once for a whole run of integers, a bit width for a block of 128 gaps, a layout for a 32-bit word, or a split of every docID into high and low bits for a whole list. Those decisions are what let a decoder or a search know where each value lies before reading it, and they are also what each code pays for in size. The block codes were designed for decoding speed, which a script in Python cannot measure, so their speeds are cited from the papers that measured them; their sizes are measured here.

This page assumes [[index-compression|Index Compression]], whose gaps, variable byte, gamma and delta codes and Reuters-21578 index are used without being defined again, and [[skip-pointers|Skip Pointers]], which explains why a list read in order needs a way to jump ahead. It is the home of binary packing, patched coding, Simple-9 as worked on postings, and the Elias–Fano representation with its space bound. It follows the survey of Pibiri and Venturini (2021, §3), Lemire and Boytsov (2015, §2.6–2.8 and §5) for the block codes, and Vigna (2013, §4–6) for Elias–Fano. Two Reuters lists carry through it: *palladium*, with the docIDs 1467, 1521, 1792, 1795 and 8079, and *oil*. Every number on Reuters and on this site, except those attributed to [[index-compression|Index Compression]], is computed by `tools/experiments/query-processing/modern-postings-compression.py`, which encodes every postings list with each code measured below, decodes it, and compares the result with the original.

## Why one integer at a time is slow to decode

A gamma decoder reads ones until it meets a zero, and only then knows how many more bits belong to the gap. A variable byte decoder tests the high bit of every byte. In both, what the processor does next depends on the data it has just read. Zukowski, Héman, Nes and Boncz (2006, §2.2) made this the center of their design argument. A modern processor overlaps the execution of many instructions, and at an if-then-else it guesses which way the test will go and starts on that path; when the guess is wrong, it must discard the instructions already in progress and start over. A decoder whose inner loop tests each value runs well below what the processor can do, so they built their compression schemes to "lack any if-then-else constructs in the performance-critical parts" (§1.1), with loop iterations kept independent of one another (§2.3).

Fixed widths remove the test. If all 128 gaps of a block are stored in the same number of bits, the position of every gap in the block is known before any of them is read, and the decoder is a loop of shifts and masks whose steps do not depend on each other. The price is paid in size: every gap of the block gets the width that the largest of them needs.

Two conventions hold for every measurement below. Sizes are exact counts of bits, with no padding to whole bytes between lists, which is how [[index-compression|Index Compression]] counted its gamma and delta rows. The number of postings in a list, its document frequency, is taken to be stored in the dictionary, so no code spends bits on it; [[dictionary-compression|Dictionary Compression]] measures what that dictionary costs for the same Reuters vocabulary. A megabyte is a million bytes.

## Frame of reference and binary packing

The oldest idea of this family comes from databases. Lemire and Boytsov (2015, §2.6) trace binary packing to the frame of reference of Goldstein, Ramakrishnan and Shaft (1998), in which the values of a block are written "in reference to the range of values": if they lie between 1000 and 1127, each is stored in 7 bits as its offset from 1000, since the 128 possible offsets need $\lceil \log_2(1127 + 1 - 1000) \rceil = 7$ bits. The smallest value is the **frame of reference**.

Applied to the docIDs of a postings list, the frame would be the first docID of each block. The first 128 postings of *oil* run from docID 3 to docID 1364. Their offsets from 3 reach 1361, which takes 11 bits, so the block would cost $128 \times 11$ bits, which is 1,408. Gaps do much better, because they stay small however large the docIDs grow. When the integers are gaps, the frame is simply zero, and the method is called **binary packing**: cut the gaps into blocks, find the number of bits $w$ that the largest gap of the block needs, write $w$ in a header, and write every gap of the block in exactly $w$ bits.

For a block of $n$ gaps whose largest is $G_{\max}$, the width is $w = \lfloor \log_2 G_{\max} \rfloor + 1$, the number of binary digits of $G_{\max}$. With an 8-bit header the block takes

$$8 + n\,w \ \text{bits}.$$

Take the first 128 gaps of *oil*. The largest is 62, which has six binary digits, so $w = 6$ and the block takes $8 + 128 \times 6 = 776$ bits, 6.06 per gap. Variable byte spends 1,024 bits on the same gaps and the gamma code 714. The gamma code is smaller because most of these gaps are much shorter than six bits. The number of gaps of the block that need each width:

| Bits needed | Gaps in the block |
|---|---|
| 1 | 17 |
| 2 | 26 |
| 3 | 26 |
| 4 | 31 |
| 5 | 18 |
| 6 | 10 |

Ten gaps of the 128 need six bits, and they set the width for the other 118. That is the weakness of binary packing, and patched coding, below, removes most of it. What the fixed width buys is the decoder. Gap number $j$ of the block, counting from zero, occupies bits $8 + 6j$ to $8 + 6j + 5$, so all 128 can be extracted by one loop with no tests, and the docIDs follow by a running sum.

The block size is a trade. Smaller blocks follow the local size of the gaps more closely and pay for more headers. On the whole Reuters index, blocks of 128 give 8.18 bits per posting, blocks of 32 give 7.91, and blocks of 8 give 7.94, where the headers begin to cost more than the tighter widths save.

Apache Lucene's postings format is a documented example of this design. The documentation of Lucene 9.9, a release of December 2023, describes `Lucene99PostingsFormat`: the gaps between docIDs are packed in blocks whose block size "is fixed (currently 128)", with one bit width per block "determined by the largest integer", and the postings left over at the end of a list, fewer than 128, are written as variable-length integers (Apache Software Foundation, 2023). The same page says that the blocks of docID gaps do not use patching and the blocks of term frequencies do. The documentation of Lucene 10.3.0, checked on 22 December 2026, describes a later class, `Lucene103PostingsFormat`, in the same terms: packed blocks whose integers share one bit width set by the largest, a block size that "is fixed (currently 128)", and the remaining docIDs of a list in a block of variable-length integers (Apache Software Foundation, 2025). The row "binary packing of full blocks of 128, variable byte for the rest" in the measurements below follows that plan for docIDs.

## Patched coding

Zukowski, Héman, Nes and Boncz (2006, §3.1) called their answer to a block whose width is set by one large gap **patching**. Choose a width smaller than the largest value needs. Values that fit are stored in it as before. The few that do not fit are **exceptions**, stored somewhere else, and the decoder first unpacks every slot as if nothing were unusual and then repairs the slots of the exceptions in a second pass. In their words, the first loop "simply decodes all values", and the second "patches up the incorrect values" (§3.1.2). The first loop has no test at all; the second walks only the exceptions. They named the schemes PFOR, for patched frame of reference, and PFOR-DELTA when it is applied to differences, as it is on gaps; [[index-compression|Index Compression]] calls the second PForDelta.

The original layout is worth knowing because later ones were reactions to it. As Lemire and Boytsov (2015, §2.8) describe it, a single width serves a whole page of blocks, and exception values are stored uncompressed in a separate area. The slot of each exception holds the distance to the next exception, so that the exceptions form a linked list through the block, and a distance too large for the slot forces an extra exception in between. Yan, Ding and Suel (2009) removed that chain in the variants called NewPFD and OptPFD. In Lemire and Boytsov's account (§2.8.1), each block of 128 has its own width, the slot of an exception keeps the low bits of the value, and the high bits and the positions of the exceptions are stored apart and compressed in their turn. The two variants differ in how the width is chosen: NewPFD takes the smallest width that leaves at most a tenth of the values as exceptions, and OptPFD takes the width that compresses the block best. Pibiri and Venturini (2021, §3.3, p. 16) describe OptPFD as more space-efficient than the original and only slightly slower. Lemire and Boytsov (§5) note the tension the variants left: NewPFD compresses better than PFOR, but PFOR is faster. Their FastPFOR keeps a width per block, as NewPFD does, and stores exceptions per page, as PFOR does. It stores for each block one byte for the width and one for the largest width in the block, and, when the block has exceptions, one byte for their number and one byte for the position of each. It gathers the high bits of the exceptions of a whole page of blocks so that they can be packed together.

The code measured on this page is of that last kind, kept per block so that it can be worked by hand. For a block of $n$ gaps:

- a header of two bytes holds the width $w$ and the number of exceptions $c$;
- the low $w$ bits of every gap are packed, as in binary packing;
- if $c > 0$, one byte holds the largest width $w_{\max}$ in the block, then one byte gives the position of each exception, and then the high part of each exception follows in $w_{\max} - w$ bits.

**How the width is chosen.** Lowering the width by one bit saves a bit in every slot and costs a position and a high part for every gap that no longer fits. Write $c(w)$ for the number of gaps of the block that need more than $w$ bits. The size of the block is

$$\mathrm{size}(w) = 16 + n\,w + \begin{cases} 0 & c(w) = 0 \\ 8 + c(w)\,(8 + w_{\max} - w) & c(w) > 0, \end{cases}$$

and the encoder takes the $w$ between 0 and $w_{\max}$ that makes it smallest. Lemire and Boytsov (2015, §5) choose the width of FastPFOR by the same trade, estimating each exception at 8 bits of position plus $w_{\max} - w$ bits of high part and minimizing $128\,w$ plus that cost over the block; the formula above also counts the header, 16 bits plus 8 more when the block has exceptions. For the first block of *oil*, $n = 128$ and $w_{\max} = 6$, and the table of gap widths above gives $c(5) = 10$, $c(4) = 28$, $c(3) = 59$ and $c(2) = 85$:

| Width $w$ | Exceptions | Packed part | Header and patches | Block size in bits |
|---|---|---|---|---|
| 6 | 0 | 768 | 16 | 784 |
| 5 | 10 | 640 | 114 | 754 |
| 4 | 28 | 512 | 304 | 816 |
| 3 | 59 | 384 | 673 | 1057 |
| 2 | 85 | 256 | 1044 | 1300 |

At $w = 5$ the packed part falls by 128 bits. The patches cost $8 + 10 \times (8 + 1) = 98$ bits beyond the 16-bit header, so the block takes 754 bits against 784 without exceptions and against the 776 of binary packing. Going on to $w = 4$ saves another 128 bits and adds 18 exceptions at 10 bits each, plus one more bit for each of the first ten, a loss. The best width is 5. The decoder unpacks 128 five-bit fields, then for each of the ten exceptions reads a position and one high bit and adds $2^5$ times that bit to the slot.

With no exceptions this code costs 8 bits more per block than binary packing, the second header byte. So patched packing can lose on blocks that have no outliers, and it wins where a few gaps are much larger than the rest. In the Reuters lists of 128 postings or more, the encoder makes 27,939 of the 513,500 gaps exceptions, 5.4 percent.

## Word-aligned and vector-friendly layouts

The codes of this section differ from binary packing less in what they store than in how the stored bits are laid out for the machine that decodes them. All three are described from their sources; only Simple-9 is also measured.

**Simple-9.** Anh and Moffat (2005) pack as many gaps as will fit into each 32-bit word. Four bits of the word select one of nine layouts, and the other 28 hold the gaps, all at the same width. The layouts, as Pibiri and Venturini (2021, §3.2, Table 6) list them:

| Selector | Gaps in the word | Bits each | Bits unused |
|---|---|---|---|
| 0 | 28 | 1 | 0 |
| 1 | 14 | 2 | 0 |
| 2 | 9 | 3 | 1 |
| 3 | 7 | 4 | 0 |
| 4 | 5 | 5 | 3 |
| 5 | 4 | 7 | 0 |
| 6 | 3 | 9 | 1 |
| 7 | 2 | 14 | 0 |
| 8 | 1 | 28 | 0 |

The encoder used here takes, for each word, the first layout in the table whose width holds every one of the next gaps it would take. At the end of a list a layout may be used with fewer gaps than it has room for, since the decoder knows how many postings the list has. The first ten gaps of *oil* are 3, 36, 41, 11, 3, 1, 6, 18, 2 and 5. Layouts 0 to 4 fail on the first word, because 36 needs six bits, and layout 5 takes the four gaps 3, 36, 41, 11 at seven bits each. The next five gaps, 3, 1, 6, 18 and 2, fit layout 4 at five bits each. The last gap, 5, sits alone in a word of layout 2. That is three words, 96 bits, against 68 for one binary-packed block of ten gaps, 58 for the gamma code and 80 for variable byte. A word is decoded by one table lookup on the selector and a fixed sequence of shifts, and every word starts on a word boundary. The cost is visible on short lists: a list with one posting takes a whole word.

**Grouped variable byte.** Variable byte can be rearranged the same way. In the formats that Pibiri and Venturini (2021, §2.9, pp. 10–11) survey, the continuation bits are taken out of the data bytes and gathered together. Varint-GB spends two bits of a control byte on the length in bytes of each of four integers. Varint-G8IU lets one control byte describe however many integers fit in a data segment of exactly eight bytes, between two and eight of them, and its decoder uses a vector instruction that shuffles bytes into place (Lemire and Boytsov, 2015, §2.4). Stream-VByte writes the control bits and the data bytes as two separate streams. These formats change how fast the bytes can be turned back into integers, not how many bytes there are; none of them is measured here.

**Vectorized binary packing.** Lemire and Boytsov (2015) designed binary packing around instructions that operate on four 32-bit integers at once. Their scheme SIMD-BP128 packs blocks of 128 integers and groups sixteen blocks, 2,048 integers, behind one 128-bit descriptor that holds the sixteen widths (§6.2). Within a block the layout is interleaved: the first four integers go into four different 32-bit words, the fifth is stored next to the first, and so on (§4). One shift and one mask on a 128-bit register then extract four integers together. Turning gaps back into docIDs is a running sum, and they vectorize that as well (§3). Without it, they write, they "were unable to reach a speed of two billion integers per second" (§1).

The speeds are cited. Their Table I collects the best decoding speeds that authors had reported up to then, each from its own paper and on its own processor, with the warning that the results "are not directly comparable". Their own SIMD-BP128, measured in C++ on a 3.4 GHz Core i7, decodes 2,300 million integers per second, about 1.5 processor cycles per integer. The other figures are those the authors of each scheme stated: the table reports 1,512 million for the grouped variable byte format varint-G8IU on a 3.3 GHz Xeon, 1,120 million for NewPFD on a 2.66 GHz Core 2, and 1,024 million for the original PFOR on a 3 GHz Pentium 4. One of these figures was compared with its paper. Stepanov, Gangolli, Rose, Ernst and Oberoi (2011, §7, Table 2) give 1,518 million integers per second as the best rate of varint-G8IU, measured on their Reuters RCV1 postings on a 3.3 GHz Xeon, where the table of Lemire and Boytsov has 1,512. Lemire and Boytsov's abstract puts SIMD-BP128 at nearly twice the speed of the fastest earlier schemes on desktop processors. In space, a block of SIMD-BP128 costs what a binary-packed block of 128 costs here, apart from its alignment padding, and Lemire and Boytsov write the integers left over after the last full block as variable bytes (§6.2). So the row for full blocks of 128 with a variable-byte remainder, below, is the closest to it.

Nothing in this section was timed for this page. A decoder written in Python spends its time in the interpreter, and its speed says nothing about shifts, masks and branch prediction.

## Elias–Fano: docIDs split into high and low bits

Every code so far stores gaps. The last one stores the docIDs themselves. Pibiri and Venturini (2021, §3.4, p. 17) credit it to Elias (1974) and, independently, to a memorandum of Fano (1971), and Vigna (2013) engineered it into an inverted index under the name quasi-succinct index. The idea fits in one sentence: split each docID into a high part and a low part, write the low parts as they are, and write the high parts, which form a slowly growing sequence, in unary.

Let a postings list have $n$ docIDs $x_1 < x_2 < \dots < x_n$, all at most $u$. For a postings list, $u$ can be the number of documents $N$, which is known without being stored. Following Vigna (2013, §4), set

$$\ell = \max\{0, \lfloor \log_2 (u/n) \rfloor\}.$$

- The **lower bits** are the $\ell$ lowest binary digits of each docID, written one after another: $n\ell$ bits.
- The **upper bits** describe the high parts $h_i = \lfloor x_i / 2^\ell \rfloor$. For each docID in turn, write $h_i - h_{i-1}$ zeros and then a one, with $h_0 = 0$.

For *palladium*, $n = 5$ and $u = 10{,}788$, so $u/n = 2157.6$ and $\ell = 11$, since $2^{11} = 2048 \le 2157.6 < 4096$.

| docID | Binary (14 bits) | High part | Low 11 bits |
|---|---|---|---|
| 1467 | `00010110111011` | 0 | `10110111011` |
| 1521 | `00010111110001` | 0 | `10111110001` |
| 1792 | `00011100000000` | 0 | `11100000000` |
| 1795 | `00011100000011` | 0 | `11100000011` |
| 8079 | `01111110001111` | 3 | `11110001111` |

The lower bits are `10110111011` `10111110001` `11100000000` `11100000011` `11110001111`, 55 bits. The first four docIDs have high part 0, so each contributes a single one to the upper bits. The fifth has high part 3, so it contributes three zeros and a one. The upper bits are `11110001`, 8 bits. The list takes 63 bits, against 64 for variable byte, 77 for the gamma code and 65 for the delta code.

To decode, read the upper bits from the left, counting zeros. Each one met is a docID. Its high part is the number of zeros read so far, and its low part is the next $\ell$ bits of the lower array. The fifth one of `11110001` is met after three zeros, so the fifth docID is $3 \times 2048$ plus the low part `11110001111`, which is 1935: $6144 + 1935 = 8079$.

### The space bound of Elias–Fano

The size of an Elias–Fano list can be written down exactly, and it never exceeds $2 + \lceil \log_2(u/n) \rceil$ bits per docID. The statement and the argument are Vigna's (2013, §4), written out in full.

**Theorem.** Let $x_1 \le x_2 \le \dots \le x_n \le u$ be positive integers with $u \ge n$, and let $\ell = \lfloor \log_2(u/n) \rfloor$. The Elias–Fano representation takes exactly

$$n\ell + n + \lfloor x_n / 2^\ell \rfloor \ \text{bits},$$

and this is at most $n\,(2 + \lceil \log_2(u/n) \rceil)$.

The condition $u \ge n$ always holds for a postings list, because $n$ distinct positive docIDs have a largest member of at least $n$.

*Proof.* The lower bits take $n\ell$ bits by construction. The upper bits contain one one for each docID, $n$ in all. The number of zeros is $\sum_{i=1}^{n} (h_i - h_{i-1}) = h_n - h_0 = \lfloor x_n / 2^\ell \rfloor$, because the sum telescopes. That gives the exact size.

For the bound, write $r = u/n \ge 1$. By the choice of $\ell$, $2^\ell \le r < 2^{\ell+1}$. The number of zeros is at most $x_n / 2^\ell \le u / 2^\ell = n\,r/2^\ell$. There are two cases.

- If $r = 2^\ell$, the number of zeros is at most $n$. The total is at most $n\ell + n + n = n(2 + \ell)$, and $\ell = \log_2 r = \lceil \log_2 r \rceil$.
- If $r > 2^\ell$, then $r/2^\ell < 2$, so there are fewer than $2n$ zeros. The total is less than $n\ell + 3n = n(2 + (\ell + 1))$, and $\ell + 1 = \lceil \log_2 r \rceil$ because $\log_2 r$ lies strictly between $\ell$ and $\ell + 1$.

In both cases the size is at most $n\,(2 + \lceil \log_2(u/n) \rceil)$. $\blacksquare$

In words: an Elias–Fano list costs the bits of its low parts, one bit per docID to mark it, and fewer than two bits per docID of zeros. The proof also shows that the upper bits hold $n$ ones and at most $2n$ zeros, whatever the list. For *palladium* the bound is $5 \times (2 + 12) = 70$ bits and the size is 63. The script checks the exact formula and the bound on each of the 29,187 Reuters lists.

**Why this $\ell$.** Each extra low bit adds $n$ bits to the lower array and halves the largest possible number of zeros, $u/2^\ell$. Moving from $\ell$ to $\ell + 1$ therefore changes the worst-case size $n\ell + n + u/2^\ell$ by $n - u/2^{\ell+1}$, which is negative exactly when $2^{\ell+1} < u/n$. So the worst-case size falls as long as $2^{\ell + 1} < u/n$ and rises once $2^{\ell+1} > u/n$, and its minimum is at the largest $\ell$ with $2^\ell \le u/n$, the floor above. (When $u/n$ is a power of two, that $\ell$ and the one below it give the same value.) The survey of Pibiri and Venturini (2021, §3.4, p. 17) writes the ceiling. For the worst-case size the floor is the minimizer, as just shown: with $u/n = 3$ the floor, $\ell = 1$, gives $3.5n$ bits and the ceiling, $\ell = 2$, gives $3.75n$.

### How close Elias–Fano comes to the least possible

The space bound says nothing by itself about whether a different code could do much better. A counting argument settles it: no code can keep every list of $n$ docIDs up to $u$ below about $n \log_2(u/n)$ bits, and Elias–Fano is within three bits per docID of that.

There are $\binom{u}{n}$ strictly increasing lists of $n$ docIDs between 1 and $u$. A code that can represent every one of them must give them different bit strings. There are only $2^L - 1$ bit strings shorter than $L$ bits, so if $\binom{u}{n} \ge 2^L$, some list receives at least $L$ bits. Hence no code can keep every such list below $\lfloor \log_2 \binom{u}{n} \rfloor$ bits. And $\binom{u}{n} \ge (u/n)^n$: writing the binomial coefficient as $\prod_{i=0}^{n-1} \frac{u - i}{n - i}$, each factor is at least $u/n$, because $(u - i)\,n \ge u\,(n - i)$ is the same as $iu \ge in$, which holds since $u \ge n$. So

$$\log_2 \binom{u}{n} \ge n \log_2 \frac{u}{n}.$$

Now compare. Write $c = \lceil \log_2(u/n) \rceil$. By the theorem the Elias–Fano size is at most $n(2 + c) = 3n + n(c - 1)$. Since $c - 1 < \log_2(u/n)$, we have $n(c - 1) < n \log_2(u/n) \le \log_2 \binom{u}{n}$, and $n(c - 1)$ is a whole number, so $n(c - 1) \le \lfloor \log_2 \binom{u}{n} \rfloor$. Hence the size is at most $\lfloor \log_2 \binom{u}{n} \rfloor + 3n$: at most three bits per docID above the least that the worst list of that length must cost under any code. This holds for every list, however its gaps are distributed. That much is proved here. The sources state more. Vigna (2013, §4) reports that Elias proved the representation to be less than half a bit per element from optimal, and Pibiri and Venturini (2021, §3.4, p. 17) give the same figure. That sharper statement is cited, not derived here.

On Reuters, $\sum_t \log_2 \binom{N}{\mathit{df}_t}$ over all terms comes to 6.28 bits per posting, and Elias–Fano with $u = N$ takes 6.91, which is 0.63 above. For *palladium*, $\log_2 \binom{10788}{5}$ is 60.1 bits and the code takes 63.

**Example (below the entropy of the gaps).** [[index-compression|Index Compression]] computes the entropy of the pooled gap distribution of this index, 7.19 bits, so no single prefix-free code that gives each gap value one codeword can average less on these gaps. Elias–Fano averages 6.91. There is no contradiction. The 7.19-bit bound applies to codes that give each gap value one codeword for the whole index, and, as that page notes, it says nothing about codes that change from list to list. Elias–Fano is not such a code, for two reasons. Its parameter $\ell$ changes with each list's length, which the dictionary already holds. And it codes the docIDs of a list together, not gap by gap. So the comparison with 7.19 does not show how close Elias–Fano is to any limit. A gap code that may change with the document frequency escapes the 7.19-bit figure too: computed the same way, the entropy of the gaps given the document frequency of their list is 5.96 bits per posting. That figure is optimistic. It is the average length of codes fitted to the very gaps they code, and it leaves out the cost of storing one code table for each document frequency, many of which are shared by only a few lists. Lists drawn at random with the same lengths, which have no clustering at all, give 6.05 [6.05, 6.05] by the same computation (median and quartiles over 30 seeds). On the site's reading, then, only about a tenth of a bit of the distance below 6.28 comes from the structure of the real lists, and the rest comes from the fitting.

The four numbers therefore bound different things. The 7.19 bits limit prefix-free codes that give each gap value one codeword for the whole index, on these gaps. The 5.96 bits limit such codes when one is allowed per document frequency, again on these gaps and with the code tables free. The counting bound of 6.28 bits is a statement of another kind: no code can keep every list of these lengths below it, but it does not limit what a code spends on the particular lists of Reuters. Elias–Fano itself takes fewer than $\log_2 \binom{N}{\mathit{df}}$ bits on 313 of the 29,187 lists. Pibiri and Venturini (2021, §3, p. 14) make the general point: the list compressors they survey often take less space than this bound, because the bound assumes integers drawn at random while real lists hold clusters of close docIDs. The guarantee of Elias–Fano is stated against the worst case, and on Reuters its 6.91 bits are 0.63 above the counting bound for lists of these lengths.

### Skipping without skip pointers

[[skip-pointers|Skip pointers]] exist because a gap-coded list can only be read from its start. The upper bits of an Elias–Fano list make a different kind of jump possible: their zeros act as a table of contents by high part.

To find the first docID that is at least $b$, compute the high part of $b$, $h_b = \lfloor b/2^\ell \rfloor$. Every docID with a smaller high part is smaller than $b$. Those docIDs are exactly the ones whose one comes before the $h_b$-th zero of the upper bits. So jump to just after the $h_b$-th zero, and from there read docIDs in order until one is at least $b$. The number of ones passed on the way is the number of docIDs skipped, which tells where their low parts end in the lower array.

For *palladium* and $b = 5000$: $h_b = \lfloor 5000/2048 \rfloor = 2$. In `11110001` the second zero is the sixth bit, and four ones precede it, so four docIDs are skipped without their low parts being read. Reading on, one more zero raises the high part to 3, and the next one is the fifth docID, $3 \times 2048 + 1935 = 8079 \ge 5000$. One low part was read. For $b = 1700$ the high part is 0, nothing can be skipped, and the search reads 1467, 1521 and 1792 before it stops, three low parts.

Finding the $h_b$-th zero is the remaining cost. Vigna (2013, §4) stores a small table of pointers into the upper bits, one for every fixed number of zeros, and argues that a skip then takes constant time on average when the upper bits hold at least a fixed fraction of zeros; §6 argues that the upper bits of a list of document pointers, stored with $u$ equal to the number of documents, hold about one zero per docID or more when the list's last docID lies near the end of the collection. Pibiri and Venturini (2021, §3.4, pp. 17–18) describe the same operation, which they call NextGEQ, with a binary search among the docIDs that share the high part of $b$. Moving a cursor to the first posting at or after a given docID is what [[dynamic-pruning-with-maxscore-and-wand|WAND]] and [[block-max-indexes|Block-Max WAND]] ask of a postings list on every step.

### What Elias–Fano cannot exploit

The size of an Elias–Fano list depends on $n$, $u$ and the last docID, and on nothing else. That is the guarantee, and it is also the limit. Vigna (2013, §4) lists it as a property, that "the distribution of the document gaps is irrelevant", and notes that renumbering documents to improve retrieval speed will not affect the index size. The same holds for a renumbering that puts similar documents next to each other: it makes many gaps small, which shrinks a gamma-coded list, and it can change an Elias–Fano list's size only through the list's last docID.

Take 1,000 consecutive docIDs at the end of a collection of a million documents. The gamma code spends 39 bits on the first gap and one bit on each of the others, 1,038 bits. Elias–Fano has $u/n = 1000$, so $\ell = 9$, and takes $9{,}000 + 1{,}000 + \lfloor 10^6/512 \rfloor = 11{,}953$ bits, more than eleven times as much.

Two remedies are in the literature. For a list so dense that it holds a large share of all documents, Vigna (2013, §5 and §6) switches to a bitmap of $u$ bits with a small table for counting, which he calls a ranked characteristic function. The fourth worked problem finds where the switch pays. For clustering in general, Ottaviano and Venturini (2014) cut the list into chunks and encode both the chunks and their endpoints with Elias–Fano, so that each chunk is coded over its own short range and a run of close docIDs is cheap. Their abstract reports an algorithm that finds, in linear time, a partition whose size is within an arbitrarily small factor of the smallest possible, and partitioned indexes with "significantly better compression" than plain Elias–Fano at a preserved query speed. Pibiri and Venturini (2021, §3.4, p. 18) describe the same two-level structure. Partitioned Elias–Fano was not implemented for this page.

## Eleven encodings measured on Reuters-21578

The index is the one of [[index-compression|Index Compression]]: 10,788 stories, 29,187 terms and 725,793 postings, docIDs in filing order. The first three rows reproduce that page's table. Lists of 128 postings or more are 939 of the 29,187, and they hold 513,500 postings, 70.8 percent of the total. The last column gives the bits per posting within those lists alone, because block codes were designed for long lists.

| Encoding | Size | Bits per posting | Bits per posting, lists of 128 or more |
|---|---|---|---|
| Variable byte on gaps | 0.868 MB | 9.57 | 8.20 |
| Gamma on gaps | 0.783 MB | 8.63 | 5.83 |
| Delta on gaps | 0.733 MB | 8.08 | 5.94 |
| Simple-9 on gaps | 0.782 MB | 8.62 | 6.19 |
| Binary packing, blocks of 128 | 0.742 MB | 8.18 | 6.55 |
| Binary packing of full blocks of 128, variable byte for the rest | 0.765 MB | 8.43 | 6.59 |
| Binary packing, blocks of 32 | 0.718 MB | 7.91 | 6.20 |
| Binary packing, blocks of 8 | 0.720 MB | 7.94 | 6.21 |
| Patched binary packing, blocks of 128 | 0.710 MB | 7.83 | 5.76 |
| Patched binary packing, blocks of 32 | 0.739 MB | 8.14 | 6.13 |
| Elias–Fano on docIDs | 0.627 MB | 6.91 | 5.37 |

Five comparisons can be read from the table.

- **Elias–Fano is the smallest, by more than a bit.** At 6.91 bits per posting it is 1.18 below the delta code. Its worst-case bound, summed over the lists, is 7.52 bits per posting, already below every other row.
- **Fixed-width blocks alone do not beat the bit-level codes.** Binary packing with blocks of 128 lands between the gamma and delta codes over the whole index, and within the long lists both rows for blocks of 128 are larger than every code except variable byte. One width for 128 gaps is expensive when gaps vary.
- **Patching recovers most of that.** Patched blocks of 128 take 7.83 bits per posting, and 5.76 within the long lists, a little under the gamma code's 5.83.
- **The treatment of short lists matters as much as the code.** Writing the leftover postings as variable bytes, as the Lucene format does, costs a quarter of a bit per posting over packing them as a short block (8.43 against 8.18). On this collection only 63.7 percent of the postings fall in full blocks of 128.
- **Patched blocks of 32 are worse than patched blocks of 128**, and over the whole index worse than plain blocks of 32 (8.14 against 7.91), though within the long lists they are smaller than plain blocks of 32 (6.13 against 6.20). The header of two or three bytes is a fixed cost: spread over 32 gaps it is half a bit to three quarters of a bit per gap, over 128 gaps a quarter of that.

The averages hide how differently the codes treat rare and common terms. Grouping the terms by document frequency, as [[index-compression|Index Compression]] did for variable byte and gamma, gives the bits per posting of five of the codes:

| Document frequency | Share of postings | Variable byte | Gamma | Binary packing (128) | Patched (128) | Elias–Fano |
|---|---|---|---|---|---|---|
| 1 | 1.8% | 15.92 | 23.97 | 20.49 | 28.49 | 14.25 |
| 2 to 9 | 5.5% | 14.88 | 19.52 | 14.63 | 16.77 | 12.78 |
| 10 to 99 | 18.7% | 12.51 | 14.10 | 11.04 | 10.90 | 10.02 |
| 100 to 999 | 41.0% | 8.51 | 8.27 | 8.12 | 7.36 | 6.90 |
| 1,000 or more | 33.1% | 8.00 | 3.36 | 4.92 | 4.09 | 3.79 |

{{figure: bits-per-posting-by-code.svg | Bits per posting for five codes on Reuters-21578, with terms grouped by document frequency and each group's share of all postings in parentheses. Follow the Elias–Fano line: it is the lowest in every group except the last, where the gamma code passes under it. Notice also how far apart the codes are for rare terms, where a list is one or two large numbers, and how the two block codes sit between variable byte and gamma for the most frequent terms.}}

Of these five codes, Elias–Fano is the smallest in every band but the last. A term that occurs in one story costs it 14.25 bits, close to the 13.4 bits that naming one story out of 10,788 must cost ($\log_2 10788 = 13.40$). The gamma code spends 23.97, because the single "gap" is a large number. For terms in a thousand or more stories the gamma code wins, at 3.36 bits against 3.79, and the delta code, which the band table leaves out, also averages less, 3.73; in the other four bands the delta code averages more than Elias–Fano. In the lists of terms in a thousand or more stories, two thirds of the gaps are 1, 2 or 3, as [[index-compression|Index Compression]] counts, and Elias–Fano cannot go below two bits per posting whatever the gaps are: each docID costs one bit in the upper bits plus $\ell$ low bits, and when $\ell = 0$ the zeros number $x_n \ge n$.

The bands are averages, and single lists do not all follow them. The gamma code is smaller than Elias–Fano on 344 of the 29,187 lists, and 275 of those have fewer than 1,000 postings: *nine*, in 931 stories, takes 4,863 bits under the gamma code against 5,072 under Elias–Fano, and *japan*, in 661, takes 3,715 against 3,979. The two lists *palladium* and *oil* show the same pattern:

| Code | *palladium* (5 postings) | *oil* (1,038 postings) | *oil*, bits per posting |
|---|---|---|---|
| Variable byte | 64 | 8,304 | 8.00 |
| Gamma | 77 | 5,728 | 5.52 |
| Delta | 65 | 6,085 | 5.86 |
| Simple-9 | 96 | 6,528 | 6.29 |
| Binary packing (128) | 73 | 6,656 | 6.41 |
| Patched (128) | 81 | 5,972 | 5.75 |
| Elias–Fano | 63 | 5,499 | 5.30 |

For *oil*, $u/n = 10.39$ and $\ell = 3$. The list takes $3 \times 1038 + 1038$ bits plus one zero for each step of the high part, which ends at $\lfloor 10782/8 \rfloor = 1347$: 5,499 bits, under its bound of 6,228 and above $\log_2 \binom{10788}{1038}$, which is 4,923. Elias–Fano is the smallest of the codes on this page for *oil*, but not of every code: [[index-compression|Index Compression]] finds that a Rice code with its parameter fitted to *oil* reaches 4.82 bits per posting.

### What docID order does to each code

[[index-compression|Index Compression]] shuffled the docIDs of this index with 30 seeds and found the gamma-coded size rising by about 4 percent. Filing order keeps stories on one subject near each other, which makes gaps small. Repeating that shuffle with the same seeds for the codes of this page gives, in bits per posting:

| Encoding | Filing order | Random order, median [quartiles] of 30 |
|---|---|---|
| Gamma on gaps | 8.63 | 8.99 [8.98, 8.99] |
| Binary packing, blocks of 128 | 8.18 | 7.97 [7.96, 7.97] |
| Patched binary packing, blocks of 128 | 7.83 | 7.75 [7.75, 7.75] |
| Elias–Fano on docIDs | 6.91 | 6.92 [6.92, 6.92] |

Three behaviors appear, and in each the value in filing order lies outside the whole range of the 30 shuffles. The gamma code gets worse when the order is destroyed. Elias–Fano barely moves, as its size formula requires: only the last docID of each list changes its size. And binary packing gets *smaller* in random order. A reading consistent with the definition of the code, and the site's own, is that filing order produces bursts, with many very small gaps and a few very large ones, and a block pays for its largest gap in every slot. Random order spreads a term's postings evenly, so the gaps of a block are closer in size and the largest is less extreme. Patching, which exists to absorb a few large gaps, shrinks the effect to about a tenth of a bit. The experiment shows the three directions. It does not test that explanation against others.

## The same codes on this site's index

The search index of this site is not compressed with any of these codes. Until November 2026 `app/search.py` kept the postings of its BM25F index as nested Python dictionaries and lists: for each term, a dictionary from page to field to a list of positions. The repository's deployment notes (December 2026) say that each server process uses about a gigabyte, for the pages, the search index and the bibliography together, and that no further worker processes are to be added until the index is smaller. A direct measurement shows how much of the postings' share was representation. The index now stores each list of positions packed as 4-byte integers in one `bytes` object, a fixed-width layout rather than a compressed one; the measurement below is of the earlier layout, rebuilt by the script.

The script indexes the pages as they stood at commit 643484d with the site's search code at the commit the script runs from (32b1af83 for the numbers here): 679 pages, 26,905 terms, 472,168 postings (pairs of a term and a page) and 1,678,311 positions. The counts move slightly with that code; an earlier version of its tokenizer gave 472,166 postings and 1,678,301 positions, and the sizes in the table below came out the same at the precision shown. It adds up the memory of every Python object in the postings structure, counting each object once (as CPython 3.11 reports sizes on 64-bit Windows), and then codes the same information: the docIDs of each term by Elias–Fano, or by a bitmap of 679 bits where that is smaller, and for each posting a 5-bit mask of the fields present, and for each field a gamma-coded count and gamma-coded gaps between positions.

| Representation of the postings | Size |
|---|---|
| Nested Python dictionaries and lists, as `app/search.py` held them before November 2026 | 206 MB |
| DocIDs: gamma codes on gaps | 0.27 MB |
| DocIDs: Elias–Fano, or a bitmap where smaller | 0.23 MB |
| Field masks, counts and positions: gamma codes | 3.62 MB |

The coded postings come to under 4 megabytes, about a fiftieth of the Python structure. The docIDs take 3.96 bits per posting, fewer than on Reuters because the collection is small and a term's pages are a large share of it. The positions dominate, at 17.24 bits each including their share of the masks and counts.

This is a measurement of stored size, and it should not be read as a design. A compressed index must be decoded to be used, and a decoder in Python would be far slower than a dictionary lookup. What the numbers establish is narrower. Nearly all of the measured structure's memory was the overhead of Python objects, so a compact layout of the same information, in the codes measured here, would take about two percent of its size.

## Proved, cited and measured on this page

**Proved on this page.** The exact size of an Elias–Fano list and the bound $n(2 + \lceil \log_2(u/n) \rceil)$; that $\ell = \lfloor \log_2(u/n) \rfloor$ minimizes the worst-case size $n\ell + n + u/2^\ell$; the counting bound $\lfloor \log_2 \binom{u}{n} \rfloor$ and the inequality $\binom{u}{n} \ge (u/n)^n$, which together put Elias–Fano at most three bits per docID above any code's worst case; the size formula of the patched block as defined here; and, in the worked problems, the comparison with the gamma code on evenly spaced lists and the point where a bitmap is smaller.

**Cited.** The designs of the frame of reference, PFOR and its variants, Simple-9, the grouped variable byte formats, SIMD-BP128 and partitioned Elias–Fano, each as described in the paper named, or in the survey or paper named where the original was not consulted. Every decoding speed. The statement that Elias–Fano is within half a bit per element of optimal. The properties of Lucene's format.

**Measured.** Every size in bits, on Reuters-21578 and on this site's index, by a script that also decodes every list. The measurements are of two small collections. The ordering of the codes on a web-scale index with long lists and reordered docIDs is reported in the papers cited and may differ: Reuters has 29,187 lists, of which 28,248 are shorter than one block of 128.

## Terms used on this page

- **List compressor:** a code that encodes a list of integers, or a block of it, together rather than one integer at a time.
- **Binary packing:** gaps cut into blocks, each block stored with one bit width, the number of binary digits of its largest gap.
- **Frame of reference:** the base value from which the values of a block are stored as offsets; zero when the values are gaps.
- **Patching, exception:** storing a block at a width too small for a few of its values, the exceptions, whose high bits and positions are kept apart and restored after the block is unpacked.
- **Selector:** in Simple-9, the four bits of a 32-bit word that say how its other 28 bits are divided among gaps.
- **Lower bits, upper bits:** the two arrays of an Elias–Fano list, the $\ell$ low binary digits of every docID, and the high parts written as unary steps.
- **NextGEQ:** the operation that returns the first docID of a list at or after a given docID.
- **Counting bound:** $\lfloor \log_2 \binom{u}{n} \rfloor$ bits, which some list of $n$ docIDs up to $u$ must take under any code.

## Worked problems

The first two problems use a short list adapted from Manning, Raghavan and Schütze (2008), Exercise 5.6, with new numbers; the questions, on Elias–Fano and on block codes, are the site's own. The last two are posed on constructed lists. The script recomputes every number.

**Problem 1 (Elias–Fano by hand).** Encode the postings list 3, 5, 6, 8, 9, 40, 41, 43, 210, 212, 213, 300 with Elias–Fano, taking $u = 300$. Compare the size with the bound, with the counting bound, and with the gamma code. Then find the first docID that is at least 100.

*Solution.* The list takes 78 bits. Here $n = 12$ and $u/n = 25$ exactly, so $\ell = 4$, since $16 \le 25 < 32$. Each docID splits into a high part $\lfloor x/16 \rfloor$ and its four low bits:

| docID | High part ($\lfloor x / 16 \rfloor$) | Low 4 bits |
|---|---|---|
| 3 | 0 | `0011` |
| 5 | 0 | `0101` |
| 6 | 0 | `0110` |
| 8 | 0 | `1000` |
| 9 | 0 | `1001` |
| 40 | 2 | `1000` |
| 41 | 2 | `1001` |
| 43 | 2 | `1011` |
| 210 | 13 | `0010` |
| 212 | 13 | `0100` |
| 213 | 13 | `0101` |
| 300 | 18 | `1100` |

The lower bits are `0011` `0101` `0110` `1000` `1001` `1000` `1001` `1011` `0010` `0100` `0101` `1100`, 48 bits. For the upper bits, five docIDs have high part 0 (five ones), then the high part rises by 2 (two zeros) for three docIDs (three ones), by 11 (eleven zeros) for three more, and by 5 (five zeros) for the last: `111110011100000000000111000001`, 30 bits, made of 12 ones and 18 zeros. The exact formula agrees: $12 \times 4 + 12 + \lfloor 300/16 \rfloor = 48 + 12 + 18 = 78$.

The bound is $12 \times (2 + \lceil \log_2 25 \rceil) = 12 \times 7 = 84$ bits. There are $\binom{300}{12}$ lists of 12 docIDs up to 300, and $\log_2 \binom{300}{12} = 69.6$, so the counting bound is 69 bits. The gamma code takes 56 bits on the gaps of the same list, 3, 2, 1, 2, 1, 31, 1, 2, 167, 2, 1, 87. So the gamma code is smaller here, and smaller than the counting bound. That is no contradiction. The counting bound limits what a code can guarantee for every list of 12 docIDs up to 300, and this list, with its runs of close docIDs, is far from the worst. Elias–Fano spends about the same on every list of this length. The gamma code spends less on clustered lists and more on spread ones.

For the first docID that is at least 100, $h_b = \lfloor 100/16 \rfloor = 6$. The sixth zero of the upper bits is its 14th bit, and eight ones precede it, so eight docIDs are skipped. Reading on, seven more zeros (bits 15 to 21) bring the high part to 13, and the next one, bit 22, is the ninth docID, with low part `0010`: $13 \times 16 + 2 = 210$. One low part was read.

**Problem 2 (the same list in blocks).** Encode the gaps of the same list, 3, 2, 1, 2, 1, 31, 1, 2, 167, 2, 1, 87, as one binary-packed block, as one patched block, and in Simple-9.

*Solution.* The patched block is smallest, at 90 bits, against 104 for binary packing and 128 for Simple-9. The largest gap, 167, has eight binary digits, so binary packing takes $8 + 12 \times 8 = 104$ bits. For the patched block, the gaps need 2, 2, 1, 2, 1, 5, 1, 2, 8, 2, 1 and 7 bits, so $w_{\max} = 8$, and the size formula gives:

| Width $w$ | Exceptions | Block size in bits |
|---|---|---|
| 8 | 0 | 112 |
| 7 | 1 | 117 |
| 6 | 2 | 116 |
| 5 | 2 | 106 |
| 4 | 3 | 108 |
| 3 | 3 | 99 |
| 2 | 3 | 90 |

At $w = 2$ the three exceptions are 31, 167 and 87, and the block takes $16 + 24 + 8 + 3 \times (8 + 6) = 90$ bits. Widths of 1 and 0 cost more, 156 and 216 bits. Three outliers among twelve small gaps are the case patching was built for: the packed part falls from 96 bits to 24, and the header and the patches cost 66.

In Simple-9, layouts 0 to 3 would each take six or more gaps, and the sixth gap, 31, needs five bits, so the first word takes layout 4: the five gaps 3, 2, 1, 2, 1 at five bits each. Layouts 4 and 5 fail on the next word because 167 needs eight bits, so 31, 1 and 2 fill a word of layout 6 (three gaps of nine bits), and 167, 2 and 1 another. The last gap, 87, needs seven bits and sits alone in a word of layout 5. Four words are 128 bits. On twelve gaps all three block codes lose to the gamma code's 56 bits. Their overheads, a header or a word boundary, are paid once per block or word, and a short list has little to spread them over.

**Problem 3 (evenly spaced and clustered lists).** A term occurs in every $g$-th document: its docIDs are $g, 2g, \dots, ng$, and $u = ng$. For which $g$ is Elias–Fano smaller than the gamma code, per posting?

*Solution.* For every $g \ge 4$; the two tie at $g = 2$, and the gamma code is smaller for $g = 1$ and $g = 3$. Here $u/n = g$, so $\ell = \lfloor \log_2 g \rfloor$, and the last docID is $u$, so the number of zeros is $\lfloor ng/2^\ell \rfloor$. Per posting, and ignoring the rounding of that one count, Elias–Fano takes

$$\ell + 1 + \frac{g}{2^\ell} \ \text{bits},$$

and $1 \le g/2^\ell < 2$, so this lies between $\ell + 2$ and $\ell + 3$. Every gap is $g$, and its gamma code takes $2\ell + 1$ bits. Elias–Fano is smaller exactly when $\ell + 1 + g/2^\ell < 2\ell + 1$, that is, when $g/2^\ell < \ell$. For $\ell \ge 2$, which means $g \ge 4$, the left side is below 2 and the inequality holds. For $\ell = 1$ it reads $g/2 < 1$, false for $g = 2$ (where the two sides are equal and the codes tie at 3 bits) and for $g = 3$. For $\ell = 0$, $g = 1$, Elias–Fano takes 2 bits and the gamma code 1. The script confirms it with $n = 1{,}000$:

| Gap $g$ | Gamma bits per posting | Elias–Fano bits per posting |
|---|---|---|
| 1 | 1 | 2.00 |
| 2 | 3 | 3.00 |
| 3 | 3 | 3.50 |
| 4 | 5 | 4.00 |
| 8 | 7 | 5.00 |
| 10 | 7 | 5.25 |
| 16 | 9 | 6.00 |
| 100 | 13 | 8.56 |
| 1,000 | 19 | 11.95 |

The gamma code pays twice the logarithm of the gap and Elias–Fano pays the logarithm plus about two, so the advantage grows with the gap. Evenly spaced lists are the best case for Elias–Fano. The run of 1,000 consecutive docIDs at the end of a million documents, in the section on what Elias–Fano cannot exploit, is the opposite case: 1,038 bits for the gamma code and 11,953 for Elias–Fano. The same run takes 3,496 bits in binary-packed blocks of 128 and 1,163 in patched blocks, where the one large gap becomes a single exception.

**Problem 4 (when a bitmap is smaller).** A list of $n$ docIDs out of $u$ documents can also be stored as a bitmap: $u$ bits, with bit $x$ set when docID $x$ is in the list. For which densities is the bitmap no larger than the Elias–Fano bound? How many Reuters lists does that concern?

*Solution.* The bitmap is no larger than the bound exactly when the list holds at least a fifth of the documents, $u/n \le 5$. Per docID the bitmap costs $u/n$ bits and the bound is $2 + \lceil \log_2(u/n) \rceil$:

| $u/n$ | Elias–Fano bound, bits per element | Bitmap, bits per element |
|---|---|---|
| 1 | 2 | 1 |
| 2 | 3 | 2 |
| 3 | 4 | 3 |
| 4 | 4 | 4 |
| 5 | 5 | 5 |
| 8 | 5 | 8 |
| 16 | 6 | 16 |

Write $r = u/n$ and $c = \lceil \log_2 r \rceil$, so that $r \le 2^c$ and the bound is $2 + c$. If $c \le 2$, that is $r \le 4$, then $r \le 2^c \le 2 + c$, since $1 \le 2$, $2 \le 3$ and $4 \le 4$: the bitmap is no larger, and the two are equal only at $r = 4$. If $c = 3$, that is $4 < r \le 8$, the bound is 5, and the bitmap is no larger exactly when $r \le 5$. If $c \ge 4$, then $r > 2^{c-1} \ge 2 + c$, because $2^{c-1} \ge 2 + c$ holds at $c = 4$ (8 against 6) and the left side doubles with each step of $c$ while the right side grows by one. The bitmap is then larger. So the bitmap is at most the bound for $r \le 5$ and larger beyond.

In Reuters, compare the bitmap's 10,788 bits with each list's actual Elias–Fano size. The bitmap is smaller for 32 terms, the least frequent of which occurs in 2,804 stories, a little over a quarter of the collection. Those 32 lists hold 139,976 postings. The term *the* occurs in 6,951 stories: Elias–Fano takes 17,739 bits, the bitmap 10,788, and the gamma code 12,099. Using the bitmap for those 32 lists and Elias–Fano for the rest brings the index from 6.91 to 6.78 bits per posting. This is the simplest case of choosing a representation by density, the idea that partitioned Elias–Fano applies chunk by chunk.

## One decision per run of values: what it buys and what it misses

Each code on this page makes one decision for a whole run of values (a width for a block, a layout for a 32-bit word, a split $\ell$ for a list) that a decoder or a search can rely on without inspecting each value, and that decision sets both what the code does well and what it misses. Binary packing fixes one width per block, so its decoder needs no tests, and ten gaps of six bits set the width for 118 smaller ones; patching relaxes the width so that a few gaps may not fit, and on Reuters it brought blocks of 128 from 8.18 to 7.83 bits per posting. Simple-9 fixes a layout per 32-bit word. Elias–Fano fixes the split $\ell$ from the list's length and the number of documents alone, which gives it a size proved to be within three bits per docID of what the worst list of that length must cost under any code, a jump into the middle of the list by the zeros of its upper bits, and, on Reuters-21578 in filing order, the smallest size measured, 6.91 bits per posting. The same choice makes its size blind to clustering: it barely moved when the docIDs were shuffled, and on a run of 1,000 adjacent docIDs it spent more than eleven times what the gamma code did. The gamma code, which decides per gap, follows clustering, and lost about a third of a bit per posting when the order was destroyed. How much faster the fixed layouts decode was measured by the papers cited, on their own machines, not here.

Several pages take the subject further. [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] proves that a ranked query can skip postings without changing its top results when scores are sums of non-negative term contributions and each term's largest contribution is stored, and [[block-max-indexes|Block-Max Indexes]] stores an upper score for each block of a list so that whole blocks can be passed over; both rely on the jump to the first posting at or after a docID that Elias–Fano and blocked layouts provide. Every code here was applied to a list that is complete when it is encoded: a block's width, an exception table and the parameter $\ell$ of an Elias–Fano list are fixed by the whole block or the whole list. [[updating-an-index|Updating an Index]] derives what merging costs when documents keep arriving and such lists must be rebuilt, and [[caching-in-search-engines|Caching in Search Engines]] derives the hit rate of a result cache when query popularity follows a Zipf law, and how a postings cache weighs a list's popularity against its size.

## References

- Anh, V. N., and Moffat, A. (2005). Inverted index compression using word-aligned binary codes. *Information Retrieval*, 8(1), 151–166. Cited from Pibiri and Venturini (2021).
- Apache Software Foundation (2023). *Apache Lucene 9.9.0 API documentation*: `Lucene99PostingsFormat`. https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/codecs/lucene99/Lucene99PostingsFormat.html. Accessed 22 December 2026.
- Apache Software Foundation (2025). *Apache Lucene 10.3.0 core API documentation*: `Lucene103PostingsFormat`. https://lucene.apache.org/core/10_3_0/core/org/apache/lucene/codecs/lucene103/Lucene103PostingsFormat.html. Accessed 22 December 2026.
- Elias, P. (1974). Efficient storage and retrieval by content and address of static files. *Journal of the ACM*, 21(2), 246–260. Cited from Pibiri and Venturini (2021) and Vigna (2013).
- Fano, R. M. (1971). On the number of bits required to implement an associative memory. Memorandum 61, Computer Structures Group, Massachusetts Institute of Technology. Cited from Pibiri and Venturini (2021).
- Goldstein, J., Ramakrishnan, R., and Shaft, U. (1998). Compressing relations and indexes. In *Proceedings of ICDE 1998*, 370–379. Cited from Lemire and Boytsov (2015).
- Lemire, D., and Boytsov, L. (2015). Decoding billions of integers per second through vectorization. *Software: Practice and Experience*, 45(1), 1–29. Authors' preprint (arXiv:1209.2137v6, 2014); section and table numbers follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, Exercise 5.6. Cambridge University Press. Online edition (2009); the exercise number follows it.
- Ottaviano, G., and Venturini, R. (2014). Partitioned Elias-Fano indexes. In *Proceedings of SIGIR 2014*, 273–282. Abstract only.
- Pibiri, G. E., and Venturini, R. (2021). Techniques for inverted index compression. *ACM Computing Surveys*, 53(6), article 125. Authors' preprint (arXiv:1908.10598v2, 2020); section, table and page numbers follow it.
- Stepanov, A. A., Gangolli, A. R., Rose, D. E., Ernst, R. J., and Oberoi, P. S. (2011). SIMD-based decoding of posting lists. In *Proceedings of CIKM 2011*, 317–326. Authors' copy.
- Vigna, S. (2013). Quasi-succinct indices. In *Proceedings of WSDM 2013*, 83–92. Authors' preprint (arXiv:1206.4300v1, 2012); section numbers follow it.
- Yan, H., Ding, S., and Suel, T. (2009). Inverted index compression and query processing with optimized document ordering. In *Proceedings of WWW 2009*, 401–410. Cited from Lemire and Boytsov (2015) and Pibiri and Venturini (2021).
- Zukowski, M., Héman, S., Nes, N., and Boncz, P. (2006). Super-scalar RAM-CPU cache compression. In *Proceedings of ICDE 2006*, 59. Authors' copy (CWI repository); section numbers follow it.
