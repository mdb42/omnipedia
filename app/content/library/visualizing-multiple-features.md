---
title: Visualizing Data with Multiple Features
summary: Plots for several variables at once, on NHANES 2017-2018 adults and the wine data. Scatterplot matrices; overplotting, where 59% of 5,247 adults share an exact plotted position with someone else, and its remedies of jitter, transparency and hexagonal binning; correlation heatmaps and four ways they mislead, among them a correlation of 0.04 hiding a clear curve and a correlation of -0.19 that vanishes within each sex; color and shape for a third variable, small multiples, and parallel coordinates. Worked problems derive the opacity of overlapping marks, build a table whose pairwise correlations cannot all hold at once, and split the HDL and height covariance into its parts within and between the sexes.
tags: data science, data exploration, data visualization, scatterplot matrix, overplotting, hexbin, correlation, heatmap, small multiples, faceting, parallel coordinates, NHANES
parent: data-exploration
---

A correlation heatmap of NHANES 2017 to 2018 measurements shows where to look, not what holds. Diastolic pressure and age have $r = 0.04$ among 5,232 adults, yet a quadratic in age explains 13.7% of the variance and peaks at age 50. HDL and height have $r = -0.19$ pooled but near zero within each sex: the between-sex part is 108% of the covariance. CRP correlates with BMI at 0.27 raw and 0.48 on logarithms. Pairwise-complete coefficients can even form an invalid correlation matrix (built here; the NHANES one is valid). In scatter plots, 59.2% of 5,247 adults share an exact (age, pressure) position; $k$ overlapping marks reach opacity $1 - (1 - \alpha)^k$, so no single $\alpha$ shows lone points and resolves dense regions, and binning takes over.

Diastolic blood pressure and age have a correlation of 0.04 among 5,232 NHANES adults, as close to zero as any pair of measurements in the survey. A table of correlations would list the pair as unrelated. A scatter plot shows that they are strongly related: average diastolic pressure rises from 64 mm Hg in adults under 20 to 78 mm Hg in their fifties and falls back to 67 mm Hg after 70, a curve that a straight line, and therefore a correlation coefficient, cannot describe. A second pair, HDL cholesterol and height, has a correlation of $-0.19$, which suggests that taller people have less of the "good" cholesterol. Within men, and within women, the correlation is close to zero. Both numbers are correct, and both are misleading without a picture of the data and of the groups within it.

This article covers the displays that put several features on one page: scatter plots and the scatterplot matrix, the problem of too many points, correlation heatmaps and their pitfalls, color, shape and panels for third and fourth variables, and parallel coordinates for many variables at once. The data are adults from the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018, joined from several survey files ([[exploratory-data-analysis|Performing Exploratory Data Analysis]] describes the table), and the 178 wines of the wine data used throughout the [[introduction-to-unsupervised-learning|Unsupervised Learning]] articles. The individual scatter plot and how to describe one by its direction, form and strength are covered in [[tables-and-graphs-for-data|Tables and Graphs for Data]] and [[introduction-to-regression|Introduction to Regression]]; summaries by group in tables are in [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]].

## Pairs of numerical features: the scatterplot matrix

A table with $p$ numerical features has $p(p-1)/2$ pairs, and looking at each pair is the most direct way to find relationships, curves, clusters and unusual points. A **scatterplot matrix** arranges the scatter plots of all pairs in a $p \times p$ grid: the panel in row $i$ and column $j$ plots feature $i$ against feature $j$, and the diagonal, where a feature would be plotted against itself, shows its distribution instead. The display was popularized in the 1980s (Chambers, Cleveland, Kleiner and Tukey, 1983; Carr, Littlefield, Nicholson and Littlefield, 1987). Each pair appears twice, once above and once below the diagonal with the axes exchanged, so a common variant fills one triangle with scatter plots and the other with the correlation coefficients.

{{figure: splom.svg | A scatterplot matrix of five measurements for 1,500 of the 4,722 NHANES adults with all five recorded (a random sample, seed 645, to keep the file small). The diagonal shows each measurement's histogram; below it are the ten scatter plots; above it, the Pearson correlations computed on all 4,722 adults, in type sized by their absolute value. BMI and waist circumference lie almost on a line (r = 0.90); age has a loose positive relation to systolic pressure (0.48) and almost none to BMI (0.02).}}

Five features give ten distinct pairs, and the matrix shows them all at once. Some patterns jump out. BMI and waist circumference fall in a tight band ($r = 0.904$), so they carry nearly the same information, a redundancy that matters for regression ([[multiple-linear-regression|Multiple Linear Regression]] shows what strongly correlated inputs do to coefficients) and that [[principal-component-analysis|principal component analysis]] exploits. Systolic pressure rises with age ($r = 0.485$), with a spread that also grows with age. HDL cholesterol falls as waist circumference rises ($r = -0.331$). The diagonal shows that BMI, waist and HDL are skewed to the right, and that the age histogram has a tall bar at its right end: everyone 80 or older is recorded as 80.

The matrix scales badly. Ten features give 45 pairs and 100 panels, each too small to read, and the eye is drawn to the strongest relations, which are usually the least interesting (BMI and weight are related by definition). In practice the matrix is used for a handful of features chosen for a question, and a correlation heatmap, described below, is used to survey many.

## Too many points

### Overplotting

A scatter plot draws one mark per observation, and when marks land on top of one another the plot no longer shows how many observations are where. This is **overplotting**. It has two sources, and NHANES has both. One is sheer number: thousands of points in a small area. The other is discreteness: values recorded on a coarse grid land on exactly the same spots. Ages are recorded in whole years, with everyone 80 or over recorded as 80, and systolic pressures are means of up to three readings recorded in even numbers ([[types-of-numerical-data|Types of Numerical Data]]). Among the 5,247 adults with a systolic pressure, there are only 63 distinct ages and 237 distinct pressures, and only 3,352 distinct (age, pressure) positions. 3,105 adults, 59.2%, share their exact position with at least one other adult; the most crowded position holds 8 adults aged 18 with a mean pressure of 111.33 mm Hg.

{{figure: overplotting.svg | Systolic pressure against age for 5,247 adults, three ways. Left: opaque points; the dense region from 100 to 140 mm Hg is a solid block, and the column at age 80 looks like any other. Middle: the same points moved a random fraction of a year left or right (jitter) and drawn at 12% opacity; density now shows as brightness, and the upward drift with age and the crowded column at 80 become visible. Right: hexagonal bins, each shaded by the number of adults in it, from 1 to 37.}}

### Remedies

- **Jitter.** Adding a small random displacement to a discrete variable separates points that share a value. For age in whole years, a displacement uniform between $-0.45$ and $0.45$ years keeps every point within its own year. Jitter changes the data drawn, not the data analyzed, and should be stated in the caption.
- **Transparency.** Drawing each point with opacity $\alpha$, a fraction between 0 and 1, makes overlapping points add up: a region where $k$ points overlap has an opacity of $1 - (1 - \alpha)^k$, which increases with $k$. At $\alpha = 0.12$, one point is faint, ten overlapping points reach 72% opacity and twenty reach 92%. Beyond about 20 or 30 overlaps the region saturates, so transparency distinguishes sparse from dense but not dense from very dense; the right $\alpha$ depends on the number of points. Worked problem 1 derives the formula and prices the choice of $\alpha$.
- **Binning.** For very large data, the points can be replaced by counts in a grid of cells, shaded by count, which is a two-dimensional histogram. Hexagonal cells are a common choice: they tile the plane like squares but are closer to circles, so that the distance from a cell's center to its edge varies less with direction. In the figure, 628 hexagons are occupied, with between 1 and 37 adults each and a median of 6. Binning makes the plot's size independent of the number of points, which is why it is the usual choice for millions of observations, at the cost of hiding individual points and requiring a choice of cell size.
- **Smaller marks, or a summary.** Points can be shrunk, or the scatter replaced or supplemented by a line through conditional means or a smoother, as in the line of mean pressure by year of age in [[tables-and-graphs-for-data|Tables and Graphs for Data]].

## Correlation heatmaps

A table with many numerical features can be surveyed through its **correlation matrix**, the $p \times p$ array of correlation coefficients between every pair, drawn as a **heatmap** in which each cell's color shows the coefficient. The Pearson coefficient $r$, which measures how closely a scatter plot follows a straight line, is defined and connected to the least-squares slope in [[simple-linear-regression|Simple Linear Regression]].

{{figure: corr-heatmap.svg | Pearson correlations among twelve measurements of NHANES adults, each computed on the adults with both values (4,875 to 5,444 per pair). The color scale is diverging and symmetric, blue for positive and orange for negative, with zero dark. The rows and columns are ordered by hierarchical clustering on 1 − |r|, which places the body-size measurements (weight, BMI, waist) together at the bottom right and the blood pressure and age block near the middle. Half of the 66 pairs have |r| below 0.1.}}

The heatmap of twelve NHANES measurements shows a block of three body-size measurements with correlations near 0.9 (BMI and waist 0.905, weight and waist 0.896, weight and BMI 0.894), a cluster of age with systolic pressure (0.487) and of systolic with diastolic pressure (0.453), height correlated with weight (0.436), and HDL cholesterol negatively correlated with every size measurement (weight $-0.330$, waist $-0.329$). Half of the 66 pairs have $|r| < 0.1$.

Three design choices make a heatmap readable:

- **A diverging scale centered at zero.** Correlations run from $-1$ to $1$ with a meaningful midpoint, so the color scale should have a neutral color at zero and two hues of equal strength on either side, and should span $-1$ to $1$ symmetrically. A default sequential color map would make $-0.3$ look like a weaker version of $+0.3$, or, if fitted to the range of the data, make the smallest correlation in the table look like a strong negative one. [[data-visualization-best-practices|Best Practices for Visualizing Data]] covers diverging and sequential scales.
- **A meaningful order.** Alphabetical or file order scatters related variables. Ordering the rows and columns by a [[hierarchical-clustering|hierarchical clustering]] of the variables, with $1 - |r|$ as the distance between two variables, puts strongly correlated variables next to each other so that blocks become visible, as in the figure.
- **Printed values.** Colors are hard to read precisely, and two cells of $0.45$ and $0.49$ look alike; printing the coefficient in each cell, as here, lets the reader look up a value after the colors have shown where to look.

### Four ways a correlation misleads

A heatmap is a summary of summaries, and it inherits every weakness of the correlation coefficient. Four are listed below, and the first three are drawn in the next figure.

{{figure: corr-pitfalls.svg | Three pairs whose correlation misleads. Left: diastolic pressure against age (jittered); r = 0.04, but the fitted quadratic shows a rise to a peak at age 50 and a fall after it. Middle: HDL cholesterol against height, women (circles) and men (triangles); the pooled line slopes down (r = −0.19), while the lines within each sex are flat (r = 0.04 for women, 0.01 for men), because men are both taller and have lower HDL. Right: C-reactive protein against BMI on a log scale; the Pearson correlation is 0.27 on the raw values and 0.48 on the logarithms.}}

1. **The relation is not a straight line.** Pearson's $r$ measures linear association only. Diastolic pressure and age have $r = 0.035$, and [[correlation-coefficients|Spearman's rank correlation]], which measures any monotonic association, is 0.040, because the relation rises and then falls. The mean diastolic pressure is 63.8 mm Hg at ages 18 and 19 (250 adults), 68.0 in the twenties, 73.4 in the thirties, 77.1 in the forties, 77.7 in the fifties, 73.9 in the sixties and 67.4 at 70 and over. A least-squares quadratic in age explains 13.7% of the variance in diastolic pressure, against 0.1% for a straight line, and peaks at age 50.0. In a heatmap the pair is a dark cell indistinguishable from unrelated pairs.
2. **The relation is a difference between groups.** HDL cholesterol and height have $r = -0.194$ over 5,099 adults. Within men the correlation is 0.006 (2,456 men), and within women 0.035 (2,643 women). The pooled correlation comes entirely from the difference between the sexes: men are taller on average, and among these 5,099 adults their mean HDL is 48.2 mg/dL against 57.7 for women. Worked problem 3 makes "entirely" exact: the part of the covariance between the sexes is 108% of the total, and the part within them is slightly positive. Adding sex as color, as in the figure, shows this at a glance. The same mechanism, a comparison that reverses or disappears within groups, is the subject of the section on group composition in [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]].
3. **Skew and extreme values dominate.** C-reactive protein is heavily right-skewed ([[visualizing-one-feature|Visualizing Data with One Feature]]). Its Pearson correlation with BMI is 0.265 on the raw values and 0.479 on the logarithms; removing just the ten largest CRP values raises the raw correlation to 0.307, because those ten adults are far from the line. **Spearman's rank correlation**, the Pearson correlation of the ranks of the two variables, is unaffected by any strictly increasing transformation of either variable and resistant to extreme values; for CRP and BMI it is 0.491. In the NHANES matrix, the pairs where Spearman's and Pearson's coefficients differ most all involve a skewed variable: CRP with waist (Pearson 0.241, Spearman 0.481), with BMI and with weight, and glycohemoglobin with age (0.320 and 0.491). Computing both matrices and looking at their difference is a quick way to find the pairs that need a scatter plot.
4. **The numbers rest on different rows.** With missing values, each coefficient is usually computed on the rows where both variables are present. In the NHANES matrix the pairs rest on between 4,875 and 5,444 adults, and only 4,674 have all twelve values. When missingness is large or related to the values, coefficients computed on different subsets need not be consistent with one another, and the matrix can even fail to be a valid correlation matrix, which must have no negative eigenvalues because every covariance matrix is positive semidefinite ([[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]], Theorem 1). Worked problem 2 builds a table where this happens and checks the NHANES matrix, which is valid.

A further weakness is the number of comparisons. Sixty-six correlations computed on the same data will include a few that look striking by chance, and choosing the most striking for further study is a form of the multiple comparisons problem ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]). With 5,000 observations even trivial correlations are statistically significant, so a heatmap should be read for size and pattern, not for significance.

## A third and fourth feature

A scatter plot uses the two positions of the page for two features. Further features have to be carried by other properties of the marks, by splitting the plot into panels, or by a different geometry altogether.

### Color, shape and size

**Color** (hue) is the usual channel for a categorical third feature, as sex is in the HDL panel above. With more than a handful of categories, colors become hard to tell apart and to match to a legend; [[data-visualization-best-practices|Best Practices for Visualizing Data]] discusses palettes and color-vision deficiency. For a numerical third feature, a **sequential** color scale that runs from dark to light encodes magnitude, and a scale based on lightness is read far more reliably than one based on hue. **Shape** distinguishes a few categories and is preserved in grayscale print and for readers who cannot distinguish the colors; using shape and color together for the same feature, as the HDL panel does, is redundant on purpose. **Size** encodes a numerical feature as the area of the mark, the "bubble chart"; areas are judged less accurately than positions or lengths (Cleveland and McGill, 1984), large marks hide small ones, and size is best kept for a rough third variable.

These channels interact with overplotting. Color on a crowded scatter plot shows mostly the group drawn last, which sits on top. Drawing groups in random order, adding transparency, or splitting them into panels avoids that.

### Small multiples

**Faceting**, or **small multiples**, draws one panel per value of a categorical feature, all with the same axes, so that the panels can be compared by eye. Tufte (1983) popularized the term, and Becker, Cleveland and Shyu (1996) developed it as "trellis" displays, with panels conditioned on the values of one or more variables. Faceting avoids the overplotting and legend-matching of color, and it scales to more categories: six or twelve panels are readable where six or twelve colors are not.

{{figure: small-multiples.svg | Mean systolic pressure by age group for men (triangles) and women (circles), one panel for each race and Hispanic origin group, all on the same axes. In every group men have the higher pressure at ages 18 and 19 and women catch up in middle age; at 70 and over, women's mean is the higher one in all six, though by only 0.2 mm Hg among Mexican American adults. Panels are labeled with their number of adults; cells in the smaller groups hold as few as 8 adults, so their means wobble.}}

The figure combines both channels: race and Hispanic origin as panels, sex as color and shape, and age on the horizontal axis. The pattern is the same in all six panels. Over all adults, men's mean systolic pressure exceeds women's by 6.5 mm Hg at ages 18 and 19, 8.4 in the twenties and 9.5 in the thirties; the gap narrows to 2.7 in the forties, reverses in the fifties ($-1.6$) and sixties ($-1.2$), and at 70 and over women's mean is 7.0 mm Hg higher. A single panel with twelve lines would hide this; six panels with two lines each make the repetition, and the exceptions, easy to see. The panels share their axes, which is essential: panels with independently scaled axes invite comparisons the scales do not support. Shared axes can also be a cost when groups differ greatly in range, in which case the choice should be stated.

Small multiples carry their own risk. The panels for the smaller groups rest on few adults per cell (the 70-and-over men in the "other Hispanic" panel number 23; the smallest cell, the 18-and-19-year-old men in that group, has 8), and their wiggles are mostly sampling variation. Printing $n$ in each panel title, as here, is a minimum.

## Many features: parallel coordinates

When there are more features than a scatterplot matrix can show, **parallel coordinates** draw one vertical axis per feature, side by side, and each observation as a line that crosses every axis at its value (Inselberg, 1985; Wegman, 1990). A $p$-dimensional point becomes a polyline with $p$ vertices, so any number of features fits on one page.

{{figure: parallel-coordinates.svg | Parallel coordinates for the 178 wines and their 13 chemical measurements, each standardized to mean 0 and standard deviation 1. Each thin line is one wine, colored by cultivar; the thick lines are the cultivar means. The axes are ordered by the difference between the means of cultivars 1 and 3, so that the measurements on which they differ most are at the two ends: cultivar 1 (solid) is high in flavanoids and proline, cultivar 3 (dash-dot) is low in flavanoids, hue and OD280/OD315 and high in color intensity and malic acid.}}

Parallel coordinates show which features separate groups, which observations are unusual on several features at once, and which pairs of adjacent features are related: lines that run parallel between two axes indicate a positive correlation, and lines that cross in an X between them indicate a negative one. For the wines, the cultivars differ most in flavanoids (their means differ by up to 2.2 standard deviations), in OD280/OD315 (2.1), in proline (1.9) and in color intensity (1.9), which agrees with what [[principal-component-analysis|principal component analysis]] finds when it reads its components.

The display has strong requirements. Features must be rescaled to a common range, here by standardizing each to z-scores with mean 0 and standard deviation 1 ([[standard-scores-chebyshevs-inequality-and-grouped-data|Standard Scores, Chebyshev's Inequality and Grouped Data]]), or the axis with the largest numbers dominates. The order of the axes matters, since only adjacent pairs can be compared directly, and a good order is a choice; here it was chosen to separate cultivars. With more than a few hundred observations the lines merge, and transparency, highlighting a subset or plotting group means becomes necessary. Interactive tools that let the reader reorder axes and brush a range on one axis to highlight the corresponding lines make parallel coordinates far more useful than any static version.

## Two categorical features

Two categorical features are summarized by a contingency table of counts ([[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]]), and drawn as bars: grouped side by side, stacked one above the other, or stacked to 100% to compare proportions. Which form to use depends on which comparison the reader should make most easily, and the perceptual argument for choosing among them is set out in [[data-visualization-best-practices|Best Practices for Visualizing Data]], which draws the blood pressure categories of the 2017 guideline by age group in all three forms.

## Choosing a display

| Features | Display | Watch for |
|---|---|---|
| Two numerical | scatter plot | overplotting from size or discreteness: jitter, transparency, hexagonal bins |
| A handful of numerical | scatterplot matrix | grows as $p^2$; strongest panels often trivial |
| Many numerical | correlation heatmap, then scatter plots of the pairs it points to | nonlinearity, groups, skew, different rows behind each cell |
| Numerical by a categorical | color and shape, or one panel per category | crowding hides the group drawn first; panels need shared axes and printed $n$ |
| Many numerical, with groups | parallel coordinates | rescaling, axis order, line clutter |

## Worked problems

The problems extend three claims of the article on its own data: the opacity formula, the warning that a pairwise correlation matrix can be invalid, and the statement that the HDL and height correlation comes from the difference between the sexes. The review-pass block of the article's script checks every number.

**Problem 1 (how transparent marks add up).** Derive the opacity $1 - (1 - \alpha)^k$ of $k$ overlapping marks, find how many marks at $\alpha = 0.12$ reach 95%, and choose $\alpha$ so that the busiest hexagon of the overplotting figure, 37 adults, would reach 90% if its points overlapped exactly.

*Solution.* Drawing a mark of opacity $\alpha$ over a region of opacity $o$ ("over" compositing) leaves the fraction $1 - \alpha$ of what still showed through, so the new opacity $o'$ satisfies $1 - o' = (1 - \alpha)(1 - o)$. Starting from an empty region, $o_0 = 0$, induction on $k$ gives $1 - o_k = (1 - \alpha)^k$, the formula of the body. The script composites eight marks one at a time and matches the formula at each step.

At $\alpha = 0.12$, 95% opacity needs $(0.88)^k \le 0.05$, that is $k \ge \ln 0.05/\ln 0.88 = 23.4$, so 24 marks. The most crowded exact position of the unjittered plot, 8 adults aged 18 with the same mean pressure, reaches $1 - 0.88^8 = 64.0\%$.

To make 37 overlapping marks reach 90%, solve $(1 - \alpha)^{37} = 0.1$: $\alpha = 1 - 0.1^{1/37} = 0.0603$. At that setting one isolated mark has an opacity of 6%, nearly invisible, and the 6 adults of the median occupied hexagon reach only 31.2%. One opacity cannot both show isolated points and resolve counts from 6 to 37. That is the trade the body describes, and the reason binning, whose shading can follow the count directly, takes over for large data.

**Problem 2 (pairwise correlations that cannot coexist).** Build a small table with missing values whose pairwise-complete correlations do not form a valid correlation matrix, and check whether the twelve-variable NHANES matrix is valid.

*Solution.* Nine rows and three variables suffice. Observe $x$ and $y$ together only on rows 1 to 3, with values 1, 2, 3 for both; $y$ and $z$ only on rows 4 to 6, again 1, 2, 3 for both; and $x$ and $z$ only on rows 7 to 9, with $x = 1, 2, 3$ and $z = 3, 2, 1$. Each pairwise correlation uses its own three rows:

$$R = \begin{pmatrix} 1 & 1 & -1 \\ 1 & 1 & 1 \\ -1 & 1 & 1 \end{pmatrix}.$$

Its determinant is $1(1 - 1) - 1(1 + 1) + (-1)(1 + 1) = -4$, and its eigenvalues are 2, 2 and $-1$. With $\mathbf{a} = (1, -1, 1)$, $\mathbf{a}^{\mathsf T}R\mathbf{a} = 3 - 2(1) + 2(-1) - 2(1) = -3$. If $R$ were the correlation matrix of standardized variables $x$, $y$, $z$, this number would be the variance of $x - y + z$, and a variance cannot be negative. The statement "$x$ rises with $y$, $y$ rises with $z$, and $x$ falls as $z$ rises", each perfectly, is contradictory, yet each part is true on its own rows. A complete-case analysis would have no rows at all.

The NHANES matrix is valid. Its smallest eigenvalue is 0.0055, the same as that of the matrix computed on the 4,674 complete cases, and no entry of the two matrices differs by more than 0.016. The eigenvalue is small for a reason unrelated to missing values: its eigenvector is almost entirely height ($+0.309$), weight ($-0.705$) and BMI ($+0.638$), which carry 99.99% of its squared length. BMI is computed from weight and height, so the three nearly satisfy a linear relation over the observed range. A near-zero eigenvalue in a correlation matrix is how such a redundancy shows, and it is the same redundancy that makes regression coefficients unstable ([[multiple-linear-regression|Multiple Linear Regression]]).

**Problem 3 (how much of the HDL and height covariance lies between the sexes).** Split the covariance of height and HDL into a part within the sexes and a part between them, and compute both.

*Solution.* Write each deviation from the overall mean as a deviation from the group mean plus the group mean's deviation: $x_i - \bar{x} = (x_i - \bar{x}_g) + (\bar{x}_g - \bar{x})$, and the same for $y$. Multiply, sum over the members of group $g$, and divide by $n$. The cross terms vanish because deviations from a group's own mean sum to zero within the group. With $w_g$ the share of group $g$ and covariances computed with divisor $n$ (or $n_g$ within a group),

$$\operatorname{cov}(x, y) = \sum_g w_g \operatorname{cov}_g(x, y) + \sum_g w_g (\bar{x}_g - \bar{x})(\bar{y}_g - \bar{y}).$$

For two groups, $\bar{x}_1 - \bar{x} = w_2(\bar{x}_1 - \bar{x}_2)$ and $\bar{x}_2 - \bar{x} = -w_1(\bar{x}_1 - \bar{x}_2)$, so the second sum collapses to $w_1 w_2 (\bar{x}_1 - \bar{x}_2)(\bar{y}_1 - \bar{y}_2)$.

For the 5,099 adults, the men's share is $w_1 = 0.4817$, men are 13.71 cm taller on average, and their mean HDL is 9.54 mg/dL lower. The between part is $0.4817 \times 0.5183 \times 13.71 \times (-9.54) = -32.66$ (cm × mg/dL). The within part is $+2.32$: the covariance within men is 0.61 and within women 3.92, both slightly positive. The total is $-30.34$, so the difference between the sexes accounts for 108% of it, and the within-sex relation pulls weakly the other way. The same identity is the bookkeeping behind every comparison that reverses or vanishes within groups, including the cases in [[grouping-and-pivot-tables|Exploring Data with Groups and Pivot Tables]].

## Open questions

- **Is the curve of diastolic pressure with age a property of people or of a survey cycle?** The quadratic peak at age 50.0 could be checked on earlier NHANES cycles with the same blood pressure variables, with the peak's position and an interval for it from a seeded bootstrap.
- **Which ordering of a correlation heatmap shows blocks best?** The figure orders by average-linkage clustering of $1 - |r|$. Seriation methods that minimize the sum of differences between neighboring rows are an alternative; a comparison on this matrix and on the wine data, scored by that sum, would say whether the choice matters here.
- **Can an opacity be chosen automatically?** Problem 1 shows the trade-off for one $\alpha$. A rule that sets $\alpha$ from the number of points and the plot's area, tested against the hexagon counts as ground truth, would replace trial and error.
- **Which axis order for parallel coordinates separates the cultivars best?** The figure orders by one contrast. The number of line crossings between adjacent axes, minimized over orders by a heuristic search, is a measurable alternative.

## Where it leads

Displays of several features trade one problem for another. Scatterplot matrices show every pair but grow as $p^2$; overplotting hides counts, and jitter, transparency and binning each recover part of them; a correlation heatmap surveys many pairs but inherits every weakness of the correlation coefficient: curves, groups, skew and the different rows behind each cell. Color, shape, panels and parallel coordinates carry the third and further features, each with its own limit on how many categories or variables it can hold. The next article, [[data-visualization-best-practices|Best Practices for Visualizing Data]], asks which of these encodings people read accurately, with Cleveland and McGill's experiments and measured color scales as the evidence. The correlation coefficients themselves, with their bounds and tests, are treated in depth in [[correlation-coefficients|Correlation: Pearson, Spearman and Kendall]], and the geometry of covariance matrices in the Statistics unit [[multivariate-statistics|Multivariate Statistics]].

## In Python

```python
import numpy as np
import pandas as pd
import seaborn as sns

cols = ["age", "sbp", "bmi", "waist", "hdl"]
sns.pairplot(adults[cols + ["sex"]].dropna(), hue="sex", plot_kws=dict(s=5, alpha=0.3))
pd.plotting.scatter_matrix(adults[cols], alpha=0.2, figsize=(8, 8))

adults.plot.hexbin(x="age", y="sbp", gridsize=30)        # hexagonal bins
r = adults[cols].corr()                                   # Pearson, pairwise complete
rho = adults[cols].corr(method="spearman")                # rank correlation
sns.clustermap(r, cmap="vlag", vmin=-1, vmax=1, annot=True, fmt=".2f",
               metric="correlation")                      # heatmap ordered by clustering

sns.relplot(data=adults, x="age", y="sbp", hue="sex", col="race", col_wrap=3,
            kind="line", errorbar=None)                   # small multiples of means
pd.plotting.parallel_coordinates(wine_std, "cultivar", alpha=0.3)
```

`seaborn.clustermap` orders the rows and columns by hierarchical clustering; its `metric="correlation"` clusters the rows of the correlation matrix by their correlation distance, which is close to, but not the same as, the $1 - |r|$ ordering used in the figure. Every number in this article is computed by `tools/experiments/data-science/visualizing-multiple-features.py` in the site's repository, from the NHANES table built by `tools/experiments/data-science/exploredata.py` and scikit-learn's copy of the wine data; the figures are drawn by `tools/figures/visualizing-multiple-features.py`.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Becker, R. A., Cleveland, W. S., and Shyu, M.-J. (1996). The visual design and control of trellis display. *Journal of Computational and Graphical Statistics*, 5(2), 123–155.
- Carr, D. B., Littlefield, R. J., Nicholson, W. L., and Littlefield, J. S. (1987). Scatterplot matrix techniques for large N. *Journal of the American Statistical Association*, 82(398), 424–436.
- Chambers, J. M., Cleveland, W. S., Kleiner, B., and Tukey, P. A. (1983). *Graphical Methods for Data Analysis*. Wadsworth.
- Cleveland, W. S., and McGill, R. (1984). Graphical perception: Theory, experimentation, and application to the development of graphical methods. *Journal of the American Statistical Association*, 79(387), 531–554.
- Inselberg, A. (1985). The plane with parallel coordinates. *The Visual Computer*, 1(2), 69–91.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographics (DEMO_J), Blood Pressure (BPX_J), Body Measures (BMX_J), Glycohemoglobin (GHB_J), Total Cholesterol (TCHOL_J), HDL Cholesterol (HDL_J), High-Sensitivity C-Reactive Protein (HSCRP_J) and Lead, Cadmium, Total Mercury, Selenium and Manganese in Blood (PBCD_J) data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Tufte, E. R. (1983). *The Visual Display of Quantitative Information*. Graphics Press.
- Wegman, E. J. (1990). Hyperdimensional data analysis using parallel coordinates. *Journal of the American Statistical Association*, 85(411), 664–675.
