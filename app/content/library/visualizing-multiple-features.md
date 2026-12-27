---
title: Visualizing Data with Multiple Features
summary: Displays of several variables at once and what each hides, on NHANES 2017-2018 adults and the wine data. Scatterplot matrices; overplotting, where 59.2% of 5,247 adults share an exact plotted position, and jitter, transparency and hexagonal bins, each with its blind spot; correlation heatmaps and four ways a coefficient misleads (a curve under r = 0.035, a pooled -0.194 that vanishes within each sex, skew, different rows per cell) and the many looks behind them; color, shape and small multiples; parallel coordinates. Worked problems derive the opacity of overlapping marks, build pairwise correlations that cannot coexist, and split the HDL and height covariance within and between the sexes.
tags: data science, data exploration, data visualization, scatterplot matrix, overplotting, hexbin, correlation, heatmap, small multiples, faceting, parallel coordinates, NHANES
parent: data-exploration
---

Each display or summary of several features hides something, and on 5,533 NHANES 2017 to 2018 adults the page computes what. A correlation heatmap shows where to look, not what holds: diastolic pressure and age have $r = 0.035$ (5,232 adults), yet a quadratic in age explains 13.7% of the variance, peaking at age 50; HDL cholesterol and height have $r = -0.194$ pooled but 0.006 within men and 0.035 within women, the between-sex part being 108% of the covariance; CRP and BMI correlate at 0.265 raw and 0.479 on logarithms. In a scatter plot of systolic pressure against age, 59.2% of 5,247 adults share an exact position; $k$ marks of opacity $\alpha$ reach $1 - (1 - \alpha)^k$, so no single $\alpha$ shows lone points and resolves dense regions, and hexagon counts depend on cell size (busiest cell 21 to 112 adults over three grids). Limits: one survey cycle, without sampling weights; the pairs were found by exploring this table, so they are leads, not confirmed findings.

Diastolic blood pressure and age have a correlation of 0.035 among 5,232 adults examined in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018. A table of correlations would list the pair as unrelated. A scatter plot shows that they are related: average diastolic pressure rises from 63.8 mm Hg at ages 18 and 19 to 77.7 mm Hg in the fifties and falls back to 67.4 mm Hg at 70 and over, a curve that a straight line, and therefore a correlation coefficient, cannot describe. A second pair, HDL cholesterol and height, has a correlation of $-0.194$, which suggests that taller people have less of this cholesterol. Within men, and within women, the correlation is close to zero. Both coefficients are computed correctly, and both mislead without a picture of the data and of the groups within it.

A **display of several features** puts more than one measurement of each observation on the page at once: two positions in a scatter plot, a grid of scatter plots, a grid of colored coefficients, or further measurements carried by color, shape, panels or extra axes. Relations between variables are found in these displays, and each of them also hides something: a coefficient hides the shape of a relation, a crowded scatter plot hides how many points lie where, and the remedies for those blind spots have blind spots of their own. Reading any of them well means pairing it with a second display chosen to show what the first one hides.

This page assumes the scatter plot and the correlation coefficient as [[tables-and-graphs-for-data|Tables and Graphs for Data]] introduces them on the same adults, the description of a scatter plot by direction, form and strength from [[introduction-to-regression|Introduction to Regression]], and the one-variable displays of [[visualizing-one-feature|Visualizing Data with One Feature]]. It is the collection's home of the scatterplot matrix, overplotting and its remedies, the correlation heatmap and its pitfalls, small multiples and parallel coordinates. The adults' table is the one [[exploratory-data-analysis|Performing Exploratory Data Analysis]] examines; its data facts follow the NHANES 2017–2018 file documentation (National Center for Health Statistics, 2020). The second dataset is the 178 wines of the wine data (Aeberhard and Forina, 1992), used throughout [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]] and the pages after it. Numbers not credited to a source or another page are computed by `tools/experiments/data-science/visualizing-multiple-features.py` in the site's repository, run on 27 December 2026 with Python 3.13.5, pandas 2.2.3, NumPy 2.2.5, SciPy 1.15.2, scikit-learn 1.6.1 and matplotlib 3.10.1.

## Pairs of numerical features: the scatterplot matrix

A table with $p$ numerical features has $p(p-1)/2$ pairs, and plotting each pair is the most direct way to find relations, curves, clusters and unusual points. A **scatterplot matrix** arranges the scatter plots of all pairs in a $p \times p$ grid: the panel in row $i$ and column $j$ plots feature $i$ against feature $j$, and the diagonal, where a feature would be plotted against itself, shows its distribution instead. Each pair appears twice, once on each side of the diagonal with the axes exchanged, so a common variant fills one triangle with scatter plots and the other with the correlation coefficients.

{{figure: splom.svg | A scatterplot matrix of five measurements for 1,500 of the 4,722 NHANES adults with all five recorded (a random sample, NumPy seed 645, to keep the file small). The diagonal shows each measurement's histogram; below it are the ten scatter plots; above it, the Pearson correlations computed on all 4,722 adults, in type sized by their absolute value. BMI and waist circumference lie almost on a line (r = 0.90); age has a loose positive relation to systolic pressure (0.48) and almost none to BMI (0.02).}}

Five features give ten distinct pairs, and the matrix shows them all at once. BMI and waist circumference fall in a tight band ($r = 0.904$ among the 4,722 adults with all five), so they carry nearly the same information, a redundancy that matters for regression ([[multiple-linear-regression|Multiple Linear Regression]] shows what strongly correlated inputs do to coefficients) and that [[principal-component-analysis|principal component analysis]] uses. Systolic pressure rises with age ($r = 0.485$), and so does its spread: its standard deviation grows from each age group to the next, from 9.8 mm Hg at ages 18 and 19 to 20.9 at 70 and over. A single coefficient says nothing about that change in spread. HDL cholesterol falls as waist circumference rises ($r = -0.331$). The diagonal shows that BMI, HDL and systolic pressure are skewed to the right (skewness 1.05, 1.24 and 1.00) and waist less so (0.48), and that the age histogram has a tall bar at its right end: 282 of the 4,722 are recorded as 80, because the survey records everyone 80 or older as 80 (National Center for Health Statistics, 2020, DEMO_J, variable RIDAGEYR).

The matrix scales badly. Ten features give 45 pairs and 100 panels, and twelve give 66 pairs. The strongest panel is not the most informative: BMI and waist circumference are two measures of body size, and in a larger matrix BMI against weight would relate a measure to one of its own inputs (BMI is weight divided by the square of height). In practice the matrix is used for a handful of features chosen for a question, and a correlation heatmap, described below, surveys many.

## Overplotting: marks that hide counts

A scatter plot draws one mark per observation, and when marks land on top of one another the plot no longer shows how many observations are where. This is **overplotting**. It has two sources, and the NHANES adults have both. One is sheer number: thousands of points in a small area. The other is discreteness: values recorded on a coarse grid land on exactly the same spots. Age is recorded in whole years, with everyone 80 or over recorded as 80, and each adult's systolic pressure is the mean of up to three readings (the first three of the file's reading columns), each of which the data-capture rules allow only in even numbers (National Center for Health Statistics, 2020, BPX_J, Data Processing and Editing; [[types-of-numerical-data|Types of Numerical Data]] counts the consequences). Among the 5,247 adults with a systolic pressure there are only 63 distinct ages and 237 distinct pressures, and 3,352 distinct (age, pressure) positions. 3,105 adults, 59.2%, share their exact position with at least one other adult; the most crowded position holds 8 adults aged 18 with a mean pressure of 111.33 mm Hg. An opaque plot draws those eight as one mark.

{{figure: overplotting.svg | Systolic pressure against age for 5,247 adults, three ways. Left: opaque points; the dense region from 100 to 140 mm Hg is a solid block, and the column at age 80 looks like any other. Middle: the same points moved a random fraction of a year left or right (jitter) and drawn at 12% opacity; density now shows as brightness, and the upward drift with age and the crowded column at 80 become visible. Right: hexagonal bins, each shaded by the number of adults in it, from 1 to 37.}}

### Jitter

Adding a small random displacement to a discrete variable separates points that share a value. For age in whole years, a displacement drawn uniformly between $-0.45$ and $0.45$ years (NumPy seed 645 in the figure) keeps every point within its own year, so no point is moved into a neighboring age. Jitter changes the data drawn, not the data analyzed, and the caption should say it was applied. What it still hides: it moves points only along the jittered axis and within a year, so it separates the eight adults at one position, but where a year's column is crowded (350 adults are recorded as 80) the moved marks can still overlap. The figure pairs jitter with transparency for that reason.

### Transparency

Drawing each point with opacity $\alpha$, a fraction between 0 and 1, makes overlapping points add up: a region where $k$ points overlap has opacity $1 - (1 - \alpha)^k$, which increases with $k$ (Worked problem 1 derives it). At $\alpha = 0.12$, one point has opacity 0.12, ten overlapping points 0.721, twenty 0.922 and thirty 0.978. What it still hides: between twenty and thirty overlaps the opacity moves only from 0.922 to 0.978, so transparency separates sparse from dense but not dense from very dense, and a value of $\alpha$ low enough to resolve the dense region makes a lone point nearly invisible. Worked problem 1 prices that trade on this plot.

### Hexagonal bins

For many points, the marks can be replaced by counts in a grid of cells, each shaded by its count: a two-dimensional histogram. Hexagonal cells tile the plane, as squares do, and are closer to circles: the distance from a cell's center to its boundary ranges over a factor of $2/\sqrt{3} = 1.155$ for a regular hexagon (apothem to corner) against $\sqrt{2} = 1.414$ for a square, so a hexagon treats the directions from its center more evenly. In the figure, drawn with matplotlib's `hexbin` at `gridsize=(31, 20)` over ages 17 to 81 and pressures 70 to 240 mm Hg, 628 hexagons are occupied, with between 1 and 37 adults each and a median of 6. The number of shapes drawn is the number of occupied cells, 628 here against 5,247 points, and it cannot grow past the number of cells however many points are added.

What binning hides is every individual point, and the counts it shows depend on a choice. On a coarser grid, `gridsize=(16, 10)`, the same adults occupy 210 hexagons, the busiest holding 112 and the median 12; on a finer one, `gridsize=(62, 40)`, they occupy 1,712, the busiest holding 21 and the median 2. The question "how crowded is the densest region" has a different answer on each grid, as the height of a histogram's tallest bar does with its bin width ([[visualizing-one-feature|Visualizing Data with One Feature]]). A second grid, or the transparent scatter beside the bins, is the check.

Points can also be shrunk, or the scatter replaced or supplemented by a line through conditional means, as in the line of mean pressure by year of age in [[tables-and-graphs-for-data|Tables and Graphs for Data]]; a line of means hides the spread around it, which for systolic pressure more than doubles between the youngest and oldest age groups (standard deviation 9.8 against 20.9 mm Hg among the 4,722 adults of the scatterplot matrix).

## Correlation heatmaps

A table with many numerical features can be surveyed through its **correlation matrix**, the $p \times p$ array of correlation coefficients between every pair, drawn as a **heatmap** in which each cell's color shows the coefficient. The Pearson coefficient $r$, which measures how closely a scatter plot follows a straight line, is defined and connected to the least-squares slope in [[simple-linear-regression|Simple Linear Regression]]; [[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]] proves its bounds and treats the rank coefficients.

{{figure: corr-heatmap.svg | Pearson correlations among twelve measurements of NHANES adults, each computed on the adults with both values (4,875 to 5,444 per pair). The color scale is diverging and symmetric, blue for positive and orange for negative, with zero dark. The rows and columns are ordered by hierarchical clustering on 1 − |r|, which places the body-size measurements (weight, BMI, waist) together at the bottom right and diastolic pressure, HbA1c, age and systolic pressure next to one another near the middle. Half of the 66 pairs have |r| below 0.1.}}

The heatmap of twelve NHANES measurements shows a block of three body-size measurements with correlations near 0.9 (BMI and waist 0.905, weight and waist 0.896, weight and BMI 0.894), age with systolic pressure (0.487) and systolic with diastolic pressure (0.453), height with weight (0.436), and HDL cholesterol negatively correlated with every size measurement (weight $-0.330$, waist $-0.329$). Half of the 66 pairs, 33, have $|r| < 0.1$.

Three design choices decide what the heatmap can show:

- **A diverging scale centered at zero.** Correlations run from $-1$ to $1$ with a meaningful midpoint, so the scale has a neutral color at zero and two hues of equal strength on either side, and spans $-1$ to $1$ symmetrically. A sequential scale over the same range gives $-0.3$ and $+0.3$ two shades of one hue, so the sign is not seen as a difference of kind. A scale fitted to the range of the data, here $-0.330$ to $0.905$, gives one end color to the most negative coefficient in the table, weight with HDL, whatever its size, and puts zero off-center. [[data-visualization-best-practices|Best Practices for Visualizing Data]] treats diverging and sequential scales and measures their lightness.
- **An order of rows and columns.** Alphabetical or file order scatters related variables. Ordering by a [[hierarchical-clustering|hierarchical clustering]] of the variables, with $1 - |r|$ as the distance between two variables (average linkage, SciPy 1.15.2), puts strongly correlated variables next to each other so that blocks become visible, as in the figure. The order depends on the linkage and the distance chosen, so a block is a lead to check in the coefficients, not a finding.
- **Printed values.** Systolic with diastolic pressure (0.453) and age with systolic pressure (0.487) differ by 0.034 on a scale that runs from $-1$ to $1$, under 2% of its color range. Printing the coefficient in each cell, as in the figure, gives the value once the color has shown where to look.

## Four ways a correlation misleads

A correlation heatmap is a summary of summaries: each cell reduces a scatter plot to one number, so the heatmap inherits every blind spot of the correlation coefficient. Four of them are present in the NHANES matrix, and the first three are drawn in the next figure. For each, the script computes what the coefficient hides, and a second display or number reveals it.

{{figure: corr-pitfalls.svg | Three pairs whose correlation misleads. Left: diastolic pressure against age (jittered); r = 0.04, but the fitted quadratic rises to a peak at age 50 and falls after it. Middle: HDL cholesterol against height, women (circles) and men (triangles); the pooled line slopes down (r = −0.19), while the lines within each sex are nearly flat (r = 0.04 for women, 0.01 for men): men are taller on average and have lower HDL on average. Right: C-reactive protein against BMI on a log scale; the Pearson correlation is 0.27 on the raw values and 0.48 on the logarithms.}}

**The relation is not a straight line.** Pearson's $r$ measures linear association only. Diastolic pressure and age have $r = 0.035$ among the 5,232 adults with a diastolic pressure (a reading of 0 counts as missing; [[cleaning-data|Cleaning Data]] explains why that rule needs a check). Their correlation is the 16th smallest in size of the 66 in the matrix. [[correlation-coefficients|Spearman's rank correlation]], which detects any monotonic association, is 0.040, no help, because the relation rises and then falls. The mean diastolic pressure is 63.8 mm Hg at ages 18 and 19 (250 adults), 68.0 in the twenties, 73.4 in the thirties, 77.1 in the forties, 77.7 in the fifties, 73.9 in the sixties and 67.4 at 70 and over. A least-squares quadratic in age explains 13.7% of the variance in diastolic pressure, against 0.1% for a straight line, and peaks at age 50.0. In the heatmap the pair is a dark cell like any unrelated pair; the scatter plot with a curve or a line of group means reveals it. What those can still hide: a quadratic is symmetric about its peak by construction, so the decade means, not the fitted curve, are the evidence for the shape.

