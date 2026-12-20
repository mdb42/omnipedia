---
title: From Bytes to Documents
summary: How files become the text an indexer tokenizes, and what counts as one document. The word *résumé* followed from its bytes to a broken index entry; code pages, Unicode and how UTF-8 and UTF-16 pack a code point, worked bit by bit; the evidence for an encoding and the three ways decoding fails; format identification, text extraction and boilerplate, with an undecoded entity that puts `lt` in 56 percent of Reuters-21578; language identification by Cavnar and Trenkle's n-gram profiles, worked by hand and measured by snippet length; and the document unit, from mail folders and books to passages and chunks.
tags: information retrieval, text processing, character encoding, document units
parent: text-processing-and-indexing
---

Turning files into indexable text takes four decisions, each inferred from evidence the file may not state: the encoding, the text extraction, the language, and the document unit. Each can fail without an error. UTF-8 *résumé* read as Windows-1252 becomes *rÃ©sumÃ©*, indexed as `rã` and `sumã`. In Reuters-21578 the undecoded entity `&lt;` occurs 8,694 times and puts the term `lt` in 56 percent of the 10,788 stories. A Cavnar–Trenkle n-gram identifier with 300-entry profiles for nine languages labels 20-character snippets correctly 85 percent of the time and 400-character ones 97 percent (medians of 30 seeded runs), confusing mostly close relatives such as Malay and Indonesian. Units too large cost precision; units too small cost recall. Limits: the profiles are small, and the unit trade-off is not measured here.

In [[search-engine-architecture|The Architecture of a Search Engine]], four Arctic sentences reach the indexer as clean English text, so parsing them takes no work at all. A real collection does not arrive that way. It arrives as files: bytes on a disk, in some character encoding, inside some file format, written in some language, and grouped in units that nobody chose with search in mind. The word *résumé*, saved in one encoding and read in another, reaches the index as two fragments that no query will ever match, and no program along the way reports a problem.

**Document delineation** is the first stage of text processing: turning the bytes of each file into a linear sequence of characters, and deciding which stretches of those characters count as one document. Manning, Raghavan, and Schütze (2008, §2.1) give the stage this name and divide it into obtaining the character sequence (decoding the encoding, decoding the format and extracting its text) and choosing the document unit; they place language identification at the start of tokenization (§2.2.1). Every later stage sees only what this one produces. A tokenizer cannot split a word it never received, and a ranking function cannot score a document that was cut in the wrong place.

This page assumes the two processes of indexing and querying from [[search-engine-architecture|The Architecture of a Search Engine]] and the vocabulary of [[what-is-information-retrieval|What Information Retrieval Is]]. It is the home of character encodings and the UTF-8 and UTF-16 layouts, of decoding failures, of format identification and text extraction, of language identification by character n-grams, and of the choice of document unit. It follows Manning, Raghavan, and Schütze (2008, §2.1, with §2.2.1 and §2.2.3 on language) and Croft, Metzler, and Strohman (2010, §3.5 and §3.7–3.8 on conversion, duplicates and noise, §4.3.1 and §4.4 on parsing and markup), with RFC 3629 for UTF-8 and Cavnar and Trenkle (1994) for the identifier. Its measurements use Reuters-21578, 10,788 news stories as distributed with the NLTK toolkit, and the Universal Declaration of Human Rights in nine languages.

## A word that vanishes without an error

The word *résumé* is six characters long. Stored as UTF-8, it occupies eight bytes, because each *é* needs two:

```text
r     é        s     u     m     é
114   195 169  115   117   109   195 169
```

Suppose a program reads those eight bytes but assumes they are in Windows-1252, the Western European code page of Windows. It decodes each two-byte sequence as two separate characters and produces *rÃ©sumÃ©*. Nothing fails. The indexer receives a valid string, tokenizes it, and stores fragments such as `rã` and `sumã`. Every query for *résumé* or *resume* now misses the document.

The damage is invisible in the output. It stays in the index until someone decodes the document again from its original bytes, and nobody does that without a reason to suspect the first decoding. A first stage that is wrong in this way needs explicit checks, because nothing downstream will complain. Where those checks can go depends on how characters become bytes in the first place.

## Code pages, Unicode and the bytes of a character

A computer stores text as numbers. A **character encoding** is the rule that maps between characters and numbers, and between numbers and the bytes that hold them.

**ASCII** has been the basic encoding for English since 1963. It assigns the numbers 0 to 127 to unaccented Latin letters, digits, punctuation and control characters, in seven bits (Croft, Metzler, and Strohman, 2010, §3.5.1, p. 50). That covers English and not *é*, *ß*, *ж* or *中*.

The first attempt to cover other languages was the **code page**: a single-byte encoding that keeps the first 128 values for ASCII and maps the values above 127 to the letters of one language or region. ISO 8859-1 (Latin-1) and Windows-1252 cover Western European languages, and others cover Cyrillic, Greek, Hebrew, Arabic and so on. Chinese, Japanese and Korean, with thousands of characters, got two-byte standards of their own (Croft, Metzler, and Strohman, 2010, §3.5.1, p. 50). A byte value such as 233 therefore means *é* in Latin-1 and something else in a Cyrillic code page. Croft and colleagues name the two costs of this design. A document cannot mix languages from different code pages, such as Hebrew and Japanese. And the text is no longer self-describing: storing the bytes is not enough, because the encoding that gives them meaning must be recorded somewhere else (p. 50). Every decoding failure on this page comes from that second cost.

**Unicode** removes the first cost by giving every character in every writing system one number, its **code point**, written U+ followed by hexadecimal digits: *é* is U+00E9, *€* is U+20AC, *中* is U+4E2D. A character as a reader perceives it can also be a sequence of code points. For example, *é* can be stored either as U+00E9 or as *e* followed by U+0301, a combining acute accent. [[token-normalization|Token Normalization]] reconciles the two.

Unicode by itself does not settle the second cost. It maps characters to numbers, not to bits, and several **encoding forms** turn the same code point into different bytes (Croft, Metzler, and Strohman, 2010, §3.5.1, p. 51):

| Character | Code point | UTF-8 bytes | UTF-8 length (bytes) | UTF-16 length (bytes) |
|---|---|---|---|---|
| A | U+0041 | `41` | 1 | 2 |
| é | U+00E9 | `C3 A9` | 2 | 2 |
| € | U+20AC | `E2 82 AC` | 3 | 2 |
| 中 | U+4E2D | `E4 B8 AD` | 3 | 2 |
| 😀 | U+1F600 | `F0 9F 98 80` | 4 | 4 |

