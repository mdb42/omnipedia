---
title: Data Engineering
summary: The systems that store data and move it to analysts, at an introductory level, on the NCHS weekly death counts, whose export changed form in December 2026. CSV and what a text file keeps, including counts written as "3,381" that pandas reads as text; SAS transport; row against column layouts measured with zlib, and Parquet; schemas and the checks that catch a wrong type; ETL against ELT in SQLite, where unparsed counts give wrong totals without an error; databases, warehouses with star schemas, lakes and lakehouses; HDFS, MapReduce and Spark; and pinning inputs by SHA-256, where a table digest held while the file's bytes changed.
tags: data science, data engineering, ETL, ELT, data warehouse, data lake, lakehouse, Parquet, CSV, MapReduce, Hadoop, Spark, reproducibility, hashing
parent: data-wrangling
---

Data engineering builds the systems that collect, store, move and transform data for analysts. On the NCHS weekly death counts as exported in December 2026 (3,030,630 bytes, every non-empty field quoted, counts written like "3,381"), zlib compresses the fields stored column by column to 240,096 bytes, 37% less than the same field text stored row by row, quoted only where needed. Read with no options under pandas 2.2.3 or 3.1.1, 12 of the 13 count columns arrive as text; loaded as text into SQLite 3.49.1, the all-cause column gives 2019 totals for 52 jurisdictions, 24 of them too low, with no error. A dtype check and the SHA-256 digest of the parsed table each catch this; the digest of the five pinned columns, parsed with `thousands=","`, was unchanged by the new export, though the file's bytes changed. A CSV round trip under pandas 2.2.3 changes 384 of 4,899 NHANES diastolic-to-systolic ratios in their last bits (none under 3.1.1). Limits: one file; zlib, not Parquet's own encodings; no distributed engine was run.

The National Center for Health Statistics (NCHS) publishes weekly counts of deaths by state and cause for 2014 to 2019 on the data.cdc.gov portal, as dataset 3yf8-kanr (National Center for Health Statistics, 2021). The portal's metadata dates the rows to 21 January 2021. Until December 2026 the scripts of this site read the portal's classic CSV export of it, a file of 2,441,167 bytes as their runs recorded it. On 26 December 2026 that address was found answering 410 Gone, and the portal's response described the feature as deprecated since 7 October 2026 and sunset on 22 December 2026. The export that replaces it holds the same 16,902 rows and 30 columns in 3,030,630 bytes: every non-empty field is in double quotes, and counts of 1,000 or more carry a comma, as in `"3,381"`. Read with pandas' defaults, most of the count columns arrive as text. Parsed from that text, the five-column table the scripts pin by its SHA-256 digest gives a different digest; parsed with the comma declared as a thousands separator, it gives the pinned digest exactly. The pinned columns did not change; the system that writes the file did, and that system is the work of data engineering.

**Data engineering** is the building and running of the systems that collect data, store it, move it, transform it into usable tables and give analysts access to it. Analysts rarely build these systems, but they work inside them: the systems decide which columns exist, what types the values arrive with, how fresh the data are, and what a downstream check can rely on. The weekly file shows why that matters to an analyst: a formatting decision made by the portal's software reached every analysis that reads the export, and whether an analysis noticed depended on what its checks compared.

This page assumes reading and inspecting files in pandas from [[introduction-to-data-wrangling|Introduction to Data Wrangling]] and [[pandas|The pandas Package]], and joins from [[enriching-data|Enriching Data]]. It is the collection's home of file formats and what each keeps of a table, columnar storage, extract-transform-load and extract-load-transform pipelines, warehouses, lakes and lakehouses, distributed storage and computation, and the pinning of inputs by hash; SQL itself is in the [[databases|Databases]] collection. It follows RFC 4180 for CSV (Shafranovich, 2005), the SAS transport specification (SAS Institute, 2021), the Parquet documentation, Chaudhuri and Dayal (1997) for warehouses, Armbrust et al. (2021) for lakehouses, and the HDFS, MapReduce and Spark papers. Every number not attributed to a source comes from `tools/experiments/data-science/data-engineering.py` in the site's repository, run on 27 December 2026 with Python 3.13.5 and SQLite 3.49.1, under pandas 2.2.3 with NumPy 2.2.5 and again under pandas 3.1.1 with NumPy 2.5.5 in a separate environment; where the two pandas versions differ, both results are given.

## CSV and what a text file keeps

Comma-separated values are a common format of data exchange with little formal definition. RFC 4180, which documented the format in 2005, notes that "while this format is very common, it has never been formally documented" (Shafranovich, 2005, §1). Its rules are few (§2): one record per line, fields separated by commas, an optional header line, and double quotes around fields that contain commas, quotes or line breaks, while any other field "may or may not be enclosed in double quotes". The RFC also registers a MIME parameter so that a sender can say whether the header is present.

A CSV file stores text, with no types, no units, no distinction between a missing value and an empty string, and no record of what the columns mean, so every reader infers them. The weekly death counts show inference meeting a formatting choice. Their December 2026 export quotes every column name and all 287,334 non-empty data fields, and leaves the 219,726 empty ones bare. The quotes change nothing for pandas: `"2014"` in quotes is still read as an integer. The commas inside numbers do. Read with no options, 12 of the 13 count columns come back as text (dtype `object` under pandas 2.2.3, `str` under 3.1.1), because 14,743 of their fields contain a comma. The thirteenth, deaths from symptoms, signs and abnormal findings not elsewhere classified (ICD-10 codes R00–R99), stays numeric only because none of its weekly values reaches 1,000; its largest is 827. Passing `thousands=","` to `read_csv`, a parameter both versions document, parses all 13 as numbers. A column's type thus depended on its largest value, a failure of the same family as those in [[structuring-data|Structuring Data]], where a state code `01` is read as the number 1 and one letter turns a whole column into text.

Types are also lost in the other direction, when a table is written to CSV and read back. Writing the 5,533 examined NHANES 2017–2018 adults (National Center for Health Statistics, 2020a, 2020b), with a few added columns, and reading the file back with pandas shows what survives:

| Column | Type written | Type read back |
|---|---|---|
| person number, age | integer | integer |
| systolic, diastolic reading | float | float |
| sex | category | text (`object` in 2.2.3, `str` in 3.1.1) |
| a date column (added for the demonstration) | datetime | text (`object` in 2.2.3, `str` in 3.1.1) |
| reading present | Boolean | Boolean |
| diastolic ÷ systolic | float | float; 384 of 4,899 values changed in 2.2.3, none in 3.1.1 |

The category and the date come back as plain text, and their types must be supplied again at every read. Less obviously, the ratio column does not come back exactly under pandas 2.2.3. The written text identifies every value, since reading it with `float_precision="round_trip"` recovers all 4,899 exactly; but the default "ordinary converter" of pandas 2.2 (pandas development team, 2024) returns 384 of them different in the last binary digits, the largest difference $8.3 \times 10^{-17}$. In pandas 3.1, "All float precision modes now use the same converter", and the argument is deprecated (pandas development team, 2026); under pandas 3.1.1 the default round trip of this column is exact. The difference is negligible for analysis but enough to make two tables that should be identical compare unequal, which is one more reason to record the library version with a result.

## SAS transport files keep names and labels but store every number as a float

The NHANES files use the SAS transport (XPORT) format, defined for the data files of SAS Versions 5 and 6, whose record layout SAS publishes (last updated October 2021). Its records are 80 bytes long, a variable's name field holds eight characters, and "all floating-point numbers are stored using the IBM-style double", the representation of IBM mainframes, which a reader must convert (SAS Institute, 2021, Introduction and Record Layout). A self-describing binary format like this keeps more than CSV does (names, labels, and whether each variable is numeric or text) but less than a modern one: every number, identifiers and codes included, is stored as a floating-point value, and the conversion can go wrong at the edges, as the zeros that pandas reads as $2^{-260}$ in [[cleaning-data|Cleaning Data]] show.

## Row and column layouts, and Parquet

A file stored row by row keeps each record together, while a columnar file keeps each column together, and the second suits analysis, which usually reads a few columns of many rows. Most file formats, CSV among them, store all of the first record, then all of the second, so a query that needs one column must read everything. Melnik et al. (2010, §1), describing Google's Dremel system, give the advantage of a column-striped layout in two parts: it "enables it to read less data from secondary storage and reduce CPU cost due to cheaper compression". Apache Parquet, an open columnar file format, splits a table into row groups and stores within each a chunk per column, with the file's metadata written at the end, so that readers can "first read the file metadata to find all the column chunks they are interested in" (Apache Software Foundation, n.d., File Format). That metadata also holds the schema, each column's name and type (Apache Software Foundation, n.d., Metadata), so a reader takes the types from the file instead of inferring them.