**The relation is a difference between groups.** HDL cholesterol and height have $r = -0.194$ over 5,099 adults. Within men the correlation is 0.006 (2,456 men), and within women 0.035 (2,643 women). Among these 5,099 adults men are taller on average and their mean HDL is 48.2 mg/dL against 57.7 for women. Worked problem 3 splits the covariance exactly: the part between the sexes is 108% of the total, and the part within them is slightly positive. Coloring the points by sex, as in the figure, reveals the split at a glance. What the coloring can still hide is any grouping that is not drawn: it tests the one variable chosen for the color. The same arithmetic, a comparison that reverses or disappears within groups, is the subject of the section "When the groups differ in composition" in [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]].

**Skew and extreme values dominate.** C-reactive protein is heavily right-skewed (skewness 7.89 over the adults with a value; [[visualizing-one-feature|Visualizing Data with One Feature]] draws it). Its Pearson correlation with BMI is 0.265 on the raw values and 0.479 on the logarithms, over 5,063 adults. Ten adults move the raw coefficient: their CRP runs from 82.9 to 182.8 mg/L against a median of 1.94, and their BMI from 17.5 to 49.2, and without them the raw correlation is 0.307. **Spearman's rank correlation**, the Pearson correlation of the ranks of the two variables, is unchanged by any strictly increasing transformation of either variable, so it gives the same value on the raw and the log scale; for CRP and BMI it is 0.491. In the NHANES matrix, the six pairs where Spearman's and Pearson's coefficients differ most each involve CRP, HbA1c or cadmium, whose skewness over the adults with a value is 7.89, 3.19 and 5.30: CRP with waist (Pearson 0.241, Spearman 0.481), with BMI and with weight; HbA1c with age (0.320 and 0.491) and with systolic pressure; and cadmium with age. Computing both matrices and reading their difference finds the pairs that need a scatter plot.