The forms trade space against simplicity. UTF-32 spends four bytes on every character, so the twentieth character of a string starts at its eightieth byte, but English text takes four times the space it takes in UTF-8, and no ASCII software can read it. Croft and colleagues report that many applications therefore use UTF-32 inside a program, where random access matters, and UTF-8 on disk (§3.5.1, p. 51).

**UTF-8** was the answer to a specific problem. The Plan 9 operating system at Bell Labs had adopted Unicode and needed its text to pass through programs, pipes and file systems built for bytes and ASCII (Pike and Thompson, 1993). The transformation format in the draft ISO standard had two faults for that use: finding where a character began generally meant reading from the start of the string, and, as X/Open pointed out, a byte inside a multibyte character could equal an ASCII character such as the slash that separates directory names. RFC 3629 records that UTF-8 "was devised in September 1992 by Ken Thompson, guided by design criteria specified by Rob Pike" (Yergeau, 2003, §1). It was designed to be usable in Plan 9 "in a non-disruptive manner". It uses one to four bytes per character, and three of its properties matter for text processing (Yergeau, 2003, §1):

- Every ASCII file is already valid UTF-8, and an ASCII byte value never occurs inside a multibyte character. Existing English text needed no conversion, and software that splits text on ASCII characters keeps working.
- The first byte of a multibyte character says how many bytes belong to it, and every following byte has the form `10xxxxxx`, which can never be mistaken for a first byte. A program can find character boundaries starting from any point in a stream.
- Most byte sequences are not valid UTF-8. RFC 3629 puts it as "the probability that a string of characters in any other encoding appears as valid UTF-8 is low, diminishing with increasing string length." UTF-8 is therefore one of the few encodings that can be partly recognized from the bytes alone.

UTF-8 is now the usual encoding on the web. In November 2026 the W3Techs survey counted it on 99 percent of the websites whose encoding it could determine (W3Techs, 2026). **UTF-16**, used internally by Windows, Java and JavaScript, uses two bytes for most characters and four for the rest.

**Example (four bytes in UTF-16).** The emoji 😀, U+1F600, takes the two 16-bit units D83D and DE00 in UTF-16. A code point up to U+FFFF is stored as one 16-bit unit holding its own value. A code point above U+FFFF does not fit in 16 bits and is stored as a **surrogate pair** (The Unicode Standard, Version 18.0, §3.9.2, D91). Subtract hexadecimal 10000 from the code point, which leaves a number of at most 20 bits: $\text{1F600} - \text{10000} = \text{0F600}$, in binary `0000111101 1000000000`. The high ten bits, `0000111101` (hexadecimal 03D), are added to D800 to give the first unit, D83D. The low ten bits, `1000000000` (hexadecimal 200), are added to DC00 to give the second, DE00. The ranges D800 to DBFF and DC00 to DFFF are reserved for these units and are assigned to no character (§3.8, D72 and D74), so a decoder can tell half of a pair from a whole character. A program that counts 16-bit units therefore counts 😀 as two, which is why the same string can have different lengths in different programming languages.

### How UTF-8 packs a code point

The three properties of UTF-8 all follow from one bit layout, specified in RFC 3629 (Yergeau, 2003, §3). In one sentence: the code point's bits are poured into fixed slots, and the fixed bits around the slots say how many bytes belong together.

**The formal version.** A code point is written in binary, and its bits fill the `x` positions of one of four patterns, chosen by how many bits the code point needs:

| Code points | Bits needed | Byte pattern |
|---|---|---|
| U+0000 to U+007F | up to 7 | `0xxxxxxx` |
| U+0080 to U+07FF | up to 11 | `110xxxxx 10xxxxxx` |
| U+0800 to U+FFFF | up to 16 | `1110xxxx 10xxxxxx 10xxxxxx` |
| U+10000 to U+10FFFF | up to 21 | `11110xxx 10xxxxxx 10xxxxxx 10xxxxxx` |

Take *é*, U+00E9. In binary, hexadecimal E9 is `11101001`. That is eight bits, too many for the one-byte pattern, so the two-byte pattern is used. Its eleven payload positions take the code point padded on the left to eleven bits, `00011101001`. The first five bits, `00011`, fill the first byte, and the remaining six, `101001`, fill the second:

| | Prefix | Payload | Byte | Hex |
|---|---|---|---|---|
| First byte | `110` | `00011` | `11000011` | C3 |
| Second byte | `10` | `101001` | `10101001` | A9 |

These are the bytes 195 and 169 of *résumé* in the section on the vanishing word.

The euro sign U+20AC needs fourteen bits, more than the two-byte pattern's eleven, so it takes the three-byte pattern. Padded on the left to that pattern's sixteen payload positions, it is `0010 0000 1010 1100`. Split four, six and six, that gives `0010`, `000010` and `101100`. The bytes are `1110 0010` (E2), `10 000010` (82) and `10 101100` (AC), as in the encoding table.

Reading in the other direction, a decoder that sees a byte beginning `1110` knows that exactly two continuation bytes beginning `10` must follow. That is what makes damage detectable. RFC 3629 also requires decoders to reject sequences that only look valid, such as an "overlong" two-byte form of a character that fits in one byte, because a naive decoder that accepts them can be tricked into producing characters that a security check on the bytes never saw (Yergeau, 2003, §3 and §10).

**Example (a Chinese character).** The Chinese character 中, U+4E2D, takes three bytes in UTF-8, with the pattern `1110xxxx 10xxxxxx 10xxxxxx`. Hexadecimal 4E2D is `0100 1110 0010 1101`, which needs fifteen bits once the leading zero is dropped. That is more than the two-byte pattern's eleven and no more than the three-byte pattern's sixteen. Split four, six and six, the sixteen bits are `0100`, `111000` and `101101`, so the bytes are `1110 0100` (E4), `10 111000` (B8) and `10 101101` (AD), as the encoding table shows.

### Stored order and displayed order

The order of the decoded characters matters to an indexer as much as their identity. Arabic and Hebrew are written from right to left, with numbers and quoted foreign words running from left to right inside the same line. In Unicode the characters of such text are stored in the order in which they are read and spoken, and the reversals seen on the page are made by the software that displays the text. Manning, Raghavan, and Schütze (2008, §2.1.1 and Figure 2.2, pp. 20–21) make this point and add that it may not hold for documents in older encodings. An indexer therefore works on the stored order, in which the words of a phrase follow one another as a reader meets them, and not on the order of the glyphs on the screen.

## Deciding which encoding a file uses

A decoder must know the encoding before it can produce a single character, and because code-page text does not describe itself, documents often do not say. Manning, Raghavan, and Schütze (2008, §2.1.1, p. 20) note that determining the encoding can be treated as a classification problem but "is often handled by heuristic methods, user selection, or by using provided document metadata". The evidence comes in four kinds, roughly in order of reliability, although each format defines its own precedence:

1. **Byte order marks.** The character U+FEFF at the very start of a stream acts as a signature that identifies UTF-8, UTF-16 or UTF-32. In UTF-8 it is always the three bytes EF BB BF, and anywhere but the start it must be read as an ordinary (invisible) character (Yergeau, 2003, §6). The HTML standard's encoding sniffing algorithm checks for a byte order mark first and treats its answer as certain, ahead of any declaration (WHATWG, HTML Living Standard, §13.2.3.2).
2. **Declared encodings.** The `charset` parameter of an HTTP `Content-Type` header, a `<meta charset>` tag in HTML, or the encoding declaration of an XML file. In the HTML algorithm the HTTP header is also certain, while an encoding found by scanning the page for a `<meta>` tag is only tentative. Declarations are sometimes wrong, for instance when a file was converted and its header was not.
3. **Validity.** A file that is not valid UTF-8 is certainly not UTF-8. A long file whose bytes above 127 all form valid UTF-8 sequences almost certainly is UTF-8, by the property RFC 3629 states; the HTML standard's note on the same point says such files "are very likely to be UTF-8" (WHATWG, §13.2.3.2). A file of ASCII bytes alone decodes the same either way.
4. **Statistical detection.** The distribution of byte values and byte pairs differs among encodings and languages. The detector built for the Mozilla browser combines three methods: a check of which encodings the byte sequences are valid in, the distribution of characters, and the distribution of two-character sequences (Li and Momoi, 2001, §4.1). The HTML standard allows such autodetection only as a tentative late step, after the declarations.

Validity is decisive for UTF-8 and nearly useless for code pages. Windows-1252 assigns a character to almost every byte value, so almost any sequence of bytes is valid Windows-1252, and Latin-1, Windows-1252 and a Cyrillic code page all accept the same file. Between code pages only statistics can choose, which is why detection is least reliable exactly where it is most needed: on old single-byte files with no declaration.

Once the encoding is chosen, the choice itself is information. Manning, Raghavan, and Schütze (2008, §2.1.1, p. 20) suggest saving it, because it gives some evidence about the language of the document: a file in a Cyrillic code page is unlikely to be in French. The record also makes a wrong decoding repairable, since a later reader can go back to the original bytes knowing what was assumed.

## How decoding fails, and how an indexer notices

When the evidence for an encoding is missing or wrong, decoding errors take three common forms:

- **Mojibake**: valid text decoded with the wrong encoding, as in *rÃ©sumÃ©*. It produces plausible-looking garbage and passes every validity check.
- **Replacement characters**: a decoder that meets an invalid byte sequence can substitute U+FFFD, the replacement character (displayed as �). The text survives, but the affected words no longer match anything.
- **Silent deletion**: a decoder told to ignore errors drops the invalid bytes. *résumé* read as UTF-8 with errors ignored, from a file actually in Latin-1, becomes *rsum*.

All three can be produced from the two byte sequences that encode *résumé*, and their mechanics seen exactly. In UTF-8 the word is the eight bytes shown in the section on the vanishing word. In Latin-1 it is six bytes, `72 E9 73 75 6D E9`, with *é* as the single byte E9.

**Example (mojibake, byte by byte).** Given the UTF-8 pair C3 A9, a Windows-1252 decoder produces two characters, Ã for C3 and © for A9. Windows-1252 assigns a character to both bytes, as it does to nearly every byte value, so the decoder reports no error. The © is not a letter, so a tokenizer that keeps runs of letters treats it as a boundary, and *résumé* becomes two tokens, `rã` and `sumã`.

The table shows each failure and the tokens an indexer would then extract, with a tokenizer that lowercases and keeps runs of letters and digits:

| Bytes | Decoded as | Error handling | Text | Tokens indexed |
|---|---|---|---|---|
| UTF-8 | UTF-8 | | résumé | `résumé` |
| UTF-8 | Windows-1252 | | rÃ©sumÃ© | `rã`, `sumã` |
| Latin-1 | UTF-8 | replace | r�sum� | `r`, `sum` |
| Latin-1 | UTF-8 | ignore | rsum | `rsum` |

The other two failures come from the validity rule. The Latin-1 byte E9 is `11101001`, which in UTF-8 announces a three-byte character. But the next byte, 73 (`01110011`, the letter *s*), does not begin with `10`. The decoder must reject the sequence and either substitute U+FFFD or drop the byte.

The errors also compound. Text that has been mis-decoded once and saved again as UTF-8 can be mis-decoded a second time, and *résumé* becomes *rÃƒÂ©sumÃƒÂ©*. Each round makes the damage harder to reverse, because each adds characters that were never in the original.

**Example (a clean run is not a correct decoding).** A common reading of a clean run is that a decoder which raised no exception decoded correctly. The table refutes it on one word. Of the three faulty rows, only the replacement row leaves a mark that a program can count, the character U+FFFD. Mojibake is valid text in the wrong encoding, and deletion removes the evidence along with the bytes. The quiet run is the dangerous one.

A search engine's parser leans the same way. Croft, Metzler, and Strohman (2010, §4.3.1, p. 87) note that because a search index should represent every document in a collection, its document parser is often more tolerant of syntax errors than parsers in other applications. Their point is about markup, but the same choice applies to decoding: tolerance keeps a damaged document in the index, and it also lets the damage arrive there without a report. A robust indexer therefore makes its decoding visible:

- it records which encoding each document was decoded with, and on what evidence;
- it decodes with replacement rather than deletion, and counts the replacement characters in each document;
- it reports documents with many of them, since a sudden rise usually means a misidentified encoding rather than damaged files.

[[building-an-indexing-pipeline|Building an Indexing Pipeline]] follows the deletion failure through a working indexer that reads files with errors ignored, and shows the change to replacement with counted errors.

## Identifying the format and extracting its text

Correctly decoded characters are useful only if they are the document's text. Search engines index text, but text is stored in hundreds of incompatible file formats, and Croft, Metzler, and Strohman (2010, §3.5, p. 49) report that it is not uncommon for a commercial search engine to support more than a hundred file types. The order of extraction and decoding depends on the format. An HTML file is decoded into characters before its markup is parsed. A Word file or a zip archive must first be unpacked from its binary form (Manning, Raghavan, and Schütze, 2008, §2.1.1, p. 20), and a PDF stores text in internal encodings that only its extractor can interpret.

### Identifying the format

The format is usually declared: by a file extension, or by a MIME type such as `application/pdf` sent with a web page. A declaration can be checked against the file's **magic number**, the signature in its first bytes:

- PDF files begin with the characters `%PDF-` followed by a version number, such as `%PDF-1.3`.
- Word, Excel and PowerPoint files in their modern formats are ZIP archives that contain XML documents: a Word file unpacks into parts such as `[Content_Types].xml` and `word/document.xml`. A ZIP archive begins with a local file header, whose signature is the bytes `50 4B 03 04`, the letters `PK` followed by 3 and 4 (PKWARE, 2026, §4.3.7).

Extensions are easily wrong: renaming a file changes its extension and not its contents. The signature is much harder to get wrong by accident, though it can be ambiguous: `PK` identifies only a ZIP archive, not which format is inside. Careful systems check both. Format identification is the same kind of problem as encoding identification: a decision from evidence of uneven reliability, some of it stated by the file and some of it read from its bytes.

### Extracting the text

The usual way to handle a format is a converter that turns each document into a tagged text format such as HTML or XML. Croft, Metzler, and Strohman (2010, §3.5, p. 50) prefer that target to plain text because plain text would strip the headings and font sizes, and headings and bold text tend to contain words that describe a document's content well, which ranking can favor. General-purpose toolkits bundle format detection and extraction behind one interface; Apache Tika's own description says it detects and extracts metadata and text from "over a thousand different file types" (Apache Software Foundation, 2026). Each family of formats raises its own problems:

- **HTML** mixes content with markup, scripts, styles and **boilerplate**: navigation menus, footers, advertisements and links repeated on every page of a site. Indexing boilerplate makes every page of a site match the words in its menu. Markup languages also escape some characters as **entities**, such as `&lt;` for `<` and `&amp;` for `&`, which must be decoded back into characters before tokenization (Manning, Raghavan, and Schütze, 2008, §2.1.1, p. 20).
- **PDF** describes where glyphs appear on a page, not the order in which they should be read. Unless the file is tagged with its logical structure, an extractor must reconstruct reading order. In a two-column paper, reading straight across the page interleaves the two columns line by line. Extractors must also rejoin words hyphenated across line breaks, drop running headers, footers and page numbers, and map ligature glyphs such as *ﬁ* back to their letters. A scanned PDF contains only images of pages. It needs optical character recognition, which introduces its own errors.
- **Office documents** in their modern formats are structured XML inside an archive, so their text is easier to extract. Embedded objects such as charts, images and other documents need their own handling.

### Removing boilerplate from web pages

Boilerplate cannot be removed by a fixed rule, because every site lays out its pages differently, so detectors exploit a regularity that holds across sites. Croft, Metzler, and Strohman (2010, §3.8, pp. 63–68) describe several. In the news page they use as an example, the story occupies less than 20 percent of the display area, and the rest is banners, advertisements, navigation, services and copyright notices. Finn, Kushmerick, and Smyth (2001) observed that the main content of a typical page contains fewer HTML tags than the material around it. Writing the page as a sequence of tokens, each marked 1 for a tag and 0 for a word, the content is the stretch where the cumulative count of tags stays nearly flat, and the method chooses the start and end of that stretch to maximize the tags outside it plus the words inside it. Croft and colleagues note the method's condition: it works only when the material outside the content has a lower proportion of words than of tags, and it suits pages with a single content block. Methods that walk the page's DOM tree, or that group blocks by visual position, font and separators, can handle pages with several content blocks. Kohlschütter, Fankhauser, and Nejdl (2010) cut a page into text blocks at its HTML tags and classify each block as content or boilerplate from shallow features. Two of them carry most of the weight: the block's number of words, and its link density, the share of its words that sit inside links; with the same two features of the neighboring blocks, they give competitive accuracy (§1, §4.3). A third, text density, counts a block's words per line after wrapping it at a fixed width (§3.4), so a run of complete sentences scores high and a short menu item low. Trained on the CleanEval collection, their rule was as simple as keeping every block with a text density of at least 7 and a link density of at most 0.35 (§4.3). They describe Finn and colleagues' method as resting on two observations, that tags are denser in boilerplate and that main content is usually longer (§2), and found it on par with their own simplified classifiers on news pages (§4.3).

Structure that is not boilerplate is evidence worth keeping. In an HTML page the `<title>` element, the `<h1>` to `<h6>` headings, bold and italic text and the anchor text of links all mark words of some importance, and Croft, Metzler, and Strohman (2010, §4.4, pp. 101–103) describe a parser that recognizes this structure and makes it available to indexing, because words in the title, headings, bold text and anchor text are evidence of what a page is about and serve as features in ranking.

### An extraction error in Reuters-21578

Undecoded entities give a concrete case of an extraction error that reaches the index. The Reuters-21578 newswire collection, as distributed with the NLTK toolkit, is used for measurements across this part of the collection. It still contains the SGML entity `&lt;` wherever the original stories marked a company name or ticker with an angle bracket:

```text
NATIONAL AMUSEMENTS AGAIN UPS VIACOM &lt;VIA> BID
  Viacom International Inc said &lt;National
  Amusements Inc> has again raised the value of its offer for
```

The entity occurs 8,694 times in 6,067 of the 10,788 stories. A tokenizer that keeps runs of letters turns every occurrence into the term `lt`. That term becomes the sixteenth most frequent in the collection and appears in 56 percent of the documents, more than most genuine words. The frequency chart in [[stop-words|Stop Words]] shows it among the leaders.

The entity does no visible harm to a reader of the text, and an indexer that only checked whether documents parsed would never see it. It shows up in the list of most frequent terms, one of the cheapest checks an indexer can run, because a fragment repeated in half the collection cannot hide in a frequency ranking. The numbers were computed by the script `tools/experiments/textproc/delineation.py`.

### Metadata

Extraction should also collect **metadata**: title, author, creation date and language where the format records them. Croft, Metzler, and Strohman (2010, §4.4, p. 101) note that in applications such as email or literature search, fields such as author and date can be part of the query itself. Embedded fields are often missing, stale or inherited from a template (a report whose author is whoever created the template), so they need checking before they are trusted.

## Identifying the language

Language identification is needed because most later stages depend on the language. A stop list, a stemmer and a tokenizer for German are wrong for Finnish, and an English stemmer applied to French produces nonsense stems. Manning, Raghavan, and Schütze (2008, §2.2.1, p. 24) put it plainly: tokenization is language-specific, so it "requires the language of the document to be known".

### Why words are not the evidence

The obvious method is to keep a word list for each language and count which list a text's words fall into. Cavnar and Trenkle (1994, §4.0) give three reasons it falls short. Representative word lists are hard to build or obtain, especially for less-used languages. In a highly inflected language each word has many forms, so the lists must grow several times larger or the system needs a stemmer for each language, which in turn requires knowing the language. And text that came through optical character recognition contains misrecognized letters, which break exact lookup.

Short sequences of characters avoid all three problems. Manning, Raghavan, and Schütze (2008, §2.5, p. 46) suggest that language identification was perhaps first explored in cryptography, citing Konheim's (1981) character-level k-gram method, and report that with the arrival of widespread digital text many researchers found the character n-gram technique highly successful. Cavnar and Trenkle (1994) built a profile of each language from its most frequent character **n-grams**, sequences of one to five characters, and classified a document by comparing its own profile with each language's. Sequences such as *th*, *ing* and *the* are characteristic of English, *sch* and *ung* of German, and *ção* of Portuguese. The method needs no dictionary and tolerates misspellings, because a misrecognized letter spoils only the few n-grams that contain it, not the whole word (§6.0).

Later identifiers replaced the profile comparison with statistical or neural classifiers, but most still use character or byte n-grams as their features. Scripts give an even simpler first cut: text in Cyrillic, Greek, Hangul or Devanagari can be narrowed down from the Unicode code-point ranges alone, although a script alone does not settle the question: Cavnar and Trenkle (1994, §4.0) point out that most writing systems support more than one language.

### The n-gram profile method worked through

Cavnar and Trenkle's procedure is simple enough to follow by hand (1994, §3.1 and §3.2). In plain words: count which short letter sequences a text uses, rank them, and pick the language whose ranking looks most alike.

**N-grams.** The text is split into tokens consisting only of letters and apostrophes. Each token is padded with a blank in front and blanks behind, written here as `_`, and every n-gram of one to five characters is taken from it. For the word *text* this gives the letters themselves and

```text
bigrams     _t  te  ex  xt  t_
trigrams    _te tex ext xt_ t__
4-grams     _tex text ext_ xt__ t___
5-grams     _text text_ ext__ xt___ t____
```

The padding makes the beginnings and endings of words visible: `_t` records a word starting with *t*, and `e_` a word ending in *e*.

**Profiles.** All n-grams in a text are counted and sorted by frequency, most frequent first, and only their order is kept. A language's profile is the top of this list for a sample of text in that language. Cavnar and Trenkle observed that the top 300 or so n-grams of a profile are almost always characteristic of the language, and that from about rank 300 onward they begin to describe the subject of the text instead; they add that nothing is special about 300 itself, which they chose by inspection (§3.1). In their language tests they compared profiles of 100 to 400 n-grams.

The reproduction here keeps 300. Profiles were built for nine languages from the first half of each language's translation of the Universal Declaration of Human Rights, about 5,000 characters each. The first entries of the English profile are the single letters *e t n a o i r s h l*, then `e_`, the end of a word in *e*. Single letters dominate the top of every profile, as Cavnar and Trenkle describe; the n-grams that most distinguish languages come a little further down.

**The out-of-place distance.** A document's own profile is compared with each language profile. For every n-gram in the document's profile, the distance adds how far its rank there is from its rank in the language profile. An n-gram absent from the language profile adds a fixed maximum, here 300, the profile size; the paper leaves the exact value open (§3.2). The language with the smallest total wins.

The sentence *Everyone has the right to education.* has 152 distinct n-grams. The first eight, compared with the English and German profiles (ranks counted from 0):

| n-gram | Rank in sentence | English rank | Adds | German rank | Adds |
|---|---|---|---|---|---|
| `e` | 0 | 0 | 0 | 0 | 0 |
| `t` | 1 | 1 | 0 | 4 | 3 |
| `h` | 2 | 8 | 6 | 7 | 5 |
| `o` | 3 | 4 | 1 | 46 | 43 |
| `_e` | 4 | 126 | 122 | 104 | 100 |
| `_t` | 5 | 17 | 12 | absent | 300 |
| `a` | 6 | 3 | 3 | 6 | 0 |
| `e_` | 7 | 10 | 3 | 27 | 20 |

Summed over all 152 n-grams, the distance is 20,332 to English and 33,797 to German. French is second-closest at 31,426.

Most of the difference comes from absences. Of the sentence's n-grams, 44 are missing from the English profile and 103 from the German one, contributing 13,200 and 30,900. The method identifies a language mainly by which of its characteristic letter sequences a text contains, and only secondarily by how often.

### Short texts, close relatives and mixed documents

The method's dependence on which n-grams are present predicts its weaknesses. A short text contains few n-grams, so a handful of shared or missing sequences decides the result. Closely related languages such as Spanish and Portuguese, or Malay and Indonesian, share many of their characteristic n-grams. And a document that mixes languages has a profile that resembles no single language well.

The reproduction makes the first two weaknesses measurable. Snippets of whole words, at least a chosen number of characters long, were cut at random positions from the second half of each translation, which the profiles had not seen. Each snippet was classified among the nine languages. Each run classified 50 snippets per language at each length, and 30 runs with different random seeds give the spread.

**Example (which languages are confused).** At 20 characters, roughly the length of a search query, the classifier's mistakes are mostly between close relatives, not between more distant languages such as English and German. A short snippet contains few n-grams, and the ones it has are often shared by related languages. The counts follow the figure.

{{figure: langid-length.svg | Share of text snippets assigned to the correct one of nine languages, against snippet length in characters, for the n-gram profile method. The line is the median over 30 seeded runs and the narrow band the interquartile range. Notice how steep the curve is at the left: five-character snippets are identified correctly about 64 percent of the time, twenty-character snippets 85 percent, and 400-character snippets 97 percent, far above the 11 percent of guessing.}}

At 20 characters the median accuracy is 85 percent (interquartile range 84 to 86). It is about 64 percent at five characters and rises to 97 percent at 400. The most frequent errors are confusions between close relatives. At 20 characters, over the 30 runs, the three most frequent confusions were:

- Malay and Indonesian were mistaken for each other 996 times (507 in one direction and 489 in the other);
- Spanish was mistaken for Portuguese 234 times;
- German was mistaken for Dutch 71 times.

Even full sentences can be close calls. *Setiap orang berhak mendapat pendidikan* ('everyone has the right to education') is assigned to Malay with a distance of 25,808, against 26,289 for Indonesian. Every word in it is used in both languages. Cavnar and Trenkle (1994, §7.0) note that the raw distances are useful only for ordering the languages, not as an absolute measure of how good a match is, so a margin this small is a warning that the method itself does not raise.

These numbers come from small profiles, so they are lower than those of production identifiers trained on far more text. Cavnar and Trenkle trained on 20,000 to 120,000 bytes per language and tested on 3,478 Usenet articles in eight languages from fourteen newsgroups (§4.1–4.2). With profiles of 400 n-grams they report misclassifying 7 of the 3,478, or 99.8 percent correct (§4.3), though their Table 3 counts 4 of 295 short and 7 of 3,183 longer articles misclassified at that profile size, 11 in all. They kept track of articles of 300 bytes or less and found the method "only slightly sensitive to length": with 400-n-gram profiles the short articles were classified correctly 98.3 percent of the time and the longer ones 99.8 percent (§4.3, Table 2). Articles of that size are still long compared with a query. The script that produced the figure, `tools/experiments/textproc/delineation.py`, also prints the full distance tables.

The easy result holds under easy conditions. Manning, Raghavan, and Schütze (2008, §2.5, p. 46) note that written language identification is regarded as "a fairly easy problem", while spoken language identification remains more difficult. Baldwin and Lui (2010) reproduced how easy it can be over a few languages with long documents, then tested up to 67 languages on three datasets, including one drawn from Wikipedia, and found that the task becomes harder as the number of languages grows, as training data shrinks and as documents get shorter; on the Wikipedia data their F-score showed "pseudo-logarithmic growth" as documents got longer (§7.3, §8). They also found explicit character encoding detection unnecessary for language identification, and their most consistent models represented documents by byte bigrams or trigrams (§8). Language can thus be read from the raw bytes before the encoding is settled; that connection between the two stages is this page's, not the paper's.

Mixed documents break the method's assumption of one language per text. Cavnar and Trenkle (1994, §4.3) traced some of their errors to articles that still contained passages in two languages, mostly in signature blocks, where two language profiles were almost equally distant. Baldwin and Lui (2010, §7.3) saw the same effect measured: on their EUROGOV dataset longer test documents scored worse, because they were more likely to be "contaminated" with a second language or with extra-linguistic data such as tables of numbers. Manning, Raghavan, and Schütze (2008, §2.2.3, pp. 31–32) give the example of a French email quoting clauses from an English contract. They report that the usual practice is to detect the language at a predetermined granularity, such as whole documents or paragraphs, and apply that language's rules there, which still mishandles brief quotations. A single index then holds terms from several languages; terms can be tagged with their language, or the tagging omitted, since the same character sequence is rarely a word in two languages.

## Choosing the document unit

The text is now decoded, extracted and labeled with a language. One decision remains: the **document unit**, what the index treats as one retrievable item. It is easy to take one file as one document. Manning, Raghavan, and Schütze (2008, §2.1.2, pp. 20–21) show why that is often wrong in both directions:

- A traditional Unix mail folder in the mbox format stores a whole sequence of messages in one file, and each message should probably be its own document.
- A message with attachments may be one document, or the message and each attachment may be separate documents; an attached zip file may be unpacked and each file in it treated as a document.
- Going the other way, tools such as latex2html split a single PowerPoint file or LaTeX document into one HTML page per slide or subsection, and those files may need to be combined into one document.

Length raises the same question within a single file. Manning, Raghavan, and Schütze (2008, §2.1.2, pp. 21–22) call it the issue of **indexing granularity** and give the example of books: indexed whole, a book that mentions China in its first chapter and toys in its last would match the query `Chinese toys` without being relevant to it. The Arctic example shows the same problem. If a library indexes each whole book on polar science as one document, the query `arctic seabirds` matches nearly every one, because in several hundred pages the two words are likely to appear somewhere, often chapters apart and unrelated. The matches are real but mostly useless, and the reader still has to find the relevant pages inside the book.

Cutting the books into chapters, paragraphs or sentences fixes that and creates the opposite problem. Manning and colleagues describe it as a trade-off between [[precision-and-recall|precision and recall]]: if units are too large, a query matches documents in which its terms appear far apart and unrelated, and precision falls; if units are too small, the terms of a query may be spread across several units, none of which matches the whole query, and important passages are missed (§2.1.2, p. 22). They add that proximity search eases the problems of large units, that the need to index at several granularities at once is prominent in XML retrieval, and that choosing well requires understanding the collection, the users and their likely information needs.

### Passages inside documents

**Passage retrieval** offers a middle path, in either of two forms. A system can index passages as separate units, which needs no new ranking method but can split a relevant stretch of text across two passages (Callan, 1994, §1). Or it can keep returning whole documents and score each one partly by its best-matching passages, so that a long document is credited for the part that actually discusses the query. Callan (1994) tested the second form in the INQUERY system on five collections from three megabytes to two gigabytes. The natural first choice of passage, the author's own paragraphs, performed poorly in preliminary experiments on collections of short and medium-length documents, and the paragraphs themselves were uneven: in the Wall Street Journal a paragraph was sometimes one sentence and did not always mark a change of content, and Federal Register paragraphs varied widely in size (§2.1). Paragraphs merged or split to stay between 50 and 200 words were more effective than the authors' paragraphs in preliminary experiments, yet ranking documents by their single best bounded paragraph lost 2.9 percent of average precision on the Federal Register and 27.9 percent on TIPSTER volumes 1 and 2, while combining the paragraph evidence with the whole-document score gained 1.0 and 4.3 percent (§2.2). Callan warns that the Federal Register queries had very few relevant documents, about half of them only one, and that the TIPSTER runs were scored on the top 1,000 documents only and are not directly comparable with his other tables. Passages defined as overlapping windows of words worked better than passages based on paragraph boundaries, both alone and combined with the document score (§4). Callan concludes: "Perhaps the clearest result of the experiments is that it was always best to combine document-level evidence and passage-level evidence" (§4).

Structured formats such as XML make units explicit, since their markup can identify articles, sections and paragraphs. Current [[retrieval-augmented-generation|retrieval-augmented generation]] systems face the same decision under a different name. They split documents into **chunks** for embedding, and the trade-off applies to the chunk as to any other unit: a chunk that is too large matches on terms that are far apart, and a chunk that is too small can separate the terms of one query. [[passages-and-chunking|Passages and Chunking]] measures that choice.

### The same document twice

The unit question also has a collection-wide form: two files can hold one document. Croft, Metzler, and Strohman (2010, §3.7, p. 60) report studies finding that about 30 percent of the pages in a large web crawl are exact or near duplicates of pages in the other 70 percent (Fetterly, Manasse, and Najork, 2003), from copies, mirror sites and several URLs for one page. Such copies add no information for the searcher and cost resources at every stage, so they are removed or grouped during indexing. [[near-duplicate-detection|Near-Duplicate Detection]] gives the methods.

### Document identifiers

Whatever the unit, each one receives a **document identifier**, the number used in postings lists throughout the [[inverted-index|inverted index]]. The mapping from identifiers back to files, pages, messages or passages must be stored alongside the index, so that results can be shown to the user.

## Terms used on this page

- **Boilerplate**: the parts of a page repeated across a site (menus, footers, advertisements) that are not its content.
- **Byte order mark**: the character U+FEFF at the start of a stream, used as a signature for a Unicode encoding.
- **Character encoding**: the rule that maps characters to numbers and numbers to bytes.
- **Code page**: a single-byte encoding that keeps ASCII in values 0 to 127 and maps the values above to one language's letters.
- **Code point**: the number Unicode assigns to a character, written U+ and hexadecimal digits.
- **Document delineation**: turning a file's bytes into a character sequence and choosing the units that count as documents.
- **Document unit**: what the index treats as one retrievable item.
- **Encoding form**: a rule that turns code points into bytes, such as UTF-8, UTF-16 or UTF-32.
- **Entity**: an escaped character in markup, such as `&lt;` for `<`.
- **Magic number**: the signature in a file's first bytes that identifies its format.
- **Mojibake**: text decoded with the wrong encoding, valid but wrong.
- **N-gram (character)**: a sequence of n consecutive characters from a padded token.
- **Out-of-place distance**: the sum of rank differences between a document's n-gram profile and a language's.
- **Passage retrieval**: scoring or returning parts of documents rather than whole documents.
- **Surrogate pair**: two 16-bit units that hold one code point above U+FFFF in UTF-16.

## Worked problems

These problems are posed on this page's own examples: the UTF-8 and UTF-16 layouts, the three decoding failures, and the n-gram profile method. Every result is checked in `tools/experiments/textproc/delineation.py`, which also confirms that the two bit layouts used here agree with Python's encoders for every Unicode code point.

**Problem 1 (packing two code points).** Encode *ñ* (U+00F1) and 😀 (U+1F600) in UTF-8, showing the bits.

*Solution.* Hexadecimal F1 is `11110001`, eight bits. That is too many for the one-byte pattern's seven and fits the two-byte pattern's eleven. Padded on the left to eleven bits it is `00011110001`, split five and six into `00011` and `110001`. The bytes are `110 00011` (C3) and `10 110001` (B1): *ñ* is C3 B1.

Hexadecimal 1F600 is `1 1111 0110 0000 0000`, seventeen bits, more than the three-byte pattern's sixteen. It takes the four-byte pattern, whose payload has $3 + 6 + 6 + 6 = 21$ positions. Padded to 21 bits it is `000011111011000000000`, split three, six, six and six into `000`, `011111`, `011000` and `000000`. The bytes are `11110 000` (F0), `10 011111` (9F), `10 011000` (98) and `10 000000` (80): 😀 is F0 9F 98 80, as in the encoding table.

**Problem 2 (one word, four decodings).** The word *café* is stored once in UTF-8 and once in Latin-1. Give the bytes of each. Then give the text and the index tokens that result when the UTF-8 bytes are read as Windows-1252, and when the Latin-1 bytes are read as UTF-8 with invalid sequences replaced and with invalid sequences ignored. The tokenizer lowercases and keeps runs of letters and digits.

*Solution.* The letters *c*, *a*, *f* are ASCII, hexadecimal 63, 61 and 66 in both encodings. The *é* is C3 A9 in UTF-8, as worked in the section on packing a code point, and the single byte E9 in Latin-1. So the UTF-8 form is `63 61 66 C3 A9`, five bytes, and the Latin-1 form is `63 61 66 E9`, four bytes.

| Bytes | Decoded as | Error handling | Text | Tokens indexed |
|---|---|---|---|---|
| UTF-8 | UTF-8 | | café | `café` |
| UTF-8 | Windows-1252 | | cafÃ© | `cafã` |
| Latin-1 | UTF-8 | replace | caf� | `caf` |
| Latin-1 | UTF-8 | ignore | caf | `caf` |

In the second row, Windows-1252 reads C3 as Ã and A9 as ©. The Ã is a letter and joins the token, which lowercases to `cafã`. The © is not a letter and ends it. In the last two rows the byte E9 is `11101001`, which announces a three-byte character, but the input ends before any continuation byte arrives. The decoder substitutes U+FFFD or drops the byte, and either way the token is `caf`. None of the three faulty readings produces a term that the query `café` or `cafe` would match. Here the two failures of the Latin-1 file give the same token, where *résumé* gave `r`, `sum` and `rsum`, because the damaged character is at the end of the word.

**Problem 3 (mojibake twice).** The UTF-8 bytes of *résumé* are read as Windows-1252, the result is saved as UTF-8, and those bytes are read as Windows-1252 again. Count the bytes and the characters at each stage.

*Solution.* *résumé* is 6 characters and 8 bytes in UTF-8: four ASCII letters and two bytes for each *é*.

First wrong reading. Each of the 8 bytes becomes one character, so the text *rÃ©sumÃ©* has 8 characters. Saved as UTF-8, the four ASCII letters take one byte each. Ã (U+00C3) and © (U+00A9) lie between U+0080 and U+07FF and take two bytes each: Ã is C3 83 and © is C2 A9. The file is now $4 + 4 \times 2 = 12$ bytes.

Second wrong reading. Each of the 12 bytes becomes one character, so the text has 12 characters. The four bytes C3 83 C2 A9 that stand for one *é* are read as Ã, ƒ, Â and ©, since Windows-1252 assigns ƒ (U+0192) to the byte 83 and Â to C2. The text is *rÃƒÂ©sumÃƒÂ©*, as in the section on decoding failures. All four of those characters again lie between U+0080 and U+07FF, so saved as UTF-8 the text takes $4 + 8 \times 2 = 20$ bytes.

One *é* therefore occupies 2, 4 and then 8 bytes, and the word 8, 12 and then 20 bytes and 6, 8 and then 12 characters. The doubling is a fact about these two rounds, in which every character produced happens to need two bytes. It is not a general rule.

**Problem 4 (n-grams and the out-of-place distance).** (a) Count the n-grams of one to five characters that the profile method takes from the word *sea*, and give a formula for a word of $k$ letters. (b) A document's profile ranks three n-grams `e`, `t`, `a` at ranks 0, 1, 2. Language A's profile is `e`, `a`, `t`, `o` at ranks 0 to 3, and language B's is `a`, `n`, `e` at ranks 0 to 2. An n-gram absent from a language profile adds that profile's size. Classify the document.

*Solution.* (a) The word contributes its 3 letters as unigrams. Padded as `_sea____`, it contributes for each length from 2 to 5 one n-gram starting at each of its first four positions:

```text
bigrams     _s  se  ea  a_
trigrams    _se sea ea_ a__
4-grams     _sea sea_ ea__ a___
5-grams     _sea_ sea__ ea___ a____
```

That is $3 + 4 \times 4 = 19$ n-grams, all different. A word of $k$ letters contributes $k$ unigrams and, for each of the four lengths from 2 to 5, one n-gram starting at the leading blank and one at each letter, $k + 1$ in all, as Cavnar and Trenkle (1994, §2.0) state. The total is $k + 4(k+1) = 5k + 4$. For *text*, with $k = 4$, that is 24, which matches the 4 letters and the 20 longer n-grams listed in the section on the method. Only 23 of them are distinct, because the letter *t* occurs twice.

(b) To language A: `e` is at rank 0 in both and adds 0. `t` is at rank 1 in the document and 2 in A and adds 1. `a` is at rank 2 and 1 and adds 1. The distance is $0 + 1 + 1 = 2$. To language B: `e` is at ranks 0 and 2 and adds 2. `t` is absent from B and adds the profile size, 3. `a` is at ranks 2 and 0 and adds 2. The distance is $2 + 3 + 2 = 7$. The document is assigned to language A. As in the worked sentence, the largest single contribution comes from an n-gram that the losing profile lacks.

## An indexer infers what the file does not state

Before tokenization begins, every document has been decoded, extracted, assigned a language and cut into units, and none of the four decisions is stated by every file, nor can the statements a file does make be trusted blindly. The encoding came from declarations that can be stale and byte statistics that cannot separate code pages; the format from an extension checked against a signature; the language from which letter sequences happen to occur; the unit from a judgment about what searchers want returned. Because the stage is built to keep every document, a wrong guess does not stop it. It produces valid text: the *résumé* that became `rã` and `sumã`, and the `lt` that sits in 56 percent of the Reuters stories, both entered an index without a single error message. The defense follows from that. An indexer records each guess with its evidence, prefers failures that leave a mark (a replacement character over a deleted byte), and watches the statistics where silent errors surface: error counts per document, the most frequent terms, and the margin between the two closest languages.

What comes out of this stage is a sequence of characters per document, and later pages take it from there. [[tokenization|Tokenization]] cuts that sequence into tokens and shows that even *O'Neill's* has no single correct division. [[token-normalization|Token Normalization]] merges the two stored forms of *é* and other variants that decoding leaves distinct. [[stop-words|Stop Words]] finds the `lt` fragment among the most frequent terms of Reuters. [[passages-and-chunking|Passages and Chunking]] measures the unit question for retrieval by language models, and [[near-duplicate-detection|Near-Duplicate Detection]] finds the files that hold the same document. [[stemming-and-lemmatization|Stemming and Lemmatization]] ends by following one sentence through every stage, from its bytes to its index terms.

## References

- Apache Software Foundation (2026). Apache Tika. https://tika.apache.org/ Accessed 20 December 2026.
- Baldwin, T., and Lui, M. (2010). Language identification: The long and the short of the matter. In *Proceedings of NAACL-HLT 2010*, 229–237.
- Callan, J. P. (1994). Passage-level evidence in document retrieval. In *Proceedings of SIGIR 1994*, 302–310.
- Cavnar, W. B., and Trenkle, J. M. (1994). N-gram-based text categorization. In *Proceedings of the Third Annual Symposium on Document Analysis and Information Retrieval (SDAIR-94)*, 161–175.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §3.5 (pp. 49–52), §3.7 (p. 60), §3.8 (pp. 63–68), §4.3.1 (pp. 86–87) and §4.4 (pp. 101–103). Addison-Wesley. Authors' PDF edition.
- Fetterly, D., Manasse, M., and Najork, M. (2003). On the evolution of clusters of near-duplicate web pages. In *Proceedings of the First Latin American Web Congress*, 37–45. Cited from Croft, Metzler, and Strohman (2010, §3.7).
- Finn, A., Kushmerick, N., and Smyth, B. (2001). Fact or fiction: Content classification for digital libraries. In *DELOS Workshop: Personalisation and Recommender Systems in Digital Libraries*. Cited from Croft, Metzler, and Strohman (2010, §3.8).
- Kohlschütter, C., Fankhauser, P., and Nejdl, W. (2010). Boilerplate detection using shallow text features. In *Proceedings of WSDM 2010*, 441–450.
- Konheim, A. G. (1981). *Cryptography: A Primer*. John Wiley & Sons. Cited from Manning, Raghavan, and Schütze (2008, §2.5).
- Li, S., and Momoi, K. (2001). A composite approach to language/encoding detection. In *Proceedings of the 19th International Unicode Conference*. Mozilla archive copy.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §2.1 (pp. 19–22), §2.2.1 (p. 24), §2.2.3 (pp. 31–32) and §2.5 (p. 46). Cambridge University Press. Online edition (2009).
- Pike, R., and Thompson, K. (1993). Hello world or Καλημέρα κόσμε or こんにちは 世界. In *Proceedings of the Winter 1993 USENIX Conference*, 43–50. Revised online version (Plan 9 documentation).
- PKWARE (2026). *APPNOTE.TXT: .ZIP File Format Specification*, version 6.3.11, §4.3.7. Revised 6 November 2026.
- The Unicode Consortium. *The Unicode Standard*, Version 18.0, §3.8 (D72, D74) and §3.9.2 (D91). https://www.unicode.org/versions/Unicode18.0.0/ Accessed 20 December 2026.
- W3Techs (2026). Usage statistics of UTF-8 for websites. https://w3techs.com/technologies/details/en-utf8 Accessed 16 November 2026.
- WHATWG. *HTML Living Standard*, §13.2.3.2, Determining the character encoding. https://html.spec.whatwg.org/multipage/parsing.html Accessed 20 December 2026.
- Yergeau, F. (2003). UTF-8, a transformation format of ISO 10646. RFC 3629, Internet Engineering Task Force.
