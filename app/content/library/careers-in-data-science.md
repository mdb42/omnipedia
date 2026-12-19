---
title: Careers in Data Science
summary: The jobs that make up data science and what each involves, as an orientation to the collection. Where the title "data scientist" came from; data engineers, analysts, data scientists, machine learning engineers and statisticians placed along the stages of a project, with the articles that teach each role's core skills; official U.S. Bureau of Labor Statistics figures for data scientists and related occupations (employment in 2025, median pay in May 2025, projections for 2025 to 2035), what such projections mean and why they change; and the skills that the sources agree on.
tags: data science, careers, data scientist, data engineer, data analyst, machine learning engineer, statistician, Bureau of Labor Statistics, Occupational Outlook Handbook
parent: introduction-to-data-science
---

Data science work divides into five overlapping roles along a project's stages: data engineers build pipelines and stores, analysts describe and chart, data scientists frame questions and fit and evaluate models, machine learning engineers deploy and monitor them, and statisticians design studies and methods. In the U.S. Bureau of Labor Statistics *Occupational Outlook Handbook* (2025–35 edition, read 23 November 2026), data scientists held 275,600 jobs in 2025, earned a median 120,230 dollars in May 2025, and are projected to grow 35% by 2035, with 24,800 openings a year, 61.5% from turnover. Across four editions the projected percentage stays at 34 to 36% while the base-year count rose 12 to 21% between editions. The sources agree on computing, data preparation, modeling, domain knowledge and communication.

When DJ Patil and Jeff Hammerbacher began, in 2008, to compare notes on the data teams they were building at LinkedIn and Facebook, they needed a name for the people they hired. "Business analyst" seemed too limiting. "Data analyst" was a contender, but "we felt that title might limit what people could do". "Research scientist" suggested work done in labs isolated from the products. "The term that seemed to fit best was data scientist: those who use both data and science to create something new" (Patil, 2011).

The title was chosen to be broad, and it has stayed broad. "Data scientist" names a specific job, and it is also used loosely for everyone who works with data, from the engineers who build the pipelines to the statisticians who design the studies. This article separates the main roles, places each along the stages of a project described in [[data-science-lifecycle|The Data Science Lifecycle]], points to the library's articles that teach the core of each, and reports what official labor statistics say about the occupations, with their dates. Titles and their boundaries vary from one employer to the next; the descriptions below are of kinds of work, not of any organization's job ladder.

## The roles

### Data engineers

A data engineer builds and runs the systems that collect data, store it, move it between systems and turn it into tables that others can use. The work includes pipelines that extract data from operational systems, transform it and load it into an analytical store, and the warehouses and lakes that hold it, all of which [[data-engineering|Data Engineering]] introduces from an analyst's point of view. Data engineering sits closest to software engineering and databases: [[relational-databases|Relational Databases]], the SQL articles from [[simple-sql-queries|Simple SQL Queries]] to [[sql-queries-in-python|Queries in Python]], and file formats and schemas are its daily material.

The work matters to everyone downstream because the data an analyst receives are shaped by decisions made upstream: which columns exist, what types they have, how fresh they are, and which values were silently converted along the way. The zero that a file reader turns into $5.4 \times 10^{-79}$ in [[cleaning-data|Cleaning Data]] is a small example.

### Data analysts

A data analyst summarizes, visualizes and interprets data to answer specific questions, usually for people who will make a decision with the answer. The emphasis is on description: what happened, how groups differ, how a quantity has changed. The core skills are those of this collection and the [[databases|Databases]] collection: SQL for retrieval, [[grouping-and-pivot-tables|groups and pivot tables]] for summaries, [[data-visualization-best-practices|honest charts]], and enough statistics to know when a difference is real ([[describing-data|Descriptive Statistics]], [[hypothesis-testing|Hypothesis Testing]]). Analysts who work mainly with financial and business performance data are often called business intelligence analysts, and work in dashboard and reporting tools as well as in code, which [[data-visualization-tools|Tools for Visualizing Data]] surveys.

### Data scientists

The data scientist, in the narrower sense of the title, covers the middle of a project: framing a question so that data can answer it, assembling and exploring the data, choosing and fitting models, judging them on held-out data, and explaining what they show. The Bureau of Labor Statistics (BLS) lists the duties of data scientists as determining "which data are available and useful for the project"; collecting, categorizing and analyzing data; creating, validating, testing and updating "algorithms and models"; using data visualization software to present findings; and making "business recommendations to stakeholders based on data analysis" (BLS, 2026a).

In Donoho's (2017) terms, a data scientist uses "tools and viewpoints from both of Leo Breiman's modeling cultures": generative models, such as the regressions of [[introduction-to-regression|Introduction to Regression]], whose parameters say something about how the data arose, and predictive models, such as [[random-forests|random forests]] and [[multilayer-perceptron|neural networks]], judged only by how well they predict. This collection's [[exploratory-data-analysis|Performing Exploratory Data Analysis]] and the methods of the Statistics and [[machine-learning|Machine Learning]] collections, through [[model-selection|Model Selection]], are the data scientist's core.

### Machine learning engineers

A machine learning engineer turns a model into software that runs reliably in production: serving predictions at the required speed and volume, retraining as data change, testing, and monitoring. The size of that work is easy to underestimate. Sculley et al. (2015), engineers at Google, observed that "only a tiny fraction of the code in many ML systems is actually devoted to learning or prediction"; the infrastructure around it is, in the caption of their figure, "vast and complex". They also found that while "developing and deploying ML systems is relatively fast and cheap", maintaining them over time "is difficult and expensive". The deployment and monitoring phases of [[data-science-lifecycle|The Data Science Lifecycle]] are this role's territory, along with the software practices of [[python-packages-for-data-science|Data Science Packages]] and [[python-functions|Python Functions]].

### Statisticians

Statisticians design studies and analyses, and derive and check the methods that the other roles apply. The BLS groups them with mathematicians, who "analyze data and apply computational techniques to solve problems" (BLS, 2026b). Their work is the subject of the Applied Statistics course pages on this site, from [[describing-data|Descriptive Statistics]] to [[analysis-of-variance|Analysis of Variance]], and the overlap with data science is large. Donoho (2017), reviewing presentations on data science, could not avoid noticing "that the underlying tools, examples, and ideas which are being taught as data science were all literally invented by someone trained in Ph.D. statistics, and in many cases the actual software being used was developed by someone with an MA or Ph.D. in statistics". How the two fields came to overlap is traced in [[history-of-data-science|A Historical Overview of Data Science]].

### How the roles divide a project

| Phase of a project | Data engineer | Data analyst | Data scientist | ML engineer | Statistician |
|---|---|---|---|---|---|
| Framing the question | | ● | ● | | ● |
| Collecting and storing data | ● | | | | ● (study design) |
| Preparing and exploring data | ● | ● | ● | | ● |
| Modeling | | | ● | ● | ● |
| Evaluating | | ● | ● | ● | ● |
| Deploying and monitoring | ● | | | ● | |
| Communicating results | | ● | ● | | ● |

The table is a sketch of where each role's center of gravity lies, not a rule. In a small organization one person covers most of the rows; in a large one, several people share each.

## What the labor statistics say

The standard public source on U.S. occupations is the BLS *Occupational Outlook Handbook*, which publishes for each occupation its employment, its median pay and a ten-year projection. It has a profile for data scientists. Data engineering and machine learning engineering do not have profiles of their own; the nearest are database administrators and architects, whose work is to "create or organize systems to store and secure data", and computer and information research scientists, whose profile mentions experiments "frequently using techniques from data science and machine learning" (BLS, 2026c, 2026d).

The figures below were read from the Handbook on 23 November 2026, from its 2025–35 edition; the pages were last modified on 27 August and 29 October 2026. They date, and they are replaced every year. The pay figures come from the Occupational Employment and Wage Statistics (OEWS) survey, whose May 2025 estimates were released on 15 May 2026 (BLS, 2026f); the employment counts and projections come from the Employment Projections program, whose new ten-year edition has appeared each year at the end of August (the 2023–33, 2024–34 and 2025–35 editions of the data scientists page are dated 29 August 2024, 28 August 2025 and 27 August 2026). Anyone using these numbers after the next releases should read the current pages rather than this table.

| Occupation (BLS) | Jobs, 2025 | Median annual pay, May 2025 | Projected change, 2025 to 2035 | Typical entry-level education |
|---|---|---|---|---|
| Data scientists | 275,600 | 120,230 dollars | +35% | Bachelor's degree |
| Statisticians | 31,300 | 105,650 dollars | +11% | Master's degree |
| Operations research analysts | 113,100 | 88,940 dollars | +12% | Bachelor's degree |
| Database administrators and architects | 144,500 | 126,760 dollars | +4% | Bachelor's degree |
| Computer and information research scientists | 38,600 | 140,300 dollars | +22% | Master's degree |

Sources: BLS (2026a, 2026b, 2026c, 2026d, 2026e), read 23 November 2026.

The education entry for statisticians is the one the BLS gives for mathematicians and statisticians together. For comparison, the median annual wage for all workers in May 2025 was 50,980 dollars (BLS, 2026a). The BLS describes the projected growth for data scientists as "much faster than the average for all occupations" and expects about 24,800 openings a year, on average, over the decade, many of them "expected to result from the need to replace workers who transfer to different occupations or exit the labor force" (BLS, 2026a). The largest employers of data scientists in 2025, by industry, were publishing, broadcasting and content providers (12%), insurance carriers and related activities (10%), computer systems design (10%), and management of companies and enterprises (10%).

### Reading these numbers

Three cautions apply to figures like these.

- **A median is a midpoint, not a typical offer.** "The median wage is the wage at which half the workers in an occupation earned more than that amount and half earned less" (BLS, 2026a). It mixes beginners with senior staff and every region of the country.
- **A projection is a model's output for a stated period.** These figures are for 2025 to 2035, and each page carries the date it was last modified. A growth figure quoted without its period, or copied from an earlier edition, cannot be compared with them. Worked problem 2 sets four editions side by side.
- **The categories are not the job titles in advertisements.** An employer's "data engineer" may be counted under database architects, software developers or data scientists, depending on how the job is classified. Employment counts for the narrower titles cannot be read off these tables. Studies that measure work in other ways inherit the same classification: [[the-anthropic-economic-index|The Anthropic Economic Index]] maps AI-assistant conversations onto the Department of Labor's O\*NET tasks, and reports its results for occupational groups such as Computer and Mathematical, the group that includes data scientists, rather than for advertised titles.

The figures describe the United States. Other countries publish comparable statistics under their own occupational classifications.

## Skills the sources agree on

Lists of data science skills are easy to find and hard to verify. Three sources used elsewhere in this collection agree on a short core.

- **Computing with data.** Donoho's (2017) "greater data science" includes computing as one of six divisions, and expects a data scientist to "know and use several languages for data analysis and data processing". In this collection that means [[python-and-jupyter|Python]] with [[numpy|NumPy]] and [[pandas|pandas]], and SQL.
- **Exploration, preparation and visualization.** Donoho notes that "some say that 80% of the effort devoted to data science is expended" on getting to know messy data and making it ready, and puts exploration and presentation beside modeling. The [[introduction-to-data-wrangling|Data Wrangling]] and [[visualizing-one-feature|Data Exploration]] topics cover this work.
- **Modeling with a sense of its limits.** Both of Breiman's cultures, with the evaluation habits of [[training-validation-and-test-sets|Training, Validation, and Test Sets]] and [[cross-validation|Cross-Validation]].
- **Knowledge of the domain.** Hernán, Hsu and Healy (2019) argue that causal questions, the ones decision makers usually care about, require "domain expert knowledge" as well as data and algorithms, and [[why-data-science|Why Data Science]] shows a simulated case where a good predictor gives the wrong answer to such a question.
- **Communication.** Patil's (2011) list of the traits he looked for when hiring adds "curiosity" and "storytelling", "the ability to use data to tell a story and to be able to communicate it effectively", to technical expertise.

Every role uses all of these to some degree. What separates them is the proportion: an engineer spends more time on the first, an analyst on the second and the last, a data scientist on the third, and a statistician on the third and fourth together.

## Worked problems

The figures are the BLS figures quoted above, with the earlier editions of the data scientists page read from the Internet Archive's copies and the OEWS estimates read through the BLS public data API. The script `tools/experiments/data-science/careers-in-data-science.py` holds them with their sources and checks every number below.

**Problem 1 (what the 2025–35 projection says per year).** The Handbook projects employment of data scientists to grow from 275,600 by 95,400, and expects about 24,800 openings a year. Turn these into a yearly growth rate, and say how much of the openings comes from growth.

*Growth.* Employment in 2035 would be $275{,}600 + 95{,}400 = 371{,}000$, an increase of 34.6% (the page rounds it to 35%). Growth compounded over ten years at a yearly rate $g$ satisfies $(1 + g)^{10} = 371{,}000/275{,}600$, so $g = 3.02\%$ a year. A yearly figure is the one to compare with other periods, because the ten-year figure compounds it.

*Openings.* Growth adds on average $95{,}400/10 = 9{,}540$ jobs a year. The remaining $24{,}800 - 9{,}540 = 15{,}260$ openings a year, 61.5% of the total, come from people leaving the occupation, which is the BLS's statement that many openings "result from the need to replace workers who transfer to different occupations or exit the labor force" put in numbers. Even a fast-growing occupation has more openings from turnover than from growth.

**Problem 2 (four editions of one projection).** The data scientists page has given a new projection every year. Set four editions side by side (BLS, 2024, 2025, 2026a) and say what the comparison shows.

| Edition | Base-year jobs | Projected change | Openings a year |
|---|---|---|---|
| 2022–32 | 168,900 (2022) | +59,400 (35%) | 17,700 |
| 2023–33 | 202,900 (2023) | +73,100 (36%) | 20,800 |
| 2024–34 | 245,900 (2024) | +82,500 (34%) | 23,400 |
| 2025–35 | 275,600 (2025) | +95,400 (35%) | 24,800 |

*Reading the table.* The projected percentage barely moves, from 34% to 36%. The base it applies to moves a great deal: each edition's estimate of current employment is 20.1%, 21.2% and 12.1% above the previous one. The 2022–32 edition projected 228,300 jobs in 2032. Compounding its projected growth over three years gives about 184,900 for 2025; the 2025 estimate is 275,600, 1.49 times as many, and already above the level that edition expected for 2032.

*What it does and does not show.* The comparison shows that the percentage is the stable part of these projections and the level is not, so a level copied from one edition says little about another. It does not show that the earlier projection was wrong by 49%: each edition's base-year estimate also reflects that year's survey and classification, and the change between editions mixes real growth with revisions of method. Separating the two needs the projections program's own evaluation, which is an open question below.

**Problem 3 (two counts and the shape of the pay distribution).** The OEWS survey estimates 262,440 data scientists in May 2025, against the Handbook's 275,600 jobs in 2025, and gives the annual wage percentiles 67,240 (10th), 85,660 (25th), 120,230 (median), 158,880 (75th) and 199,130 dollars (90th), with a mean of 126,800 (BLS, 2026f). Explain the difference between the counts, and describe the distribution of pay.

*The counts.* The gap is 13,160 jobs, 4.8% of the Handbook's figure. The two programs count different things. OEWS surveys establishments and "does not include the self-employed, owners and partners in unincorporated firms, household workers, or unpaid family workers" (BLS, 2026g). The Employment Projections matrix behind the Handbook adds self-employed workers, whose numbers "are based on Current Population Survey (CPS) data for equivalent occupations" (BLS, 2026h). The two programs also differ in method, so the gap cannot be read as the number of self-employed data scientists; it shows that a count must be quoted with the program that produced it.

*The pay.* The mean exceeds the median by 6,570 dollars, the usual sign of a distribution with a longer upper tail. The quartiles agree: the 75th percentile is 38,650 dollars above the median and the 25th percentile 34,570 below. Bowley's quartile skewness, $(Q_3 + Q_1 - 2M)/(Q_3 - Q_1) = (158{,}880 + 85{,}660 - 240{,}460)/73{,}220 = 0.056$, is positive and small. The 90th percentile is 2.96 times the 10th. The median for data scientists is 2.36 times the median for all occupations (50,980 dollars). [[describing-data|Descriptive Statistics]] defines the mean, the median and the quartiles.

## Open questions

- **How accurate have the projections for this occupation been?** The Employment Projections program publishes evaluations that compare past projections with later employment. Applying the same comparison to data scientists, once a projection period has ended, and separating the revisions of base-year method from real growth, would settle how far a ten-year figure can be trusted.
- **How do the job titles in advertisements map onto the BLS categories?** Classifying a sample of postings titled data engineer, machine learning engineer and data scientist by the Standard Occupational Classification codes that the BLS would assign them would show how the Handbook's categories split the titles described in this article.
- **What is the pay of the roles the Handbook does not profile?** OEWS publishes wages for detailed occupations such as database architects and software developers. A comparison of their percentiles with those of data scientists, in the same release, would place the roles of this article on one scale, with the caveat about titles above.

## Where it leads

The roles above divide the stages of a project, and [[data-science-lifecycle|The Data Science Lifecycle]] describes those stages in order, from the question to a deployed result, on one of this site's projects. The same work also carries obligations to the people the data describe, which no list of technical skills includes; [[ethics-in-data-science|Ethics in Data Science]] covers them.

## References

- Bureau of Labor Statistics, U.S. Department of Labor (2026a). Data scientists. *Occupational Outlook Handbook*. Last modified August 27, 2026. https://www.bls.gov/ooh/math/data-scientists.htm (visited November 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2026b). Mathematicians and statisticians. *Occupational Outlook Handbook*. Last modified October 29, 2026. https://www.bls.gov/ooh/math/mathematicians-and-statisticians.htm (visited November 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2026c). Database administrators and architects. *Occupational Outlook Handbook*. Last modified August 27, 2026. https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm (visited November 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2026d). Computer and information research scientists. *Occupational Outlook Handbook*. Last modified August 27, 2026. https://www.bls.gov/ooh/computer-and-information-technology/computer-and-information-research-scientists.htm (visited November 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2026e). Operations research analysts. *Occupational Outlook Handbook*. Last modified October 29, 2026. https://www.bls.gov/ooh/math/operations-research-analysts.htm (visited November 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2026f). *Occupational Employment and Wages, May 2025*: 15-2051 Data scientists and 00-0000 All occupations, national estimates (released May 15, 2026). Read through the BLS Public Data API, series OEUN000000000000015205101 to OEUN000000000000015205115. https://www.bls.gov/oes/ (visited November 23, 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2026g). OEWS employment. https://www.bls.gov/oes/oes_emp.htm (visited November 23, 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2026h). Employment Projections data overview. Last modified August 27, 2026. https://www.bls.gov/emp/documentation/data-overview.htm (visited November 23, 2026)
- Bureau of Labor Statistics, U.S. Department of Labor (2024, 2025). Data scientists. *Occupational Outlook Handbook*, 2022–32, 2023–33 and 2024–34 editions (last modified April 17, 2024, August 29, 2024 and August 28, 2025), read from the Internet Archive's copies of https://www.bls.gov/ooh/math/data-scientists.htm (snapshots of May 31, 2024, January 14, 2025 and November 28, 2025).
- Donoho, D. (2017). 50 years of data science. *Journal of Computational and Graphical Statistics*, 26(4), 745–766. https://doi.org/10.1080/10618600.2017.1384734 (Quotations checked against the author's 2015 version of the paper, the text of his Tukey Centennial lecture; the published version could not be opened for this check.)
- Hernán, M. A., Hsu, J., and Healy, B. (2019). A second chance to get causal inference right: A classification of data science tasks. *CHANCE*, 32(1), 42–49. https://doi.org/10.1080/09332480.2019.1579578
- Patil, D. J. (2011). *Building Data Science Teams*. O'Reilly Media.
- Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., Chaudhary, V., Young, M., Crespo, J.-F., and Dennison, D. (2015). Hidden technical debt in machine learning systems. In *Advances in Neural Information Processing Systems 28* (NeurIPS 2015) (pp. 2503–2511).