Both effects can be measured on the weekly death counts, 16,902 rows and 30 columns in the 3,030,630-byte export of December 2026, using the general-purpose zlib compressor at its highest level:

{{figure: row-and-column-sizes.svg | The weekly death counts file, 3,031 kB as exported in December 2026. Compressed as one stream of rows it takes 397 kB, and 383 kB when the same field text is written as rows quoted only where needed; with each column's values compressed separately, 240 kB, 40% less than the published rows and 37% less than the minimally quoted ones. A query that needs only the all-cause count reads one compressed column of 30 kB.}}

Compressed as it stands, row after row, the file takes 397,260 bytes. Compressing each column's values separately, as the `csv` module reads them from the file (quotes removed, commas inside numbers kept), takes 240,096 bytes in total, 40% less. Part of that gap is the quotes, which the column text lacks; written back as rows with quotes only where needed, the same fields take 2,485,396 bytes and compress to 382,767, so the column layout saves 37% against rows of identical text. A likely reason, which the script does not isolate, is that a column holds values of one kind next to each other, where the compressor finds repeats; the extreme case is the suppression flag column for all-cause deaths, empty in every row, which compresses to 40 bytes. A query that needs only the all-cause count reads that column alone, 30,003 bytes, less than 8% of the compressed file.

Parquet adds encodings designed for columns, such as a dictionary of the values found in a column chunk, with each value stored as an integer index into it (Apache Software Foundation, n.d., Encodings). The script uses only the Python standard library for this measurement, so its figures are for zlib's effect on the two layouts, not for Parquet; how much smaller Parquet's encodings make this file was not measured. Nor was whether pandas' category and datetime types survive a Parquet round trip, which needs the pyarrow or fastparquet package.

Where work writes and reads whole records one at a time, as in the transactional databases described under "Databases, warehouses, lakes and lakehouses" below, a row layout keeps all of a record's values in one place, which is what that work reads.

## Schemas and the checks that enforce them

A **schema** states what a table must look like: its columns, their types, and the rules their values obey. Databases enforce schemas when data are written; files like CSV do not, so analysts and pipelines check them when data are read. A schema written as code is a set of assertions, here on the NHANES 2017–2018 demographics, blood pressure and weight history files (National Center for Health Statistics, 2020a, 2020b, 2020c):

| Rule (NHANES 2017–2018) | Violations |
|---|---|
| person number unique | 0 |
| sex is 1 or 2 | 0 |
| age between 0 and 80 | 0 |
| systolic readings even and between 60 and 260, or missing | 0 |
| diastolic below systolic in each reading pair | 0 |
| self-reported weight between 50 and 700 pounds, or missing | 113 |

The 113 violations are the refused and don't-know codes 7777 and 9999 of [[cleaning-data|Cleaning Data]]. A schema check does not decide what to do with them, but it makes sure they are noticed every time the data are loaded, rather than once by an analyst who happened to look. Pipelines run such checks automatically and stop or set aside data that fail.

The weekly file's December 2026 export needs a check of type. Asking whether each of the 13 count columns has a numeric dtype fails on 12 columns when the file is read with no options, and passes on all 13 with `thousands=","`. A type check sees only types, though. To test what it misses, the script makes a synthetic variant of the file in which each comma inside a quoted number is replaced by a period, as files do that write the decimal mark as a comma (the pandas documentation's example for its `decimal` parameter is "use ',' for European data"; pandas development team, 2024). pandas then reads Arizona's 1,332 deaths in the first week of 2019 as 1.332, every count column is numeric, and the type check passes. A rule on values catches it: counts must be whole numbers, and in the variant they are not. The pinned table digest also catches it, since the parsed numbers differ.

## Pipelines: ETL and ELT

A **pipeline** moves data from where it is produced to where it is analyzed, on a schedule and without manual steps. The classic design is **extract, transform, load** (ETL): extract records from the operational systems, transform them in a separate staging area into clean, consistent tables, and load the result into an analytical database. Chaudhuri and Dayal (1997, abstract and §2–3) describe the back end of a data warehouse as tools "for extracting, cleaning and loading data", and its steps as data cleaning, transformation, loading, and the refreshing of the warehouse as sources change.

{{figure: etl-and-elt.svg | ETL transforms data in a staging area before loading it into the warehouse. ELT loads raw data first and transforms it inside the warehouse or lake, usually with SQL. The boxes are roles, not products.}}

**Extract, load, transform** (ELT) reverses the last two steps: raw data are loaded as they are, and transformed inside the analytical system, usually by SQL queries. ELT needs an analytical system cheap enough to hold the raw data and fast enough to do the transformation itself. It keeps the raw data available for transformations not yet thought of, at the cost of storing it.

ELT can be shown in miniature with SQLite, the database built into Python. The weekly death counts are loaded, 16,902 rows and 30 columns, with column names normalized (`All  Cause`, with its two spaces, becomes `all__cause`), and then transformed with SQL: one query sums the 2019 weeks by jurisdiction, folds New York City into New York and drops the national total.

```sql
select case when jurisdiction_of_occurrence = 'New York City' then 'New York'
            else jurisdiction_of_occurrence end as name,
       sum(all__cause) as deaths
from weekly_raw
where mmwr_year = 2019 and jurisdiction_of_occurrence not in ('United States')
group by 1
order by 1
```

Loaded from counts that pandas parsed with `thousands=","`, the query returns 52 rows totalling 2,875,271 deaths, and they agree exactly with the same sums computed in pandas, as [[enriching-data|Enriching Data]] computes them before joining populations (there with the national row kept). The [[sql-aggregate-functions|Aggregate Functions]] and [[sql-queries-in-python|Queries in Python]] articles cover the SQL and the connection from Python.

**The same query on unparsed counts.** Loading the file "as it is", read with no options, stores every all-cause count as text. The query still runs and still returns 52 rows, but they total 776,599. In SQLite 3.49.1, `sum()` took the text `'3,381'` as 3, the digits before the comma, which is consistent with SQLite's documented rule for turning text into a number, keeping "the longest possible prefix" that reads as one (SQLite, n.d.-b, CAST expressions); because its inputs were not integers, `sum()` returned floating-point values, as documented (SQLite, n.d.-a). The 28 jurisdictions with no week of 1,000 deaths or more come out right. The other 24 come out too low, with nothing to mark them: Arizona, whose every week of 2019 had between 1,000 and 1,999 deaths, gets 52 deaths instead of 60,450, one for each week. The same text meets three different fates on the routes of this page. SQLite returns wrong numbers silently; pandas' `groupby(...).sum()` joins the strings end to end, without an error under both pandas versions, so Alabama's total begins `'1,0771,090...'` ([[cleaning-data|Cleaning Data]] works through that case); and Python's own `sum`, in the MapReduce sketch below, is the only one that fails loudly: `unsupported operand type(s) for +: 'int' and 'str'`.

Three checks catch the silent cases. A check that each count column has a numeric dtype fails on 12 columns. Comparing the two routes fails too, because the SQL and pandas results disagree, though that comparison fires only because the two routes failed in different ways. And the pinned digest of the parsed table differs from the recorded one. ELT can keep the text and move the parsing into the transform: summing `cast(replace(all__cause, ',', '') as integer)` over the text-loaded table returns the same 52 totals as the numeric load. The raw data stay available, and in exchange every query that uses them must know how they were written.

## Databases, warehouses, lakes and lakehouses

### Databases

An operational, or transactional, database records an organization's activity as it happens: orders, payments, appointments. Chaudhuri and Dayal (1997, §1) characterize this work, on-line transaction processing (OLTP), as "short, atomic, isolated transactions" that "require detailed, up-to-date data, and read or update a few (tens of) records accessed typically on their primary keys". Such databases are designed for consistency and fast updates, with tables normalized so that each fact is stored once ([[relational-databases|Relational Databases]]).

### Data warehouses

A **data warehouse** collects data from many operational systems into one database designed for analysis. Chaudhuri and Dayal (1997, §1) quote Inmon's definition, a "subject-oriented, integrated, time-varying, non-volatile collection of data that is used primarily in organizational decision making", and explain that the warehouse is maintained separately from the operational databases because analytical processing has "quite different" functional and performance requirements from transactions. Warehouses hold historical and consolidated data, and so, the authors write, "tend to be orders of magnitude larger than operational databases".

Most warehouses organize their tables as a **star schema**: "a single fact table and a single table for each dimension" (Chaudhuri and Dayal, 1997, §5). The fact table holds the measurements, one row per event, with keys pointing to the dimension tables, which describe the who, when and what. The weekly death counts reorganized this way have a fact table of 219,726 rows (jurisdiction, week, cause, deaths), 13 causes for each of the 16,902 weekly rows, and three small dimension tables: 54 jurisdictions, 313 weeks with their dates, and 13 causes (all causes, natural causes and the eleven specific causes with their ICD-10 codes). In such a design, attributes that describe a jurisdiction, such as its population or region, are stored once in its dimension table instead of on every row of the facts. Analysis then joins the facts to the dimensions it needs, which is the joining of [[enriching-data|Enriching Data]] with the keys designed in advance.

### Data lakes and lakehouses

A warehouse requires data to fit its schema before loading ("schema-on-write"). That excludes data that do not fit tables, such as images, audio and free text, and data whose use is not yet known. A **data lake** stores files of any kind cheaply, in open formats, and imposes structure only when the data are read ("schema-on-read"). Armbrust, Ghodsi, Xin and Zaharia (2021, §1) trace this history: first-generation platforms loaded data into warehouses with schema-on-write; second-generation platforms offloaded raw data into lakes, "low-cost storage systems with a file API that hold data in generic and usually open file formats, such as Apache Parquet and ORC", beginning with Hadoop's file system, and ETLed a subset onward into a warehouse for the most important reporting. They describe the result, two systems kept in step, as complex, prone to staleness and failures, and costly.

Their proposal, the **lakehouse**, keeps the data in open columnar files in a lake and adds the features of a warehouse on top: transactions, schemas, indexing and fast SQL. All four authors are affiliated with Databricks, a company that sells a lakehouse platform (two also with universities), and the paper is an argument for an architecture as well as a description of one: its abstract "argues that the data warehouse architecture as we know it today will wither in the coming years". For an analyst, what matters is which kind of system holds the data and whether it is queried through SQL, files or both.

## Computing at scale

When data outgrow one machine, both storage and computation are spread over many.

**Distributed storage.** The Hadoop Distributed File System (HDFS) splits each file "into large blocks (typically 128 megabytes ...)" and replicates each block on several machines, "typically three" (Shvachko, Kuang, Radia and Chansler, 2010, §II.A), with no machine holding more than one replica of a block (§III.B). If a machine fails, every block it held still exists elsewhere, and the system copies under-replicated blocks to restore the count (§III.C); capacity grows by adding machines. At the time of the paper, Yahoo's Hadoop clusters spanned 25,000 servers storing 25 petabytes of application data (§I). A search engine faces the same problem with an index too large for one machine, and [[search-at-scale|Search at Scale]] shows how it partitions the index by document or by term and replicates each part.

**MapReduce.** Dean and Ghemawat (2004, abstract) described Google's programming model for computing over such data: the user writes a *map* function that turns each input record into intermediate key and value pairs and a *reduce* function "that merges all intermediate values associated with the same intermediate key"; the system handles partitioning, scheduling across many machines and recovery from failures. Wickham (2011, §1) relates it to split-apply-combine: "the map step corresponds to split and apply, and reduce corresponds to combine". The annual death count by jurisdiction is a small MapReduce, run here on the 2,808 rows of 2019 (54 jurisdictions for 52 weeks) with counts parsed as numbers:

```python
from collections import defaultdict

pairs = [(row.jurisdiction, row.deaths) for row in weekly_2019]   # map: 2,808 pairs
groups = defaultdict(list)
for key, value in pairs:                                          # shuffle: gather by key
    groups[key].append(value)
totals = {key: sum(values) for key, values in groups.items()}     # reduce: 54 totals
```

The 54 totals equal those of a pandas `groupby`. On a cluster the pairs would be produced on many machines and the shuffle would move each key's values to one machine to be reduced. [[index-construction|Index Construction]] shows the same model at work on a larger job, building an inverted index with MapReduce, and the second worked problem below shows how a combiner shrinks the shuffle.

**Spark.** Zaharia et al. (2012, §1) start from a limit of MapReduce-style frameworks: the only way to reuse data between computations was to write it to external stable storage, which is costly for computations that pass over the same data many times, such as iterative model fitting. Their resilient distributed datasets are collections partitioned across a cluster and kept in memory, which recover from failures by recomputing lost partitions from the record of operations that produced them, their lineage (§2). Their system, Spark, ran some iterative machine learning and graph applications up to 20 times faster than Hadoop, a speedup the authors attribute to avoiding input-output and deserialization costs by keeping data in memory (§6).

The files on this page, the largest about 3 MB, fit in one machine's memory, and pandas or SQLite on one machine does every step here. At what size a distributed engine starts to pay for its complexity, for a group-by like this one, was not measured.

## Reproducibility: pinning inputs by hash

An analysis is reproducible only if its inputs can be recovered exactly, and public data change: agencies correct files, add rows and change how they export them. Wilson et al. (2017, Box 1 and "Data management") put first among their practices "Save the raw data", and where a local copy is impractical, as for large, stable databases, "record the exact procedure used to obtain the raw data, as well as any other pertinent information, such as an official version number or the date of download".

The scripts on this site check every downloaded file against a **cryptographic hash**, a SHA-256 digest of its bytes recorded in the script when it was written. The NHANES demographics file of 3,412,720 bytes, for instance, must hash to `c0b46e03...b7ee73ec`, and the blood pressure file of 1,466,000 bytes to `f98f1d9a...38fb3423`. If the agency replaces either file, the digest changes and the script stops with an error instead of producing different numbers silently. A good hash function makes any change visible: changing a single death count in the weekly table by one changes 130 of the 256 bits of its digest, about half, as expected of a hash with no relation between similar inputs (the first worked problem makes "about half" exact).

For the weekly death counts the scripts hash the parsed table instead of the file: the five columns used (jurisdiction, year, week, all-cause and cancer deaths), sorted and written in a fixed text form, whose digest is `10da050c...2dda270`. That choice was tested in December 2026. The classic export (2,441,167 bytes, SHA-256 `4917c114...1252edca`, as the script's earlier runs recorded it) gave way to the new one (3,030,630 bytes, `53fd696f...29a0517`), so a pinned file digest would have failed. The table digest, computed from counts parsed with `thousands=","`, was the same as before, so the five columns it covers were unchanged (the other 25 columns are not covered by it); computed from the counts left as text, it differed, so the same check would have refused the misread file. A file digest guards bytes, and a table digest guards content, but only content as the parse defines it: the digest is as good as the parse it follows.

Recording the code, the inputs' digests and the versions of the libraries used is what lets an analysis be rerun later and give the same numbers, or show exactly why they differ. One change of export is one observation; how often the portal's exports change bytes without changing content was not measured.

## Worked problems

The numbers are computed by `tools/experiments/data-science/data-engineering.py`, with the same results under pandas 2.2.3 and 3.1.1.

**Problem 1 (how many bits of a digest should change?).** Changing one death count by one changed 130 of the 256 bits of the table's digest. What number should be expected, and is 130 typical?

*Model.* An ideal hash makes its output look unrelated to its input: changing the input flips each output bit with probability one half, independently of the others. Under that model the number $X$ of differing bits has the binomial distribution with $n = 256$ and $p = 1/2$, so its mean is $np = 128$ and its standard deviation $\sqrt{np(1-p)} = \sqrt{64} = 8$. The probability of 130 or more is $\sum_{k=130}^{256} \binom{256}{k} / 2^{256} = 0.426$ (exact, rounded to three places), so 130 is an unremarkable value.

*Experiment.* Changing each of the first 30 counts of the canonical table by one, one at a time, gives 30 digests. The number of bits that differ from the original digest has median 129, interquartile range 121.5 to 134.75, range 112 to 141, mean 128.2 and sample standard deviation 7.8. The binomial model puts its quartiles near $128 \pm 0.674 \times 8$, about 122.6 and 133.4. A two-sided z-test of the mean against 128, with the model's standard deviation of 8 and the 30 single-count changes as the units, gives $p = 0.87$: the 30 values are consistent with the model. They do not establish it. The binomial model is an idealization, and 30 changes to one table test it only weakly.

**Problem 2 (a combiner shrinks the shuffle).** In the MapReduce sketch every one of the 2,808 weekly records of 2019 was sent to the reducers as its own pair. Split the records among four map tasks of 13 weeks each and let each task add up its own records by jurisdiction before sending them. How many pairs are sent, and why is the answer still right?

*Result.* Each task holds 702 records covering all 54 jurisdictions, so it sends 54 partial sums, 216 pairs in all instead of 2,808, a thirteenfold reduction. The reducers add the partial sums and obtain the same 54 totals, which the script checks.

*Why it works.* Dean and Ghemawat (2004, §4.3) introduce such a **combiner**, a partial merge on each map machine, for the case in which the reduce function is commutative and associative. Addition is both, so a total can be computed from partial totals grouped in any way and in any order. A mean is not: the mean of the four tasks' means weights each task equally, whatever its number of records. In this split each task holds 13 weeks of every jurisdiction, so the mean of means happens to be right; with tasks of 10, 13, 13 and 16 weeks it is not, and the national row's weekly mean comes out 190 deaths too high (190.33, the largest error of the 54 rows). This is the same problem as the mean of person means in [[introduction-to-data-wrangling|Introduction to Data Wrangling]]. The standard repair is to send pairs of a sum and a count, which do add, and to divide only at the end.

**Problem 3 (the bytes of a file against the content of a table).** Read the December 2026 weekly CSV into pandas, with `thousands=","`, and write it back out. Does the file's digest survive? Does the canonical table's?

*Result.* The rewritten file has 2,717,713 bytes instead of 3,030,630, and its digest differs. The very first line already differs: the export quotes every column name, and pandas writes them bare. In the data lines, `"3,381"` becomes `3381`, and a count such as `"38"` in a column that also has blanks is read as a float and written back as `38.0`. Nothing in the data changed: read back, the rewritten file gives the same 30-column table as the export. Reading the rewritten file and building the canonical five-column table gives the same digest as before, `10da050c...2dda270`, the one pinned in the scripts. A file digest guards the exact bytes and fails on any re-export, while a table digest guards the content and survives a change of formatting, as long as the parse is right. A pipeline that must notice only real changes in the data should compare the second.

## Bytes, types and content

Each layer between a published file and a result can change without an error, and a check sees only what it compares. The weekly file's bytes changed in December 2026 while its pinned content did not; its types changed when it was read with the defaults, and a SQL sum then returned 24 wrong totals and 28 right ones without an error; a CSV round trip under pandas 2.2.3 kept the types of six columns, lost two, and moved 384 floats by at most $8.3 \times 10^{-17}$. A file digest would have flagged the change of export and sees neither misreading; a type check saw the misread columns but passed the synthetic variant whose periods read as decimal points; the table digest caught both, because it compares the parsed values of its five columns with recorded ones. A pipeline catches only what its checks compare, so each layer needs a check of the property that must not change there.

The systems around these checks have pages of their own. [[relational-databases|Relational Databases]] gives the integrity constraints a database can enforce when data are written, the ones SQLite does not enforce by default, and the normalization of operational tables, and [[sql-queries-in-python|Queries in Python]] connects Python to SQLite and shows which column types `pandas.read_sql` infers from the values. [[search-at-scale|Search at Scale]] partitions and replicates an index across machines, and [[index-construction|Index Construction]] builds one with MapReduce. [[visualizing-one-feature|Visualizing Data with One Feature]] begins the exploration of 5,533 NHANES adults joined from public survey files in the way this part of the collection describes.

## In Python

```python
import hashlib, sqlite3
import pandas as pd

# pin an input file
digest = hashlib.sha256(open("DEMO_J.xpt", "rb").read()).hexdigest()
assert digest == "c0b46e0345ea19404928656277c8b0d10b0cca348a9b2fe4fc3c67e8b7ee73ec"

# read CSV with explicit types and separators; exact floats need float_precision="round_trip"
# in pandas 2.2 (deprecated in pandas 3.1, whose default is exact here)
df = pd.read_csv("data.csv", dtype={"STATE": str}, thousands=",")
counts = ["All  Cause", "Natural Cause"]
assert all(pd.api.types.is_numeric_dtype(df[c]) for c in counts)   # a type check
assert all((df[c].dropna() % 1 == 0).all() for c in counts)        # a value check

# Parquet keeps the schema (needs the pyarrow or fastparquet package)
df.to_parquet("data.parquet")
df = pd.read_parquet("data.parquet", columns=["name", "deaths"])   # read only some columns

# load raw, transform in SQL (ELT); parse text counts inside the query
con = sqlite3.connect("analysis.db")
raw.to_sql("weekly_raw", con, index=False, if_exists="replace")
annual = pd.read_sql_query(
    "select ..., sum(cast(replace(all__cause, ',', '') as integer)) ... group by 1", con)
```

The numbers in this article are computed by `tools/experiments/data-science/data-engineering.py` in the site's repository, which uses only pandas, NumPy and the Python standard library (including `sqlite3`, `zlib`, `csv` and `hashlib`).

## References

- Apache Software Foundation (n.d.). File format. *Apache Parquet documentation*. https://parquet.apache.org/docs/file-format/ (Consulted 27 December 2026, with its Metadata and Encodings pages.)
- Armbrust, M., Ghodsi, A., Xin, R., and Zaharia, M. (2021). Lakehouse: A new generation of open platforms that unify data warehousing and advanced analytics. In *Proceedings of the 11th Conference on Innovative Data Systems Research (CIDR '21)*. https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf
- Chaudhuri, S., and Dayal, U. (1997). An overview of data warehousing and OLAP technology. *ACM SIGMOD Record*, 26(1), 65–74. https://doi.org/10.1145/248603.248616
- Dean, J., and Ghemawat, S. (2004). MapReduce: Simplified data processing on large clusters. In *Proceedings of the 6th Symposium on Operating Systems Design and Implementation (OSDI '04)* (pp. 137–149). USENIX Association. https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/dean/dean.pdf
- Melnik, S., Gubarev, A., Long, J. J., Romer, G., Shivakumar, S., Tolton, M., and Vassilakis, T. (2010). Dremel: Interactive analysis of web-scale datasets. *Proceedings of the VLDB Endowment*, 3(1–2), 330–339. https://doi.org/10.14778/1920841.1920886
- National Center for Health Statistics (2020a). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Blood Pressure (BPX_J)*. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm
- National Center for Health Statistics (2020b). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Demographic Variables and Sample Weights (DEMO_J)*. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm
- National Center for Health Statistics (2020c). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies: Weight History (WHQ_J)*. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/WHQ_J.htm
- National Center for Health Statistics (2021). *Weekly Counts of Deaths by State and Select Causes, 2014–2019*. data.cdc.gov, dataset 3yf8-kanr. https://data.cdc.gov/d/3yf8-kanr (Export https://data.cdc.gov/api/v3/views/3yf8-kanr/export.csv and metadata https://data.cdc.gov/api/views/3yf8-kanr.json, consulted 27 December 2026; the classic export https://data.cdc.gov/api/views/3yf8-kanr/rows.csv?accessType=DOWNLOAD was found answering 410 Gone on 26 December 2026 and still did on 27 December.)
- pandas development team (2024). pandas.read_csv. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.read_csv.html
- pandas development team (2026). pandas.read_csv. *pandas 3.1.2 API reference* (consulted 27 December 2026), with the deprecation of `float_precision` in pandas 3.1.0. https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html
- SAS Institute (2021). *Record Layout of a SAS Version 5 or 6 Data Set in SAS Transport (Xport) Format* (technical paper). https://support.sas.com/content/dam/SAS/support/en/technical-papers/record-layout-of-a-sas-version-5-or-6-data-set-in-sas-transport-xport-format.pdf
- Shafranovich, Y. (2005). *Common Format and MIME Type for Comma-Separated Values (CSV) Files* (RFC 4180). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc4180
- Shvachko, K., Kuang, H., Radia, S., and Chansler, R. (2010). The Hadoop distributed file system. In *Proceedings of the 26th IEEE Symposium on Mass Storage Systems and Technologies (MSST)* (pp. 1–10). https://doi.org/10.1109/MSST.2010.5496972
- SQLite (n.d.-a). Built-in aggregate functions. https://sqlite.org/lang_aggfunc.html Accessed 27 December 2026.
- SQLite (n.d.-b). SQL language expressions. https://sqlite.org/lang_expr.html Accessed 27 December 2026.
- Wickham, H. (2011). The split-apply-combine strategy for data analysis. *Journal of Statistical Software*, 40(1), 1–29. https://doi.org/10.18637/jss.v040.i01
- Wilson, G., Bryan, J., Cranston, K., Kitzes, J., Nederbragt, L., and Teal, T. K. (2017). Good enough practices in scientific computing. *PLOS Computational Biology*, 13(6), e1005510. https://doi.org/10.1371/journal.pcbi.1005510
- Zaharia, M., Chowdhury, M., Das, T., Dave, A., Ma, J., McCauley, M., Franklin, M. J., Shenker, S., and Stoica, I. (2012). Resilient distributed datasets: A fault-tolerant abstraction for in-memory cluster computing. In *Proceedings of the 9th USENIX Symposium on Networked Systems Design and Implementation (NSDI '12)* (pp. 15–28). https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia
