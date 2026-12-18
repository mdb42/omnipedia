---
title: Data Engineering
summary: The systems that store data and move it to analysts, at an introductory level. File formats (CSV, SAS transport, Parquet) and what each keeps of a table, with row and column layouts compared on a real file; schemas and checks; extract-transform-load against extract-load-transform, run through SQLite; databases, data warehouses with their star schemas, data lakes and lakehouses; distributed storage and computation from MapReduce and HDFS to Spark; and reproducibility by pinning inputs with cryptographic hashes, as this site's scripts do.
tags: data science, data engineering, ETL, ELT, data warehouse, data lake, lakehouse, Parquet, CSV, MapReduce, Hadoop, Spark, reproducibility, hashing
parent: data-wrangling
---

Data engineering builds and maintains the systems that collect, store, move and transform data for analysts. On the NCHS weekly death counts (a 2,441,167-byte CSV), zlib compression takes 375,208 bytes row by row and 237,857 column by column, 37% less, and the all-cause column alone 29,054; this measures layout, not Parquet itself. A CSV round trip loses categories and dates, and under pandas 2.2.3 changes 384 of 4,899 floats in their last bits (none under 3.1.1). ETL transforms before loading, ELT after; warehouses impose a schema on write, lakes on read. MapReduce and Spark pay off only far beyond laptop-sized data. Pinning inputs by SHA-256 makes any change visible: one changed count flips 130 of 256 digest bits, near the expected 128.

Every dataset in this topic arrived as a file from a public agency: a SAS transport file from the National Center for Health Statistics, a CSV from the Census Bureau, a CSV exported from a government data portal. Someone designed those files, chose their formats and columns, built the systems that produce them, and keeps those systems running. In an organization that analyzes its own data, the corresponding work is **data engineering**: building and maintaining the systems that collect data, store it, move it, transform it into usable tables, and give analysts access to it.

Analysts rarely build these systems, but they work inside them every day, and the systems shape what arrives: which columns exist, what types they have, how fresh they are, how far they can be trusted. This article introduces data engineering from an analyst's point of view. It starts with files, which every analyst handles, measures what different layouts do with a real file, and moves outward to pipelines, warehouses and lakes, and distributed computation. It ends with the practice that connects them all to reproducible analysis: knowing exactly which data an analysis used.

## Formats

### CSV

Comma-separated values are the common denominator of data exchange. RFC 4180, which documented the format in 2005, begins by noting that "while this format is very common, it has never been formally documented" (Shafranovich, 2005). Its rules are few: one record per line, fields separated by commas, an optional header line, and double quotes around fields that contain commas, quotes or line breaks. Even the header is optional, and the RFC adds a MIME parameter so that a sender can say whether one is present.

That simplicity is CSV's strength and its main weakness. A CSV file stores text, with no types, no units, no distinction between a missing value and an empty string, and no record of what the columns mean. Every reader must infer them. Writing the 5,533 examined NHANES adults to CSV and reading the file back with pandas shows what survives, here under pandas 2.2.3 and 3.1.1:

| Column | Type written | Type read back |
|---|---|---|
| person number, age | integer | integer |
| systolic, diastolic reading | float | float |
| sex | category | text (`object` in 2.2.3, `str` in 3.1.1) |
| a date column (added for the demonstration) | datetime | text (`object` in 2.2.3, `str` in 3.1.1) |
| reading present | Boolean | Boolean |
| diastolic ÷ systolic | float | float; 384 of 4,899 values changed in 2.2.3, none in 3.1.1 |

The category and the date come back as plain text, and the type information must be supplied again at every read. Less obviously, the ratio column may not come back exactly. pandas writes each float with enough digits to identify it, but the default parser of pandas 2.2 is not guaranteed to round-trip: under pandas 2.2.3, 384 of the 4,899 values come back different in the last binary digits (the largest difference is $8.3 \times 10^{-17}$), and passing `float_precision="round_trip"` to `read_csv` gives exact values (pandas development team, 2024). pandas 3.1 made all of its precision modes use the same converter and deprecated the argument (pandas development team, 2026); under pandas 3.1.1 the default round trip of this column is exact. The difference is negligible for analysis but enough to make two files that should be identical compare unequal, and it is one more reason to record the library version with a result. [[structuring-data|Structuring Data]] shows two more inference failures: a state code `01` read as the number 1, and a whole column read as text because of one letter.

### SAS transport

The NHANES files use the SAS transport (XPORT) format, defined for data sets of SAS Versions 5 and 6, with a record layout that SAS publishes (last updated in October 2021), and still used by agencies such as the National Center for Health Statistics to distribute data. Its records are 80 bytes long, variable names are at most eight characters, and "all floating-point numbers are stored using the IBM-style double", the representation of IBM mainframes, which readers must convert (SAS Institute, 2021). A self-describing binary format like this keeps more than CSV does (names, labels, numeric types) but less than a modern one: every number, including identifiers and codes, is a floating-point value, and the conversion can go wrong at the edges, as the zeros in [[cleaning-data|Cleaning Data]] show.

### Parquet and columnar storage

Most file formats store a table row by row: all of the first record, then all of the second. Analytical queries usually read a few columns of many rows, so a row layout forces them to read everything. A **columnar** format stores each column's values together. Melnik et al. (2010), describing Google's Dremel system, put the advantage in two parts: a column-striped layout "enables it to read less data from secondary storage and reduce CPU cost due to cheaper compression". Apache Parquet, a widely used open columnar file format, splits a table into row groups and stores within each a chunk per column, with the file's metadata (the schema, and the location of every chunk) written at the end so that a reader can "first read the file metadata to find all the column chunks they are interested in" (Apache Software Foundation, n.d.). Parquet files carry their schema, so types survive a round trip.

Both effects can be measured on the NCHS weekly death counts, a CSV of 2,441,167 bytes with 30 columns and 16,902 rows, using general-purpose zlib compression at its highest level:

{{figure: row-and-column-sizes.svg | The weekly death counts file, 2,441 kB as published. Compressed as one stream of rows it takes 375 kB; with each column's values compressed separately, 238 kB. A query that needs only the all-cause count reads one compressed column of 29 kB.}}

Compressed as it stands, row after row, the file takes 375,208 bytes. Compressing each column's values separately, exactly as they are written in the file, takes 237,857 bytes in total, 37% less, because a column holds similar values next to each other: the suppression flag column for all-cause deaths, which is empty in every row, compresses to 40 bytes. And a query that needs only the all-cause count reads that column alone, 29,054 bytes, less than 8% of the compressed file. Parquet adds encodings designed for columns, such as dictionaries for repeated values, which do better than a general compressor; the point here is only the effect of the layout. (The script for this article uses only the Python standard library for this measurement, so the figures are for zlib, not for Parquet itself.)

Row layouts remain the right choice where whole records are written and read one at a time, which is the work of the transactional databases below.

## Schemas and checks

A **schema** states what a table must look like: its columns, their types, and the rules their values obey. Databases enforce schemas when data are written; files like CSV do not, so analysts and pipelines check them when data are read. A schema written as code is a set of assertions:

| Rule (NHANES 2017–2018) | Violations |
|---|---|
| person number unique | 0 |
| sex is 1 or 2 | 0 |
| age between 0 and 80 | 0 |
| systolic readings even and between 60 and 260, or missing | 0 |
| diastolic below systolic in each reading pair | 0 |
| self-reported weight between 50 and 700 pounds, or missing | 113 |

The 113 violations are the refused and don't-know codes 7777 and 9999 of [[cleaning-data|Cleaning Data]]. A schema check does not decide what to do with them, but it guarantees they are noticed, every time the data are loaded, rather than once by an analyst who happened to look. Pipelines run such checks automatically and stop or quarantine data that fail.

## Pipelines: ETL and ELT

A **pipeline** moves data from where it is produced to where it is analyzed, on a schedule and without manual steps. The classic design is **extract, transform, load** (ETL): extract records from the operational systems, transform them in a separate staging area into clean, consistent tables, and load the result into an analytical database. Chaudhuri and Dayal (1997) describe the back end of a data warehouse as tools "for extracting, cleaning and loading data", including data cleaning, transformation, and the refreshing of the warehouse as sources change.

{{figure: etl-and-elt.svg | ETL transforms data in a staging area before loading it into the warehouse. ELT loads raw data first and transforms it inside the warehouse or lake, usually with SQL. The boxes are roles, not products.}}

**Extract, load, transform** (ELT) reverses the last two steps: raw data are loaded as they are, and transformed inside the analytical system, usually by SQL queries. ELT needs an analytical system cheap enough to hold the raw data and fast enough to do the transformation itself. It keeps the raw data available for transformations not yet thought of, at the cost of storing it.

ELT can be shown in miniature with Python's built-in SQLite database. Loading the weekly death counts as they are, 16,902 rows and 30 columns (with column names normalized: `All  Cause`, with its two spaces, becomes `all__cause`), and then transforming them with SQL, one query sums the 2019 weeks by jurisdiction, folds New York City into New York and drops the national total:

```sql
select case when jurisdiction_of_occurrence = 'New York City' then 'New York'
            else jurisdiction_of_occurrence end as name,
       sum(all__cause) as deaths
from weekly_raw
where mmwr_year = 2019 and jurisdiction_of_occurrence not in ('United States')
group by 1
order by 1
```

The 52 rows it returns agree exactly with the same aggregation in pandas in [[enriching-data|Enriching Data]]. The [[sql-aggregate-functions|Aggregate Functions]] and [[sql-queries-in-python|Queries in Python]] articles cover the SQL and the connection from Python.

## Where data live

### Databases

An operational, or transactional, database records an organization's activity as it happens: orders, payments, appointments. Chaudhuri and Dayal (1997) characterize this work, on-line transaction processing (OLTP), as "short, atomic, isolated transactions" that "require detailed, up-to-date data, and read or update a few (tens of) records accessed typically on their primary keys". Such databases are designed for consistency and fast updates, with tables normalized so that each fact is stored once ([[relational-databases|Relational Databases]]).

### Data warehouses

A **data warehouse** collects data from many operational systems into one database designed for analysis. Chaudhuri and Dayal (1997) quote Inmon's definition: a "subject-oriented, integrated, time-varying, non-volatile collection of data that is used primarily in organizational decision making", maintained separately from the operational databases because analytical queries, which scan and aggregate large parts of the data, have different requirements from transactions. Warehouses hold historical and consolidated data, often far larger than any one operational system.

Most warehouses organize their tables as a **star schema**: "a single fact table and a single table for each dimension" (Chaudhuri and Dayal, 1997). The fact table holds the measurements, one row per event, with keys pointing to the dimension tables, which describe the who, when and what. The weekly death counts reorganized this way have a fact table of 219,726 rows (jurisdiction, week, cause, deaths) and three small dimension tables: 54 jurisdictions, 313 weeks with their dates, and 13 causes (all causes, natural causes and the eleven specific causes with their ICD-10 codes). Attributes that describe a jurisdiction, such as its population or region, are stored once in its dimension table instead of on every row of the facts. Analysis then joins the facts to the dimensions it needs, which is exactly the joining of [[enriching-data|Enriching Data]] with the keys designed in advance.

### Data lakes and lakehouses

A warehouse requires data to fit its schema before loading ("schema-on-write"). That excludes data that do not fit tables, such as images, audio and free text, and data whose use is not yet known. A **data lake** stores files of any kind cheaply, in open formats, and imposes structure only when the data are read ("schema-on-read"). Armbrust, Ghodsi, Xin and Zaharia (2021) trace this history: first-generation platforms loaded data into warehouses with schema-on-write; second-generation platforms offloaded raw data into lakes, "low-cost storage systems with a file API that hold data in generic and usually open file formats, such as Apache Parquet and ORC", beginning with Hadoop's file system, and ETLed a subset onward into a warehouse for the most important reporting. They describe the result, two systems kept in step, as complex, prone to staleness and inconsistency, and costly.

Their proposal, the **lakehouse**, keeps the data in open columnar files in a lake and adds the features of a warehouse on top: transactions, schemas, indexing and fast SQL. It is worth knowing that all four authors are affiliated with Databricks, a company that sells a lakehouse platform (two also with universities), and that the paper is an argument for an architecture as well as a description of one. Commercial cloud platforms, including Databricks, Snowflake, Google BigQuery and Amazon Redshift, offer warehouses, lakes or both, and their feature sets change from year to year; an analyst mainly needs to know which kind of system holds the data and whether it is queried through SQL, files or both.

## Computing at scale

When data outgrow one machine, both storage and computation are spread over many.

**Distributed storage.** The Hadoop Distributed File System (HDFS) splits each file "into large blocks (typically 128 megabytes ...)" and stores each block on several machines, "typically three" (Shvachko, Kuang, Radia and Chansler, 2010). If a machine fails, every block it held still exists elsewhere, and capacity grows by adding machines. At the time of the paper, Yahoo's clusters had 25,000 servers storing 25 petabytes. A search engine faces the same problem with an index too large for one machine, and [[search-at-scale|Search at Scale]] shows how it partitions the index by document or by term and replicates each part.

**MapReduce.** Dean and Ghemawat (2004) described Google's programming model for computing over such data: the user writes a *map* function that turns each input record into intermediate key and value pairs and a *reduce* function that "merges all intermediate values associated with the same intermediate key"; the system handles partitioning, scheduling across thousands of machines, and recovery from failures. It is split-apply-combine at the scale of a data center, as Wickham (2011) notes in the other direction: "the map step corresponds to split and apply, and reduce corresponds to combine". The annual death count by jurisdiction is a small MapReduce:

```python
from collections import defaultdict

pairs = [(row.jurisdiction, row.deaths) for row in weekly_2019]   # map: 2,808 pairs
groups = defaultdict(list)
for key, value in pairs:                                          # shuffle: gather by key
    groups[key].append(value)
totals = {key: sum(values) for key, values in groups.items()}     # reduce: 54 totals
```

The 54 totals equal those of a pandas `groupby`. On a cluster the pairs would be produced on many machines and the shuffle would move each key's values to one machine to be reduced. [[index-construction|Index Construction]] shows the same model at work on a larger job, building an inverted index with MapReduce, and the second worked problem below shows how a combiner shrinks the shuffle.

**Spark.** MapReduce writes intermediate results to disk between steps, which is slow for computations that pass over the same data many times, such as iterative model fitting. Zaharia et al. (2012) introduced resilient distributed datasets, collections partitioned across a cluster and kept in memory, which recover from failures by recomputing lost partitions from the operations that produced them. Their system, Spark, ran some iterative applications up to 20 times faster than Hadoop. Spark is now usually used through its DataFrame and SQL interfaces, including PySpark from Python, which look much like pandas but run on a cluster.

For the datasets in this topic, which fit comfortably in a laptop's memory, none of this is needed; pandas on one machine is simpler and faster. The point at which distributed systems pay for their complexity is far beyond the size of most analyses.

## Reproducibility: knowing which data were used

An analysis is reproducible only if its inputs can be recovered exactly. Public data change: agencies correct files, add rows and regenerate exports. Wilson et al. (2017) put first among their practices "Save the raw data", and where a local copy is impractical, "record the exact procedure used to obtain the raw data, as well as any other pertinent information, such as an official version number or the date of download".

The scripts on this site go one step further. Every downloaded file is checked against a **cryptographic hash**, a SHA-256 digest of its bytes recorded in the script when it was written. The NHANES demographics file of 3,412,720 bytes, for instance, must hash to `c0b46e03...b7ee73ec`, and the blood pressure file of 1,466,000 bytes to `f98f1d9a...38fb3423`. If the agency replaces either file, the digest changes and the script stops with an error instead of producing different numbers silently. A good hash function makes any change visible: changing a single death count in the weekly table by one changes 130 of the 256 bits of its digest, about half, as expected of a hash with no relation between similar inputs (the first worked problem makes "about half" exact).

Some sources cannot be pinned as files. The data portal that serves the weekly death counts regenerates its CSV export on request, so the file's bytes can change even when the data do not. For such sources the scripts hash the parsed table instead: the five columns used, sorted and written in a fixed text form, a canonical representation whose digest (`10da050c...2dda270`) changes only if the data do. This distinction, between the bytes of a file and the content of a table, is the same one that ETL pipelines make when they decide whether a source has changed.

Recording the code, the inputs' digests and the versions of the libraries used is enough to rerun an analysis years later and get the same numbers, or to find out exactly why they differ.

## Worked problems

The numbers are computed and checked by the review block of `tools/experiments/data-science/data-engineering.py`, with the same results under pandas 2.2.3 and 3.1.1 except where the CSV round trip is stated to differ.

**Problem 1 (how many bits of a digest should change?).** Changing one death count by one changed 130 of the 256 bits of the table's digest. What number should be expected, and is 130 typical?

*Model.* A cryptographic hash is designed so that its output looks unrelated to its input: changing the input should flip each output bit with probability one half, independently of the others. Under that model the number $X$ of differing bits has the binomial distribution with $n = 256$ and $p = 1/2$, so its mean is $np = 128$ and its standard deviation $\sqrt{np(1-p)} = \sqrt{64} = 8$. The probability of 130 or more is $\sum_{k=130}^{256} \binom{256}{k} / 2^{256} = 0.426$, so 130 is an unremarkable value.

*Experiment.* Changing each of the first 30 counts of the canonical table by one, one at a time, gives 30 digests. The number of bits that differ from the original digest has median 129, interquartile range 121.5 to 134.75, and range 112 to 141. The binomial model puts its quartiles near $128 \pm 0.674 \times 8$, about 122.6 and 133.4, and these 30 values fit it. That is an observation of this experiment, not a proof about SHA-256; no proof that SHA-256 behaves like a random function exists, and its design aims at the property tested here.

**Problem 2 (a combiner shrinks the shuffle).** In the MapReduce sketch every one of the 2,808 weekly records was sent to the reducers as its own pair. Split the records among four map tasks of 13 weeks each and let each task add up its own records by jurisdiction before sending them. How many pairs are sent, and why is the answer still right?

*Result.* Each task holds 702 records covering all 54 jurisdictions, so it sends 54 partial sums, 216 pairs in all instead of 2,808, a thirteenfold reduction. The reducers add the partial sums and obtain the same 54 totals, which the script checks.

*Why it works.* Dean and Ghemawat (2004, §4.3) allow such a **combiner** when the reduce function is commutative and associative. Addition is both, so a total can be computed from partial totals grouped in any way and in any order. A mean is not: the mean of the four tasks' means weights each task equally, whatever its number of records. In this split each task holds 13 weeks of every jurisdiction, so the mean of means happens to be right; with tasks of 10, 13, 13 and 16 weeks it is not, and the national row's weekly mean comes out 190 deaths too high. This is the same problem as the mean of person means in [[introduction-to-data-wrangling|Introduction to Data Wrangling]]. The standard repair is to send pairs of a sum and a count, which do add, and to divide only at the end.

**Problem 3 (the bytes of a file against the content of a table).** Read the weekly CSV into pandas and write it back out. Does the file's digest survive? Does the canonical table's?

*Result.* The rewritten file has 2,717,713 bytes instead of 2,441,167, and its digest differs. The first changed line shows why: a count such as `38` in a column that also has blanks is read as a float and written back as `38.0`. Nothing in the data changed. Reading the rewritten file and building the canonical five-column table gives the same digest as before, `10da050c...2dda270`, the one pinned in the scripts. A file digest guards the exact bytes and fails on any re-export, while a table digest guards the content and survives a change of formatting. A pipeline that must notice only real changes in the data should compare the second.

## Open questions

- **How much smaller is the weekly table as Parquet than the zlib measurement suggests?** Writing the table with pyarrow under its dictionary and run-length encodings, with and without a general compressor, and reading back only the all-cause column, would measure the effect of Parquet's own encodings that this article left out.
- **How often does a regenerated export change bytes but not content?** Downloading the weekly file from the data portal at intervals and recording both the file digest and the table digest would measure how often the two disagree, which decides how a pipeline should detect new data from that source.
- **Where does a distributed engine start to pay off for a group-by like this one?** Timing the annual totals in pandas and in a cluster engine on copies of the table replicated to increasing sizes, on the same hardware, would locate the crossover for this operation.

## Where it leads

This article ends the Data Wrangling unit. The unit started from two files and one question in [[introduction-to-data-wrangling|Introduction to Data Wrangling]] and has followed the work from exploring to publishing. The next unit, Data Exploration, looks at prepared data before modeling it, starting with [[visualizing-one-feature|Visualizing Data with One Feature]], which works on 5,533 NHANES adults joined from public survey files in the way this unit describes. The relational side of storing and querying such tables is the subject of [[relational-databases|Relational Databases]].

## In Python

```python
import hashlib, sqlite3
import pandas as pd

# pin an input file
digest = hashlib.sha256(open("DEMO_J.xpt", "rb").read()).hexdigest()
assert digest == "c0b46e0345ea19404928656277c8b0d10b0cca348a9b2fe4fc3c67e8b7ee73ec"

# read CSV with explicit types; exact floats need float_precision="round_trip" in pandas 2.2
# (deprecated in pandas 3.1, whose default is exact here)
df = pd.read_csv("data.csv", dtype={"STATE": str})

# Parquet keeps types (needs the pyarrow or fastparquet package)
df.to_parquet("data.parquet")
df = pd.read_parquet("data.parquet", columns=["name", "deaths"])   # read only some columns

# load raw, transform in SQL (ELT)
con = sqlite3.connect("analysis.db")
raw.to_sql("weekly_raw", con, index=False, if_exists="replace")
annual = pd.read_sql_query("select ... group by 1", con)
```

The numbers in this article are computed by `tools/experiments/data-science/data-engineering.py` in the site's repository, which uses only pandas, NumPy and the Python standard library.

## References

- Apache Software Foundation (n.d.). File format. *Apache Parquet documentation*. https://parquet.apache.org/docs/file-format/
- Armbrust, M., Ghodsi, A., Xin, R., and Zaharia, M. (2021). Lakehouse: A new generation of open platforms that unify data warehousing and advanced analytics. In *Proceedings of the 11th Conference on Innovative Data Systems Research (CIDR '21)*. https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf
- Chaudhuri, S., and Dayal, U. (1997). An overview of data warehousing and OLAP technology. *ACM SIGMOD Record*, 26(1), 65–74. https://doi.org/10.1145/248603.248616
- Dean, J., and Ghemawat, S. (2004). MapReduce: Simplified data processing on large clusters. In *Proceedings of the 6th Symposium on Operating Systems Design and Implementation (OSDI '04)* (pp. 137–149). USENIX Association. https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/dean/dean.pdf
- Melnik, S., Gubarev, A., Long, J. J., Romer, G., Shivakumar, S., Tolton, M., and Vassilakis, T. (2010). Dremel: Interactive analysis of web-scale datasets. *Proceedings of the VLDB Endowment*, 3(1–2), 330–339. https://doi.org/10.14778/1920841.1920886
- pandas development team (2024). pandas.read_csv. *pandas 2.2 API reference*. https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.read_csv.html
- pandas development team (2026). pandas.read_csv. *pandas 3.1.1 API reference* (consulted 23 November 2026), with the deprecation of `float_precision` in pandas 3.1.0. https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html
- SAS Institute (2021). *Record Layout of a SAS Version 5 or 6 Data Set in SAS Transport (Xport) Format* (technical paper). https://support.sas.com/content/dam/SAS/support/en/technical-papers/record-layout-of-a-sas-version-5-or-6-data-set-in-sas-transport-xport-format.pdf
- Shafranovich, Y. (2005). *Common Format and MIME Type for Comma-Separated Values (CSV) Files* (RFC 4180). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc4180
- Shvachko, K., Kuang, H., Radia, S., and Chansler, R. (2010). The Hadoop distributed file system. In *Proceedings of the 26th IEEE Symposium on Mass Storage Systems and Technologies (MSST)* (pp. 1–10). https://doi.org/10.1109/MSST.2010.5496972
- Wickham, H. (2011). The split-apply-combine strategy for data analysis. *Journal of Statistical Software*, 40(1), 1–29. https://doi.org/10.18637/jss.v040.i01
- Wilson, G., Bryan, J., Cranston, K., Kitzes, J., Nederbragt, L., and Teal, T. K. (2017). Good enough practices in scientific computing. *PLOS Computational Biology*, 13(6), e1005510. https://doi.org/10.1371/journal.pcbi.1005510
- Zaharia, M., Chowdhury, M., Das, T., Dave, A., Ma, J., McCauley, M., Franklin, M. J., Shenker, S., and Stoica, I. (2012). Resilient distributed datasets: A fault-tolerant abstraction for in-memory cluster computing. In *Proceedings of the 9th USENIX Symposium on Networked Systems Design and Implementation (NSDI '12)* (pp. 15–28). https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia
