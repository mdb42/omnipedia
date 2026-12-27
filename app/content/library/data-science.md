---
title: Data Science
summary: A collection on the practice of data science, from its history, lifecycle and ethics through Python and its libraries to wrangling, cleaning and exploring real public data before any model is fitted.
tags: data science, Python, pandas, data wrangling, data visualization
type: topic
order: 4
---

Data science is the practice of answering questions with data: collecting it, getting it into a usable shape, looking at it, building models that describe or predict it, and checking whether those models deserve to be believed. Most of its methods are older than the name. Least squares dates from the early nineteenth century, and logistic regression and the perceptron were both in use by the 1960s. What changed is the scale of the data and the cheapness of computation, which turned a statistician's toolkit into an everyday engineering activity and added the software and database skills needed to apply it.

This collection covers the work around the model: what the field is and how a project runs, Python and its numerical libraries, the cleaning and restructuring of data, and the exploration of a dataset before anything is fitted to it. The subjects around it have collections of their own: [[databases|Databases]] for relational databases and SQL, [[statistics|Statistics]] for probability, inference and regression, [[machine-learning|Machine Learning]] for evaluating models and the main families of learning methods, and [[artificial-intelligence|Artificial Intelligence]] for the wider field those methods belong to.

## How these articles are written

Each article teaches one method from first principles, as a textbook chapter would, and derives the results a student needs, with every symbol defined. Examples use public data that anyone can obtain, such as the datasets shipped with scikit-learn or the UCI Machine Learning Repository, or synthetic data generated with a fixed random seed. Every number in an article is produced by a script in the site's repository (`tools/experiments/data-science/`), and the figures are drawn from the same scripts' output, so each example can be rerun and checked. Definitions and results are cited to standard textbooks, chiefly James, Witten, Hastie and Tibshirani, *An Introduction to Statistical Learning* (2nd ed., 2021), and to the original papers where a method has one.

Articles not yet written appear below as plain text.

## [[introduction-to-data-science|Introduction to Data Science]]

What the field is, where it came from and how a project runs, from the first question to a deployed model, along with the people who do the work and the obligations that come with handling data about people. These articles orient a reader to the rest of the collection and link into it rather than teaching methods. The history goes back to sources that can be checked: Graunt's bills of mortality, Snow's cholera table, whose printed rate for the rest of London does not follow from its own counts, Nightingale's army returns, Tukey's 1962 paper, Breiman's two cultures and Donoho's six divisions of the field. A seeded simulation shows a model that predicts an outcome while giving the wrong sign for the effect of an exposure. The careers article reports official Bureau of Labor Statistics figures with their dates. The lifecycle follows CRISP-DM through the site's own NHANES screening project, from 9,254 survey participants to a deployed test whose positive rate signals a change in the population. The ethics article recomputes how quickly ordinary fields make people unique, covers the Netflix de-anonymization, and derives why calibrated risk scores give unequal error rates when base rates differ.

- [[history-of-data-science|History of Data Science]]
- [[why-data-science|Why Data Science]]
- [[careers-in-data-science|Careers in Data Science]]
- [[data-science-lifecycle|The Data Science Lifecycle]]
- [[ethics-in-data-science|Ethics in Data Science]]

## [[python-for-data-science|Python for Data Science]]

Python is the common language of the field because of its libraries rather than its speed. This topic covers the language as analysis code uses it, the tools for installing and versioning its libraries, and the three packages almost every later article relies on: NumPy for arrays, pandas for tables and matplotlib for plots. The examples run on NHANES adults and concentrate on behavior that gives wrong answers without an error: three notebook cells that print 16.85, 2.25 or 126.36 depending on the order they are run in, a float that makes `round(2.675, 2)` equal 2.67, a default argument created once, respondent numbers whose squares wrap around in 32-bit integers to a sum a ninth of the true one, a sorted table on which `loc[0:2]` returns 1,022 rows, the same pandas code giving different results under pandas 2.2 and 3.1 because of copy-on-write, and a plot title that lands on the wrong panel. The matplotlib article takes one figure apart into its 144 objects.

- [[python-and-jupyter|Programming with Python and Jupyter]]
- [[python-data-types|Python Data Types]]
- [[python-functions|Python Functions]]
- [[python-packages-for-data-science|Python Packages and Environments]]
- [[numpy|The NumPy Package]]
- [[pandas|The pandas Package]]
- [[matplotlib|The matplotlib Package]]

## [[data-wrangling|Data Wrangling]]

Raw data are rarely ready for analysis. These articles cover wrangling: summarizing a table by groups, reshaping and retyping it, repairing codes and missing values, joining other sources, and the systems that store and move data. The examples are real public files with real problems: NHANES survey records whose refusal codes double a mean and whose stored zeros a file reader turns into tiny positive numbers, Census tables that store totals beside their parts, and weekly death counts with suppressed cells, joined to Census populations to give state death rates checked against the published national rate. Most failures shown raise no error, and each article pairs them with the check that caught them and what that check misses, including a table digest that held when the death file's export changed form in December 2026.

- [[introduction-to-data-wrangling|Introduction to Data Wrangling]]
- [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]]
- [[structuring-data|Structuring Data]]
- [[cleaning-data|Cleaning Data]]
- [[enriching-data|Enriching Data]]
- [[data-engineering|Data Engineering]]

## [[data-exploration|Data Exploration]]

Looking at data before modeling it. The topic covers plots for one feature and for several, the principles that make a chart honest and readable, the tools used to make them, a systematic routine for exploratory analysis, and the detection of outliers. The definitions of the individual graphs (histograms, box plots, the empirical distribution function) and the rules that keep them honest are in [[tables-and-graphs-for-data|Tables and Graphs for Data]]; this topic is about the workflow of exploring a dataset with many features. The running example is a table of 5,533 NHANES adults joined from ten public survey files, on which the articles work through kernel density bandwidths, log scales, overplotting and correlations that mislead, Cleveland and McGill's ranking of perceptual tasks, color scales measured for lightness and color-vision deficiency, the grammar of graphics, a six-step exploration that ends in a finding about blood cadmium and smoking, and outlier rules from z-scores, whose masking is shown and bounded, to Mahalanobis distance, isolation forests and the local outlier factor.

- [[visualizing-one-feature|Visualizing Data with One Feature]]
- [[visualizing-multiple-features|Visualizing Data with Multiple Features]]
- [[data-visualization-best-practices|Best Practices for Visualizing Data]]
- [[data-visualization-tools|Tools for Visualizing Data]]
- [[exploratory-data-analysis|Performing Exploratory Data Analysis]]
- [[detecting-outliers|Detecting Outliers]]

## References

- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
- Gelman, A., Hill, J., and Vehtari, A. (2020). *Regression and Other Stories*. Cambridge University Press.