The log scale has a blind spot of its own: values below a detection limit. The laboratory's lower limit for CRP is 0.15 mg/L, and results below it are filled with the limit divided by $\sqrt{2}$ (National Center for Health Statistics, 2020, HSCRP_J, Detection Limits), stored as 0.11. Twelve of the 5,063 adults have the filled value, a row of identical points at the bottom of the log-scale panel. Here they barely matter: with the fill set anywhere from 0.01 to 0.15 mg/L the log-scale correlation stays between 0.475 and 0.479, and without the twelve it is 0.477. Blood cadmium, with 357 filled values, is the case where the fill needs a closer look, which [[exploratory-data-analysis|Performing Exploratory Data Analysis]] carries.

**The numbers rest on different rows.** With missing values, each coefficient is usually computed on the rows where both variables are present, as pandas' `DataFrame.corr` does. In the NHANES matrix the pairs rest on between 4,875 and 5,444 adults, and only 4,674 have all twelve values. Coefficients computed on different subsets need not be consistent with one another, and the matrix can even fail to be a valid correlation matrix, which must have no negative eigenvalues, because every covariance matrix is positive semidefinite ([[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]], Theorem 1). Worked problem 2 builds a table where this happens. The check is the smallest eigenvalue, and the complete-case matrix beside the pairwise one: for the NHANES matrix both are valid, and no coefficient differs between them by more than 0.016. What the check cannot see is whether the missing rows differ from the observed ones, which neither matrix contains.

### Many looks at one matrix

A heatmap of twelve measurements makes 66 comparisons at once, and the pairs in "Four ways a correlation misleads" (diastolic pressure and age, HDL and height, CRP and BMI) are cells of it, found by exploring the table; how many other displays were looked at before they were chosen is not recorded. A pattern found that way is a lead, not a result: among many coefficients some will look striking by chance, and choosing the most striking for study is the selection problem that [[multiple-testing|Multiple Testing]] treats. Significance tests do not sort the cells either. With at least 4,875 adults behind each coefficient, any $|r|$ above 0.0281 passes the usual two-sided t-test for a correlation at the 5% level; 55 of the 66 coefficients pass, and 46 still pass with the Bonferroni correction for 66 tests ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]), each test treating the adults as independent observations (NHANES samples people in clusters, so these p-values are if anything too small). So the heatmap is read for size and pattern. The curve of diastolic pressure with age was found in one survey cycle, without its sampling weights; confirming it would need a sample not used to find it, such as another NHANES cycle with the same blood pressure variables, with the peak's position and an interval for it stated before looking.

## A third and fourth feature

A scatter plot uses the two positions of the page for two features. Further features have to be carried by other properties of the marks, by splitting the plot into panels, or by a different geometry altogether.

### Color, shape and size

**Color** (hue) is the usual channel for a categorical third feature, as sex is in the HDL panel above. With more than a handful of categories, colors become hard to tell apart and to match to a legend; [[data-visualization-best-practices|Best Practices for Visualizing Data]] discusses palettes and color-vision deficiency. For a numerical third feature, a **sequential** color scale running from dark to light encodes magnitude. **Shape** distinguishes a few categories and survives grayscale printing and color-vision deficiency; the HDL panel uses shape and color together for the same feature, which is redundant on purpose. **Size** encodes a numerical feature as the area of the mark, the "bubble chart"; large marks cover small ones, and how accurately readers judge areas against positions is part of the evidence in [[data-visualization-best-practices|Best Practices for Visualizing Data]].

These channels interact with overplotting. Opaque marks drawn later cover those drawn earlier, so on a crowded scatter plot the color seen is mostly the group drawn last. Drawing the groups in random order or splitting them into panels removes that bias. Transparency reduces it without removing it: by the compositing rule of Worked problem 1, a mark with $j$ marks drawn over it keeps the weight $\alpha(1 - \alpha)^j$ in the color seen, so the last mark drawn still weighs most.

### Small multiples

**Faceting**, or **small multiples**, draws one panel per value of a categorical feature, all with the same axes, so that the panels can be compared by eye. Groups are separated by position on the page rather than by color, so no two groups overplot each other and no legend has to be matched.

{{figure: small-multiples.svg | Mean systolic pressure by age group for men (triangles) and women (circles), one panel for each race and Hispanic origin group, all on the same axes. In every group men have the higher mean at ages 18 and 19; at 70 and over, women's mean is the higher one in all six, though by only 0.2 mm Hg among Mexican American adults. Between those ages men's and women's means cross at different ages in different panels, and more than once in the Non-Hispanic Black and Non-Hispanic Asian panels. Panels are labeled with their number of adults; cells in the smaller groups hold as few as 8 adults, so their means wobble.}}

The figure combines both channels: race and Hispanic origin as panels, sex as color and shape, and age on the horizontal axis. Over all adults, men's mean systolic pressure exceeds women's by 6.5 mm Hg at ages 18 and 19, 8.4 in the twenties and 9.5 in the thirties; the gap narrows to 2.7 in the forties, reverses in the fifties ($-1.6$) and sixties ($-1.2$), and at 70 and over women's mean is 7.0 mm Hg higher. The panels show how far that pooled pattern holds within each group. Men have the higher mean in all six panels from ages 18 to 39, and women in all six at 70 and over; in between, men are higher in 5 of the six panels in the forties, 3 in the fifties and 2 in the sixties. A single panel with twelve lines would hide where the groups agree and where they do not. The panels share their axes: with independently scaled axes, the same height in two panels would mean different pressures, and the eye would compare them anyway. Shared axes have a cost when groups differ greatly in range, and then the choice should be stated.

Small multiples hide their sample sizes unless they are printed. The panels for the smaller groups rest on few adults per cell: the 70-and-over men in the Other Hispanic panel number 23, and the smallest cell, the men aged 18 and 19 in that group, has 8, with a standard deviation of 11.0 mm Hg and so a standard error of 3.9 mm Hg for its mean. A wiggle of a few mm Hg in such a cell is within one or two standard errors. Printing $n$ in each panel title, as here, is a minimum; an interval on each mean would show the same thing directly.

## Many features: parallel coordinates

When there are more features than a scatterplot matrix can show, **parallel coordinates** draw one vertical axis per feature, side by side, and each observation as a line that crosses every axis at its value. A point with $p$ coordinates becomes a broken line with $p$ vertices, so any number of features fits on one page.

{{figure: parallel-coordinates.svg | Parallel coordinates for the 178 wines and their 13 chemical measurements, each standardized to mean 0 and standard deviation 1. Each thin line is one wine, colored by cultivar; the thick lines are the cultivar means. The axes are ordered by the difference between the means of cultivars 1 and 3, so that the measurements on which they differ most are at the two ends: cultivar 1 (solid) is high in flavanoids and proline, cultivar 3 (dash-dot) is low in flavanoids, hue and OD280/OD315 and high in color intensity and malic acid.}}

Parallel coordinates show which features separate groups and which observations are unusual on several features at once. For the wines, the largest gaps between cultivar means are in flavanoids (2.20 standard deviations between the most distant cultivars), OD280/OD315 (2.08), proline (1.89) and color intensity (1.86). Flavanoids and OD280/OD315 are among the measurements that correlate most with the first principal component of these data, and color intensity with the second ([[principal-component-analysis|Principal Component Analysis]]).

The lines between two adjacent axes also show the correlation of that pair, and a short derivation says how. Take two standardized measurements $x$ and $y$, each with mean 0 and standard deviation 1, and correlation $r$. A wine's line runs from $x_i$ on the left axis to $y_i$ on the right; halfway across, its height is $(x_i + y_i)/2$. The variance of that height over all wines is $\tfrac14(1 + 1 + 2r) = (1 + r)/2$, so the bundle of lines halfway between the axes has standard deviation $\sqrt{(1 + r)/2}$ times that on either axis. At $r = 1$ the lines keep their spread and run parallel; at $r = -1$ every line passes through one point, and the lines cross in an X; at $r = 0$ the bundle narrows to 0.707 of its width. The script checks the identity on every adjacent pair of the figure. In the figure's order all 12 adjacent pairs are positively correlated, from 0.137 to 0.787, so no X appears; the most negative pair of the 78, malic acid and hue ($r = -0.561$, a midway spread of 0.468), is not adjacent, and neither is any of the 30 negatively correlated pairs.

That is the display's main limit: only adjacent axes can be compared directly, 12 of the 78 pairs for 13 measurements, and the order is a choice, here made to separate cultivars 1 and 3. Features must also be rescaled to a common range, here by standardizing each to z-scores ([[standard-scores-chebyshevs-inequality-and-grouped-data|Standard Scores, Chebyshev's Inequality and Grouped Data]]), or the axis with the largest numbers dominates. And lines overplot as points do: the 178 wines are drawn at 20% opacity, with thick lines for the cultivar means. Interactive versions let a reader reorder the axes and highlight a range on one axis, which a static figure cannot.

## Two categorical features

Two categorical features are summarized by a contingency table of counts ([[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]]), and drawn as bars: grouped side by side, stacked one above the other, or stacked to 100% to compare proportions. A grouped chart puts every bar on the common baseline, so any two segments can be compared by length; a stacked chart puts only the bottom segment on the baseline (and, in a chart stacked to 100%, the top segment against the top edge), so the middle segments float, but each bar's total height is read directly. Which form to use depends on which comparison the reader should make most easily; [[data-visualization-best-practices|Best Practices for Visualizing Data]] gives the perception experiments behind that choice and draws the blood pressure categories of NHANES adults as stacked bars and in other forms.

## Choosing a display

The table pairs each display with what it hides and the check that reveals it, as computed above.

| Features | Display | Hides | Check |
|---|---|---|---|
| Two numerical | scatter plot | counts at shared positions (59.2% of 5,247 adults, systolic pressure against age) | jitter, transparency, hexagonal bins |
| Two numerical, many points | hexagonal bins | individual points; counts depend on cell size | a second grid size |
| A handful of numerical | scatterplot matrix | grows as $p^2$; the strongest panels can be redundant measures | choose features for a question |
| Many numerical | correlation heatmap | curves, groups, skew, different rows per cell | scatter plots of the pairs; Spearman beside Pearson; smallest eigenvalue |
| Numerical by a categorical | color and shape, or one panel per category | group drawn first; small cells | random drawing order or panels; $n$ in each panel |
| Many numerical, with groups | parallel coordinates | all but adjacent pairs | another axis order |

## Terms used on this page

- **Display of several features:** a chart that shows more than one measurement of each observation at once.
- **Scatterplot matrix:** the scatter plots of every pair of $p$ features in a $p \times p$ grid, with each feature's distribution on the diagonal.
- **Overplotting:** marks drawn on top of one another, so the plot no longer shows how many observations lie where.
- **Jitter; transparency (opacity $\alpha$):** a small random displacement that separates tied values; marks drawn partly see-through, so that $k$ overlapping marks reach opacity $1 - (1 - \alpha)^k$.
- **Hexagonal bins:** counts of points in a grid of hexagonal cells, each cell shaded by its count.
- **Correlation matrix; heatmap:** the $p \times p$ array of correlation coefficients between every pair of features; its drawing with each cell's color showing the coefficient.
- **Pearson's $r$; Spearman's rank correlation:** the coefficient of linear association; Pearson's coefficient computed on the ranks, unchanged by any strictly increasing transformation.
- **Pairwise-complete:** computing each coefficient on the rows where both of its variables are present.
- **Diverging and sequential scales:** a color scale with a neutral midpoint and two hues on either side; a scale running from dark to light for a magnitude.
- **Detection limit:** the lowest concentration an assay reliably detects; NHANES fills CRP results below it with the limit divided by $\sqrt{2}$.
- **Small multiples (faceting):** one panel per value of a categorical feature, all on the same axes.
- **Parallel coordinates:** one vertical axis per feature, with each observation drawn as a line crossing every axis at its value.

## Worked problems

The problems extend three claims of the page on its own data: the opacity formula, the warning that a pairwise correlation matrix can be invalid, and the split of the HDL and height correlation between the sexes. The script computes and asserts every number in them.

**Problem 1 (how transparent marks add up).** Derive the opacity $1 - (1 - \alpha)^k$ of $k$ overlapping marks, find how many marks at $\alpha = 0.12$ reach 95%, and choose $\alpha$ so that the busiest hexagon of the overplotting figure, 37 adults, would reach 90% if its points overlapped exactly.

*Solution.* Drawing a mark of opacity $\alpha$ over a region of opacity $o$ ("over" compositing) leaves the fraction $1 - \alpha$ of what still showed through, so the new opacity $o'$ satisfies $1 - o' = (1 - \alpha)(1 - o)$. Starting from an empty region, $o_0 = 0$, induction on $k$ gives $1 - o_k = (1 - \alpha)^k$. The script composites eight marks one at a time and matches the formula at each step.

At $\alpha = 0.12$, 95% opacity needs $(0.88)^k \le 0.05$, that is $k \ge \ln 0.05/\ln 0.88 = 23.4$, so 24 marks. The most crowded exact position of the unjittered plot, 8 adults aged 18 with the same mean pressure, reaches $1 - 0.88^8 = 64.0\%$.

To make 37 overlapping marks reach 90%, solve $(1 - \alpha)^{37} = 0.1$: $\alpha = 1 - 0.1^{1/37} = 0.0603$. At that setting one isolated mark has an opacity of 6%, nearly invisible, and the 6 adults of the median occupied hexagon reach only 31.2%. One opacity cannot both show isolated points and resolve counts from 6 to 37. Binning, whose shading can follow the count directly, does not face that trade, and pays instead with the dependence on cell size.

**Problem 2 (pairwise correlations that cannot coexist).** Build a small table with missing values whose pairwise-complete correlations do not form a valid correlation matrix, and check whether the twelve-variable NHANES matrix is valid.

*Solution.* Nine rows and three variables suffice. Observe $x$ and $y$ together only on rows 1 to 3, with values 1, 2, 3 for both; $y$ and $z$ only on rows 4 to 6, again 1, 2, 3 for both; and $x$ and $z$ only on rows 7 to 9, with $x = 1, 2, 3$ and $z = 3, 2, 1$. Each pairwise correlation uses its own three rows:

$$R = \begin{pmatrix} 1 & 1 & -1 \\ 1 & 1 & 1 \\ -1 & 1 & 1 \end{pmatrix}.$$

Its determinant is $1(1 - 1) - 1(1 + 1) + (-1)(1 + 1) = -4$, and its eigenvalues are 2, 2 and $-1$. With $\mathbf{a} = (1, -1, 1)$, $\mathbf{a}^{\mathsf T}R\mathbf{a} = 3 - 2(1) + 2(-1) - 2(1) = -3$. If $R$ were the correlation matrix of standardized variables $x$, $y$, $z$, this number would be the variance of $x - y + z$, and a variance cannot be negative. The statement "$x$ rises with $y$, $y$ rises with $z$, and $x$ falls as $z$ rises", each perfectly, is contradictory, yet each part is true on its own rows. A complete-case analysis would have no rows at all.

The NHANES matrix is valid. Its smallest eigenvalue is 0.0055, the same as that of the matrix computed on the 4,674 complete cases, and no entry of the two matrices differs by more than 0.016. The eigenvalue is small for a reason unrelated to missing values: its eigenvector is almost entirely height ($+0.309$), weight ($-0.705$) and BMI ($+0.638$), which carry 99.99% of its squared length. BMI is computed from weight and height, so the three nearly satisfy a linear relation over the observed range. A near-zero eigenvalue in a correlation matrix is how such a redundancy shows, and it is the same redundancy that makes regression coefficients unstable ([[multiple-linear-regression|Multiple Linear Regression]]).

**Problem 3 (how much of the HDL and height covariance lies between the sexes).** Split the covariance of height and HDL into a part within the sexes and a part between them, and compute both.

*Solution.* Write each deviation from the overall mean as a deviation from the group mean plus the group mean's deviation: $x_i - \bar{x} = (x_i - \bar{x}_g) + (\bar{x}_g - \bar{x})$, and the same for $y$. Multiply, sum over the members of group $g$, and divide by $n$. The cross terms vanish because deviations from a group's own mean sum to zero within the group. With $w_g$ the share of group $g$ and covariances computed with divisor $n$ (or $n_g$ within a group),

$$\operatorname{cov}(x, y) = \sum_g w_g \operatorname{cov}_g(x, y) + \sum_g w_g (\bar{x}_g - \bar{x})(\bar{y}_g - \bar{y}).$$

In words: the covariance is the average covariance inside the groups plus the covariance of the group means. For two groups, $\bar{x}_1 - \bar{x} = w_2(\bar{x}_1 - \bar{x}_2)$ and $\bar{x}_2 - \bar{x} = -w_1(\bar{x}_1 - \bar{x}_2)$, so the second sum collapses to $w_1 w_2 (\bar{x}_1 - \bar{x}_2)(\bar{y}_1 - \bar{y}_2)$.

For the 5,099 adults, the men's share is $w_1 = 0.4817$, men are 13.71 cm taller on average, and their mean HDL is 9.54 mg/dL lower. The between part is $0.4817 \times 0.5183 \times 13.71 \times (-9.54) = -32.66$ (cm × mg/dL). The within part is $+2.32$: the covariance within men is 0.61 and within women 3.92, both slightly positive. The total is $-30.34$, so the difference between the sexes accounts for 108% of it, and the within-sex relation pulls weakly the other way. The same identity is the bookkeeping behind every comparison that reverses or vanishes within groups, including the cases in [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]].

## What a display hides, and the second display that shows it

A coefficient, a crowd of opaque marks or a panel of means each summarizes something away, and what it loses is specific: a correlation of 0.035 between diastolic pressure and age sat over a curve that a quadratic fits with 13.7% of the variance explained, and hexagonal bins put from 21 to 112 adults in the busiest cell over three grid sizes. The check that reveals such a loss is a second display or number chosen for that loss, not added by habit, and most checks have a blind spot of their own. A pattern found by looking is a lead until a sample that did not suggest it confirms it.

[[data-visualization-best-practices|Best Practices for Visualizing Data]] takes the encodings used here, position, length, area and color, to the evidence on how accurately readers judge them. [[exploratory-data-analysis|Performing Exploratory Data Analysis]] puts these displays into a routine for the first look at a table, on the same adults. [[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]] proves the bounds of the coefficients and gives their tests, and [[multivariate-statistics|Multivariate Statistics]] collects the pages on covariance matrices and the distributions behind them.

## In Python

The block below uses only pandas 2.2.3, matplotlib 3.10.1 and SciPy 1.15.2, with `adults` the table described above and `wine_std` the standardized wine measurements with a `cultivar` column; it was run on 27 December 2026 and prints 3,105 and 8 for the shared positions, the four pairs where Spearman's and Pearson's coefficients differ most, the smallest eigenvalue 0.0055 and the within-sex correlations 0.006 and 0.035.

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

cols = ["age", "sbp", "bmi", "waist", "hdl"]
pd.plotting.scatter_matrix(adults[cols].dropna(), alpha=0.2, s=4, figsize=(8, 8))

P = adults.loc[:, ["age", "sbp"]].dropna()
pos = P.round(3).value_counts()
print(pos[pos > 1].sum(), pos.max())                 # adults sharing a position; the most at one
jit = np.random.default_rng(645).uniform(-0.45, 0.45, len(P))
fig, ax = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True)
ax[0].scatter(P.age + jit, P.sbp, s=6, alpha=0.12)   # jitter and transparency
ax[1].hexbin(P.age, P.sbp, gridsize=(31, 20), mincnt=1)

W = ["age", "sbp", "dbp", "height", "weight", "bmi", "waist", "hba1c", "chol", "hdl", "crp", "cadmium"]
r = adults[W].corr()                                 # Pearson, pairwise complete
rho = adults[W].corr(method="spearman")
ok = adults[W].notna().astype(int)
n = ok.T @ ok                                        # rows behind each coefficient
D = 1 - r.abs().to_numpy()
np.fill_diagonal(D, 0)
order = leaves_list(linkage(squareform(D, checks=False), "average"))
plt.figure()
plt.imshow(r.iloc[order, order], cmap="RdBu_r", vmin=-1, vmax=1)
upper = np.triu(np.ones(r.shape, dtype=bool), 1)
print((rho - r).where(upper).stack().abs().nlargest(4))  # pairs that need a scatter plot
print(np.linalg.eigvalsh(r.to_numpy()).min())        # below zero: not a valid correlation matrix

for sex, g in adults.groupby("sex"):
    print(sex, round(g.height.corr(g.hdl), 3))       # the correlation within each sex

plt.figure()
pd.plotting.parallel_coordinates(wine_std, "cultivar", alpha=0.2)
```

The figures on this page are drawn by `tools/figures/visualizing-multiple-features.py` from the script's output; the adults' table is built by `tools/experiments/data-science/exploredata.py`, and the wine data are scikit-learn's copy.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographics (DEMO_J), Blood Pressure (BPX_J), Body Measures (BMX_J), Glycohemoglobin (GHB_J), Total Cholesterol (TCHOL_J), HDL Cholesterol (HDL_J), High-Sensitivity C-Reactive Protein (HSCRP_J) and Lead, Cadmium, Total Mercury, Selenium and Manganese in Blood (PBCD_J) data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
