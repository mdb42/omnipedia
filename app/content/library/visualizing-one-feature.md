---
title: Visualizing Data with One Feature
summary: How a one-variable display's settings decide what it shows, on NHANES 2017–2018 adults and Old Faithful eruptions. Kernel density estimates, the bandwidth rules of Scott and Silverman and the critical bandwidth, with why 5,444 adult heights have one peak although the sexes differ by 14 cm; log axes for C-reactive protein, revealing values filled in at a detection limit and a near-empty stretch just above 20 mg/L; violin and strip plots where a box plot hides two clusters; bar charts for 635 medicine names. Worked problems prove when an equal normal mixture has two peaks, repair an estimate with 14.5% of its area below zero and measure critical bandwidths.
tags: data science, data exploration, data visualization, kernel density estimation, bandwidth, violin plot, strip plot, log scale, bar chart, NHANES
parent: data-exploration
---

A one-variable display's settings decide what it shows: on these data a kernel estimate, a linear axis, a box plot and a top-20 bar chart each hid something that a second look revealed. For 5,444 NHANES 2017–2018 adult heights, a Gaussian kernel density estimate has one peak at Scott's bandwidth (1.80 cm) and a second near 171 cm only below 1.27 cm. By a theorem proved here, an equal mixture of two normal curves with a common standard deviation has two peaks only if their means differ by more than twice it; the sexes' means differ by 1.87 pooled standard deviations. C-reactive protein (5,146 values, skewness 7.9) is nearly symmetric on a log axis, which shows 12 values filled in below the detection limit and only two strictly between 20 and 26 mg/L, just above the top of the assay's measurement range; a linear-axis estimate puts 14.5% of its area below zero. A box plot of 272 Old Faithful eruptions hides two clusters. Limits: one survey cycle, unweighted; the bump and the gap were found by looking, not tested.

Among the 5,444 adults whose height was measured in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018, men average 173.5 cm and women 159.7 cm. A difference of 14 cm between two groups of nearly equal size sounds as if it should give the combined heights two peaks, and Schilling, Watkins and Watkins (2002, p. 223) call the combined distribution of men's and women's heights "the canonical illustration of bimodality when teaching introductory statistics". A smooth estimate of the distribution drawn at the usual default setting has one peak. Drawn with half the default smoothing, it has two, the second a slight bump at 171 cm. Which picture describes the adults is a question about the data, and it cannot be settled by looking at either picture alone.

A **one-feature display** draws the distribution of a single variable: a histogram, a smooth density estimate, a box plot, a strip of points, a bar chart of categories. Each is an estimate or a summary with settings (a bandwidth or bin width, a linear or logarithmic axis, five numbers or every point, an order for the categories), and each setting can show a feature of the data or hide it. Nothing raises an error when a display hides a cluster or invents a peak, so the habit this page builds is to pair each display with the second look that reveals what it can hide, and to say what that second look can hide in turn.

This page assumes the frequency tables, bar charts, histograms with their bin rules, empirical distribution function and box plots with Tukey's fences of [[tables-and-graphs-for-data|Tables and Graphs for Data]], drawn there from the blood pressures of 5,247 NHANES 2017–2018 adults, and the summaries of [[measures-of-center-and-spread|Measures of Center and Spread]]. It is the collection's home of kernel density estimates, bandwidth rules and the critical bandwidth, logarithmic axes for one variable, violin and strip plots, and bar charts for features with many levels. It follows Silverman (1986, §2.4 and §2.10), Schilling, Watkins and Watkins (2002), Hintze and Nelson (1998) and the NHANES 2017–2018 documentation and laboratory procedure manual (National Center for Health Statistics, 2020a, 2020b, 2020c). The data are the 5,533 examined adults joined from ten NHANES files in [[exploratory-data-analysis|Performing Exploratory Data Analysis]], and the 272 Old Faithful eruptions described in [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]]; the NHANES data are used without the survey weights, so every NHANES shape on this page describes the examined sample, not the population of the United States. Numbers not credited to a source or another page are computed by `tools/experiments/data-science/visualizing-one-feature.py` in the site's repository, run on 27 December 2026 with Python 3.13.5, NumPy 2.2.5, pandas 2.2.3 and SciPy 1.15.2.

## What a one-feature display answers

A display of one variable answers some of the same questions: where the values are centered, how widely they spread, whether the distribution is symmetric, whether it has one peak or several, whether there are gaps, and whether a few values sit far from the rest. The kind of variable decides which displays can answer them ([[types-of-numerical-data|Types of Numerical Data]]). A categorical feature has counts per category and nothing between categories, so its display is a bar chart. A numerical feature has a distribution along a line, and its displays either estimate the density of that distribution (histograms and their smooth relatives), summarize it (box plots), or show every value (strip plots and the empirical distribution function).

In an exploratory analysis these displays are made quickly and in bulk, often one per column of a table, with their defaults unexamined. Each look at the same table is also a chance to see a pattern that is not there. A feature found by looking is a lead: it is worth a second display, and it becomes a result only when a test, a document or data that played no part in finding it confirm it. [[selective-inference|Selective Inference and the Garden of Forking Paths]] measures what choosing a result after seeing the data does to its p-value.

## Kernel density estimates

A histogram estimates a density by counting values in bins, and [[tables-and-graphs-for-data|Tables and Graphs for Data]] shows how the picture changes with the bin width. The bins also have edges, and a value just left of an edge counts in a different bar from one just right of it. A **kernel density estimate** (KDE) removes the edges. Instead of dropping each observation into a bin, it places a small smooth bump centered on the observation and adds the bumps together (Silverman, 1986, §2.4).

### The estimate

Let $x_1, \dots, x_n$ be the observations and $K$ a **kernel**, a symmetric probability density, here the standard normal density $\phi(u) = e^{-u^2/2}/\sqrt{2\pi}$ ([[normal-distribution|The Normal Distribution]] proves that it integrates to 1 and derives its mean and variance). The kernel density estimate at a point $t$ is

$$\hat{f}_h(t) = \frac{1}{nh} \sum_{i=1}^{n} K\!\left(\frac{t - x_i}{h}\right),$$

where $h > 0$ is the **bandwidth**. Each term $\frac{1}{h}K((t - x_i)/h)$ is a normal density with mean $x_i$ and standard deviation $h$, a bump of area 1 centered on the $i$th observation. Dividing the sum by $n$ makes the total area 1, so with a kernel that is a probability density, $\hat{f}_h$ is itself a probability density: never negative, with area 1, and as smooth as its kernel (Silverman, 1986, §2.4). Where observations are crowded, many bumps overlap and the estimate is high; where they are sparse, it is low. Silverman (1986, §2.11) dates the first published paper on density estimation, which covered this estimator, to Rosenblatt (1956); Ameijeiras-Alonso, Crujeiras and Rodríguez-Casal (2018, §1) credit the estimator to Rosenblatt (1956) and Parzen (1962).

The bandwidth plays the part of the histogram's bin width: a small $h$ gives each observation a narrow spike and the estimate follows the noise of the sample, while a large $h$ spreads each observation widely and can flatten real features. The SciPy documentation for its Gaussian KDE puts the comparison with the kernel directly: bandwidth selection "strongly influences the estimate obtained from the KDE (much more so than the actual shape of the kernel)" (SciPy developers, `gaussian_kde`, documentation of version 1.15.2, Notes).

### Choosing the bandwidth

Rules of thumb set $h$ from the spread of the data and the sample size, shrinking it as $n^{-1/5}$. With $s$ the sample standard deviation and IQR the interquartile range, two are in common use, and their names do not mean the same thing in every library:

- **Scott's factor**, $h = s\,n^{-1/5}$ for one variable. It is the default of SciPy's `gaussian_kde` (`bw_method='scott'`, whose factor $n^{-1/5}$ multiplies the standard deviation; SciPy documentation, version 1.15.2), and seaborn 0.13.2's `kdeplot` and `violinplot` default to it as well (`bw_method='scott'`; Waskom, documentation checked 27 December 2026).
- **Silverman's rule of thumb**, $h = 0.9 \min(s, \mathrm{IQR}/1.34)\, n^{-1/5}$, which R's documentation of `bw.nrd0` gives as "Silverman's ‘rule of thumb’" with Silverman (1986, eq. 3.31, p. 48) as its source (R Core Team, `bandwidth`). For normal data the quartiles lie 0.6745 standard deviations either side of the mean, so the IQR is 1.349 standard deviations and $\mathrm{IQR}/1.34$ estimates $s$; unlike $s$, the IQR cannot be inflated by a few extreme values ([[tables-and-graphs-for-data|Tables and Graphs for Data]] derives the first and states the second). Taking the smaller of the two keeps a long tail from widening the bandwidth.

SciPy's option `bw_method='silverman'` is a different rule. Its factor is $(n(d+2)/4)^{-1/(d+4)}$ (SciPy documentation, version 1.15.2), which for one variable is $(3n/4)^{-1/5} = 1.059\,n^{-1/5}$, so it gives $1.059\,s\,n^{-1/5}$, larger than Scott's. R's `bw.nrd`, which its documentation credits to Scott, uses the factor 1.06 with the same $\min(s, \mathrm{IQR}/1.34)$ as `bw.nrd0` (R Core Team, `bandwidth`; code of R 4.5.0), so it matches SciPy's rule only where $s$ is the smaller of the two. A bandwidth reported as "Silverman's" therefore needs its library beside it.

For the 5,444 heights, $s = 10.067$ cm and $\mathrm{IQR} = 14.70$ cm, so $n^{-1/5} = 0.179$, Scott's factor gives $h = 1.802$ cm and Silverman's rule $0.9 \times \min(10.067, 10.97) \times 0.179 = 1.622$ cm; SciPy's `'silverman'` option gives 1.909 cm. The SciPy documentation warns that its estimate "works best for a unimodal distribution; bimodal or multi-modal distributions tend to be oversmoothed", and seaborn's that the rule of thumb behind its default "works best when the true distribution is smooth, unimodal, and roughly bell-shaped"; seaborn's advises checking the default by increasing and decreasing the smoothing with `bw_adjust` (Waskom, `kdeplot`, Notes). A rule of thumb is a starting point, as the histogram bin rules are.

{{figure: kde-bandwidth.svg | Left: kernel density estimates of the 5,444 adult heights at four bandwidths, over a 1 cm histogram, zoomed to 150 to 185 cm. At a quarter of Scott's bandwidth (0.45 cm) the curve follows the noise of the sample; at half (0.90 cm) a slight second bump appears near 171 cm; at Scott's bandwidth (1.80 cm) and twice it there is one peak. Right: separate estimates for women and men, each scaled by its share of the sample, and their sum. The two groups overlap so much that the sum has one peak with a broad shoulder.}}

### How many peaks the heights have

Drawn at four bandwidths, the estimate of the heights has four different shapes. At Scott's bandwidth of 1.80 cm it has a single peak, at 163.8 cm. At twice that bandwidth it still has one, lower and broader. At half, 0.90 cm, a second local maximum appears: on a grid of 0.05 cm the curve falls to 0.0315 at 169.75 cm and rises again to 0.0321 at 171.25 cm, a dip of 2.1% below the smaller peak. At a quarter, 0.45 cm, the curve has 21 local maxima. Changing only the bandwidth, a reader can find one, two or twenty-one peaks in the same data.

The second peak was found by looking: it appears in the two estimates drawn below the rule-of-thumb bandwidth (at a quarter of it, as one of 21 local maxima, at 171.25 cm) and in neither of those at or above it. A feature that persists over a range of reasonable bandwidths deserves attention; one that appears only in a narrow range needs other evidence. Worked problem 3 below measures the range: the bump at 171 cm disappears once the bandwidth reaches 1.27 cm, 0.71 of Scott's, while the two clusters of the Old Faithful eruptions survive smoothing at 2.2 times Scott's bandwidth. Whether the bump is more than sampling noise was not tested here. Silverman (1981) proposed the critical bandwidth as the statistic of such a test, calibrated by resampling from the smoothed estimate, and Hall and York (2001) proved that calibration not consistent and proposed a correction for testing one mode against more when the density has bounded support or its mode lies in a known closed interval (both as described by Ameijeiras-Alonso et al., 2018, §2.3). Another NHANES cycle would be the independent data.

### Why height is not bimodal

The other evidence is the composition of the sample. Schilling, Watkins and Watkins (2002, p. 224) state the condition for two normal curves in equal proportions with a common standard deviation $\sigma$: the mixture is unimodal if and only if the means differ by at most $2\sigma$. They note that the result is usually credited to a 1956 problem in the *American Mathematical Monthly* but dates back at least to Helguerro (1904); worked problem 1 below proves it. For unequal standard deviations they derive a condition that covers every mixing proportion at once (p. 225): with $r = \sigma_1^2/\sigma_2^2$ and a separation factor $S(r)$, which equals 1 when $r = 1$, is unchanged when $r$ is replaced by $1/r$, and stays close to 1 when the variances are similar, the mixture is unimodal for every mixing proportion if and only if $|\mu_1 - \mu_2| \le S(r)(\sigma_1 + \sigma_2)$. They describe their conditions as equivalent to earlier ones of Robertson and Fryer, derived differently, and draw a rule of thumb from them: a mixture of two normal curves with approximately equal variances cannot be bimodal if the means differ by much less than the sum of the standard deviations (p. 225).

In NHANES the women's heights have standard deviation 7.03 cm and the men's 7.68 cm, so $r = 0.838$, $S(r) = 0.996$ and the threshold is $0.996 \times 14.70 = 14.64$ cm. The difference in means, 13.77 cm, is below it, so a mixture of two normal curves with these means and standard deviations has one peak whatever the share of men (in the sample it is 48.3%). Measured in the pooled standard deviation of 7.35 cm, the difference is 1.87 standard deviations, short of the 2 that equal spreads would need. The right panel of the figure shows the same thing without the normal assumption: the two sexes' estimates overlap so much that their sum is one hump with a shoulder on its right.

Schilling et al. trace the classroom example to Brian Joiner's (1975) "living histogram" of his students at Penn State lined up by height, a photograph with two clear peaks (pp. 223–224). Normal curves with that class's own figures are still unimodal: the authors' estimates from the photograph give means 5.6 inches apart, slightly more than the sum of the standard deviations, 5.4 inches, but short of the about 6.05 inches that two peaks would need with those spreads and proportions (p. 226). Their search for the cause runs through the candidates in turn (pp. 226–228). Bad parameters: the classes' own estimates still give one peak. A bad model: a $t$ distribution would allow a slight dip, but the published percentiles fit the normal curve better. Bad data: students seem to heap on popular heights, with a spike at six feet in one class. Bad bins: one-inch bins cannot explain the second peak. Sampling: the earliest living histogram they found, of 175 students at an agricultural college photographed in 1914 (Blakeslee), has peaks at 5 feet 8 inches and 5 feet 1 inch although every student in it was a man, and they report that the literature finds inferring several modes from a histogram's peaks unreliable unless the sample is very large. Selection: they had seen only two photographs that purport to show two peaks, and wonder how many instructors lined their students up and found nothing worth photographing.

A second peak in a plot is therefore a hypothesis about subgroups. Two checks test it on the data at hand: split the data by the suspected grouping variable, a multi-feature display ([[visualizing-multiple-features|Visualizing Data with Multiple Features]]), and ask whether the peak survives a change of smoothing. The split can still hide a subgroup the analyst did not think to split by. A mixture can also be fitted directly: [[gaussian-mixture-models|Gaussian Mixture Models]] fits two bivariate normal components to the heights and weights of 5,176 of the same adults and finds that the best fit splits them by build rather than by sex, agreeing with sex for 54.5% of them.

### Where a kernel estimate misleads

A kernel estimate places mass where no data can be, and C-reactive protein (CRP), a blood marker of inflammation, shows it. A normal bump centered on a CRP of 0.5 mg/L extends below zero, and a concentration cannot be negative; for the 5,146 CRP values, with Scott's bandwidth of 1.485 mg/L, 14.5% of the area of the estimate lies below zero (worked problem 2 derives the formula). Silverman (1986, §2.10) notes that setting the estimate to zero below the boundary afterward leaves an estimate that no longer has area 1 and underweights the region near zero even after rescaling. Seaborn's documentation warns that the curve "may be drawn over negative values when smoothing data that are naturally positive" and that datasets with many observations close to a natural boundary "may be better served by a different visualization method" (Waskom, `kdeplot`, Notes). Plotting software also extends the curve past the extreme observations: seaborn 0.13.2's `kdeplot` draws it to three bandwidths beyond the data by default (`cut=3`). On the Old Faithful eruption times, 10.2% of the area of the estimate at Scott's bandwidth lies outside the observed range of 1.6 to 5.1 minutes.

A smooth curve also suggests a continuous variable when the data are discrete or heaped on repeated values, which the seaborn documentation names as a second case where kernel estimation "would be misleading". And with one bandwidth for the whole sample, a long-tailed variable gets either a noisy tail or a smoothed-over center: Silverman (1986, §2.4) shows both on the suicide study data, which are positive and long-tailed. A histogram shows heaping and gaps directly; a logarithmic axis treats the long tail.

## Logarithmic scales

C-reactive protein is measured in NHANES blood samples by a high-sensitivity assay. Its 5,146 adult values run from 0.11 to 182.82 mg/L, with a median of 1.94 and a mean of 4.17 mg/L. The quartiles are 0.88 and 4.48, the 95th percentile 13.17 and the 99th 39.33, and the skewness is 7.9. On a linear axis with 5 mg/L bins, 77.7% of the values fall in the first bar and 91.9% in the first two, and the 8.1% of adults above 10 mg/L stretch the axis out to 180 with bars too short to see.

{{figure: crp-log.svg | The same 5,146 C-reactive protein values on two scales. Left: a linear axis with 5 mg/L bins; 77.7% of the values fall in the first bar, and a kernel density estimate (dashed) puts 14.5% of its area at impossible negative values. Right: a logarithmic axis with bins of equal ratio; the distribution is close to symmetric around the median of 1.94 mg/L. The leftmost bar holds the 12 values filled in below the detection limit, and in the high tail the bin from about 20 to 25 mg/L holds 3 adults against 58 and 23 in its neighbors.}}

On a logarithmic axis, equal distances stand for equal ratios: the step from 0.1 to 1 is the same length as the step from 1 to 10. The CRP values span $\log_{10}(182.82/0.11) = 3.22$ factors of ten, and on that scale their distribution is nearly symmetric: the logarithms have skewness 0.35, mean 0.312 and median 0.288 (in units of $\log_{10}$ mg/L). The histogram on the right uses bins of equal width on the log scale, that is, of equal ratio between their edges, which keeps the bars comparable. A log axis suits a variable that is positive, whose variation is multiplicative, so that ratios such as "twice as high" are the natural comparison, and whose values span several orders of magnitude; concentrations are a common case.

The log axis reveals two features that the linear axis leaves too small to see. The first is filled-in values. Twelve of the CRP values were below the laboratory's lower limit of detection, 0.15 mg/L; for such results NHANES places in the file the limit divided by $\sqrt{2}$, $0.15/\sqrt{2} = 0.106$ mg/L, which appears as 0.11, and flags them with a comment code (National Center for Health Statistics, 2020b, HSCRP_J documentation). On the log histogram they make the leftmost bar, 12 adults in a bin where no measurement can fall, next to a bar of 2 (the two values of exactly 0.15). A coarser bin that reached from 0.1 to 0.16 would merge them with real measurements, and the comment code, not the picture, is what identifies them. Blood cadmium in the same table has 357 such values ([[exploratory-data-analysis|Performing Exploratory Data Analysis]]).

The second is a thin stretch in the high tail. Strictly between 20 and 26 mg/L lie only two of the 5,146 values (23.69 and 24.93); both ends of that interval were read off the data, since one value is exactly 20.00 and one exactly 26.00. The stretch thins further than that interval: [15, 20) holds 75 values, [26, 30) holds 14 and [30, 35) holds 29. A gap inside a continuous measurement is a lead about how the values were produced, not yet a fact about inflammation. The thin stretch begins at the top of the assay's range: the laboratory's procedure manual gives the confirmed analytical measurement range as 0.15 to 20.0 mg/L, says that specimens above it are diluted 1:15 by the analyzer and their results multiplied by 15, and gives a reportable range of 0.15 to 300 mg/L (National Center for Health Statistics, 2020c, §9 and §12). The HSCRP_J documentation uses 20 mg/L only as the upper limit of the equations that relate this cycle's analyzer to the previous cycle's, fitted on 207 specimens from 2016 participants: above it the relation appeared to reverse, on only seven specimens, and unadjusted values are to be used "with caution" in comparisons across cycles (National Center for Health Statistics, 2020b). Neither document mentions a gap, and this page has not established its cause. Tying it to the dilution step would need the laboratory's account of how diluted results are computed and reported, or the same count near 20 mg/L in other cycles, showing the thin stretch wherever this assay and dilution rule were used and not where they were not.

The scale changes what the eye reads, so it must be labeled as such; the ticks on the right show the actual values 0.1, 0.3, 1, 3 and so on, not their logarithms, which keeps the axis readable. Three cautions follow. Zero and negative values have no logarithm, so a variable that can be zero needs a decision: an offset such as $\log(x + 1)$ changes the shape near zero and its result depends on the units, and a symmetric log scale that is linear near zero is another option. Bars on a log axis should not be read as lengths from zero, since the axis has no zero; a log axis suits points, lines and histograms of counts, not bar charts of the logged quantity. And on a log axis, filled-in values and boundaries of measurement become conspicuous, which helps only if the reader asks what made them.

## Violin and strip plots

### What a box plot of the eruptions hides

The 272 eruptions of the Old Faithful geyser last from 1.6 to 5.1 minutes. Their quartiles are 2.16 and 4.45 minutes and their median is 4.00 minutes (NumPy's default quartile method), so the box of a box plot runs from 2.16 to 4.45 and no eruption is beyond Tukey's fences at $-1.27$ and $7.89$. The median sits 0.45 minutes below the upper quartile and 1.84 above the lower, so the box describes a broad, left-skewed distribution (the sample skewness is $-0.42$). In fact the eruptions fall into two clusters: 92 lasted 2.5 minutes or less, 168 lasted 3.5 minutes or more, and only 12 lie between. The box spans the gap without any sign of it; 136 eruptions lie inside the box, the 12 in the gap among them. Its median line, at 4.00 minutes, sits below the lower quartile of the long eruptions (4.08), so neither the box nor the line describes a typical eruption of either kind.

{{figure: faithful-views.svg | Four displays of the same 272 Old Faithful eruption times. The histogram and the strip plot show two clusters, near 2 and 4.4 minutes, with few eruptions between. The box plot shows a single wide box from 2.16 to 4.45 minutes and no sign of the gap. The violin plot shows both clusters, but its density estimate is drawn two bandwidths past the shortest and longest eruptions (dashed), as seaborn 0.13.2 draws violins by default.}}

A box plot reduces a distribution to five numbers and a list of points beyond the fences, so two distributions with the same quartiles look the same however different their shapes ([[tables-and-graphs-for-data|Tables and Graphs for Data]] notes that a box plot cannot show two peaks). Hintze and Nelson (1998, §4.1, p. 183) show the case with simulated samples of 10,000 from a bimodal distribution, a uniform one and a normal one with the same median and interquartile range: the box plots of the bimodal and uniform samples cannot be told apart. That economy is the box plot's strength when many groups are compared side by side, and its weakness when a single distribution is being explored.

### Violin plots

A **violin plot** (Hintze and Nelson, 1998) draws a density estimate on both sides of a box plot, so that the width of the shape at each value shows the estimated density. Their density trace counts the share of observations in a window of width $h$ centered at each point, a kernel estimate with a rectangular kernel, and they recommend windows between 10% and 40% of the data range (§2, pp. 181–182; §3, p. 182). Their Figure 3(b) shows the Old Faithful eruption lengths as two bulges (§4.2, p. 183). With the density estimate come its settings. On the 272 eruptions, a Gaussian estimate at Scott's bandwidth of 0.372 minutes finds peaks at 1.99 and 4.36 minutes, and seaborn 0.13.2's default drawing range for violins, two bandwidths beyond the data (`cut=2`), extends the violin from 0.86 to 5.84 minutes, past the shortest and longest eruptions; `cut=0` limits it to the data (Waskom, `violinplot`).

A violin also hides the size of its group. Hintze and Nelson's implementation scales the density traces to the same maximum width, which they call a weakness because it "removes the visual impact of sample size" (§4.1, p. 183). Seaborn 0.13.2's default gives each violin the same area (`density_norm='area'`), so a group of five observations gets as full a violin as a group of five thousand; `density_norm='count'` makes the width proportional to the number of observations. Printing the group sizes beside the violins keeps them visible whichever scaling is used.

### Strip plots and swarm plots

A **strip plot** draws every observation as a point along the axis. The 272 eruption times take 126 distinct values, with up to 8 eruptions at one value, so drawn on one line many points would sit on top of each other; moving each a small random distance perpendicular to the axis, **jitter**, separates them. In the bottom-right panel of the figure the vertical position is uniform jitter from NumPy's `default_rng(645)` and carries no information. A **swarm plot** moves the points systematically instead, so that none overlap, which makes the outline of the swarm a rough density; seaborn's documentation notes that it "does not scale well to large numbers of observations" (Waskom, `swarmplot`). Both show the gap between the clusters, the exact values and the number of observations at once, and they make no smoothing choices. What they hide is detail under overplotting: the 5,444 heights take only 505 distinct values, up to 31 adults at one value, and drawn as points they merge into a band where a histogram or density estimate reads better ([[visualizing-multiple-features|Visualizing Data with Multiple Features]] counts the same effect in scatter plots). For moderate samples a box plot or violin with the points drawn over it lets the summary and the data behind it be compared.

## A categorical feature with many levels

Bar charts for a categorical feature are straightforward when it has a handful of categories ([[tables-and-graphs-for-data|Tables and Graphs for Data]] shows race and Hispanic origin and self-rated health). Many real categorical features have hundreds or thousands: product codes, diagnoses, zip codes, words. NHANES asks every participant whether they took a prescription medicine in the past 30 days and records each one named. Of the 5,533 examined adults, 3,235 (58.5%) reported at least one, for 12,699 reports in all, and the reports name 635 different generic drugs or combinations, plus three codes: 7 reports of a drug that could not be identified (55555), 24 refusals (77777) and 70 "don't know" (99999) (National Center for Health Statistics, 2020a). A bar chart with 635 bars cannot be read.

{{figure: drugs.svg | Prescription medicines reported by 5,533 NHANES adults. Left: the 20 most frequently reported of 635 names, sorted by count, in horizontal bars so that the names can be read; together they account for 43% of the 12,699 reports. Right: the cumulative share of reports covered by the most common names, on a logarithmic horizontal axis. Ten names cover 31% of reports, 29 cover half and 100 cover 77%; a long tail of rare names makes up the rest.}}

Four remedies make such a feature readable:

- **Sort by frequency.** Categorical variables "are often displayed in alphabetical ordering" (Wickham, 2010, §7, p. 25), which here says nothing: the first names alphabetically are two abacavir combinations and abatacept, reported between one and three times each. Sorted, the chart shows at once that atorvastatin (563 reports, 4.4% of all reports), metformin (547) and lisinopril (483) lead. Wickham lists alphabetical ordering among the problems a graphics "grammar checker" could detect, citing Wainer's name for it, "Alabama first!", and notes that ordering by a property of the data often makes the plot more useful.
- **Show the top $k$ and say what the rest are.** The 20 bars in the figure cover 42.9% of reports. A chart of the top 20 that does not say so invites the reader to assume it covers most of the data. A final bar labeled "all other 615 names" with its total, or a caption as here, keeps the denominator visible.
- **Describe the tail separately.** The cumulative share on the right answers questions a bar chart cannot: how many categories it takes to cover a given share (29 for half of all reports), and how long the tail is. Of the 635 names, 165 (26%) were reported exactly once. The [[term-statistics|term statistics]] of a news collection show a similar long tail for words in text.
- **Merge levels that mean the same thing, for the question asked.** The NHANES file lists a multi-ingredient product as its own entry: 112 of the 635 names contain a semicolon, such as "enalapril; hydrochlorothiazide", and they account for 914 reports. Counted as its own entry, hydrochlorothiazide is 11th, with 207 reports; credited with every product that contains it, it appears in 452 reports and is 5th of 587 ingredients. A question about products wants the first count and a question about exposure to a drug the second, and the bar chart shows whichever was computed without saying which.

Two practical points complete the picture. Horizontal bars leave room for long labels such as "hydrochlorothiazide" without rotating text. And special codes, here 55555, 77777 and 99999, are not categories of the variable; they are counted separately above, and [[cleaning-data|Cleaning Data]] treats such codes.

## Choosing a one-feature display

The table pairs each question with a display, what that display can hide, and the second look that reveals it.

| Question | Display | What it can hide | Second look |
|---|---|---|---|
| Peaks, skew, gaps? | KDE or histogram at two or three settings | a peak made or erased by the setting; mass outside the possible range | critical bandwidth; split by a suspected group |
| Orders of magnitude? | histogram on a log axis, labeled in original units | filled-in values merged into a bin; zeros | comment codes and documentation |
| Median, quartiles, extremes? | box plot | clusters inside one box | strip plot or histogram |
| Shape and summary, several groups | violin, or box plot with points | group size; curve past the data | printed counts; `cut=0` |
| Every value, small sample | strip plot with jitter, swarm plot | overplotting past a few hundred points | histogram |
| Share below a value? | empirical distribution function | shape | histogram |
| How common is each category? | bar chart sorted by frequency | the tail; merged or split levels; codes | cumulative share; counts by ingredient |

## Terms used on this page

- **Kernel density estimate (KDE):** the average of $n$ bumps (kernels) of width $h$ centered on the observations.
- **Bandwidth:** the width $h$ of the kernel; it sets how much the estimate smooths.
- **Scott's factor; Silverman's rule of thumb:** rules that set $h$ from the spread of the data and $n^{-1/5}$; "Silverman" means different rules in R and SciPy.
- **Critical bandwidth:** the smallest bandwidth at which a Gaussian kernel estimate has one mode (or at most $k$).
- **Detection limit:** the lowest concentration the assay can distinguish from a blank (0.15 mg/L for this CRP assay); NHANES fills results below it with the limit divided by $\sqrt{2}$.
- **Violin plot, strip plot, jitter, swarm plot:** a mirrored density estimate around a box plot; every point along an axis; random offsets that separate tied points; systematic offsets that prevent overlap.

## Worked problems

The problems extend the article on its own data: a proof the body cites, the cost and repair of a kernel estimate near a boundary, and a measurement of how much smoothing a peak survives. Their numbers are recomputed and asserted in the article's script.

**Problem 1 (when an equal mixture has two peaks).** Prove that a mixture of $N(\mu_1, \sigma^2)$ and $N(\mu_2, \sigma^2)$ in equal proportions has two modes if and only if $|\mu_1 - \mu_2| > 2\sigma$, and one mode otherwise, and apply the result to the NHANES heights with the pooled standard deviation.

*Solution.* The mixture is symmetric about the midpoint, so it is bimodal exactly when the midpoint is a local minimum, and the sign of the derivative on one side settles that. Measure distance from the midpoint $m = (\mu_1 + \mu_2)/2$ in units of $\sigma$, and let $a = |\mu_2 - \mu_1|/(2\sigma)$, so the component means sit at $\pm a$. Up to a positive constant the density at $m + u\sigma$ is

$$g(u) = e^{-(u - a)^2/2} + e^{-(u + a)^2/2} = 2e^{-(u^2 + a^2)/2}\cosh(au).$$

It is symmetric in $u$, so it suffices to study $u > 0$. Differentiating,

$$g'(u) = 2e^{-(u^2 + a^2)/2}\big(a\sinh(au) - u\cosh(au)\big) = 2e^{-(u^2 + a^2)/2}\cosh(au)\,k(u), \qquad k(u) = a\tanh(au) - u.$$

The factor in front of $k$ is positive, so $g'$ has the sign of $k$. Now $k(0) = 0$, $k'(u) = a^2\operatorname{sech}^2(au) - 1$, and for $a > 0$, $k''(u) = -2a^3\operatorname{sech}^2(au)\tanh(au) < 0$ when $u > 0$, so $k$ is strictly concave on $u > 0$.

- If $a \le 1$: when $a = 0$, $k(u) = -u < 0$ directly. When $0 < a \le 1$, for $u > 0$, $\operatorname{sech}^2(au) < 1$, so $k'(u) < a^2 - 1 \le 0$ and $k(u) < k(0) = 0$. Then $g$ decreases on $u > 0$ and, by symmetry, increases on $u < 0$: a single mode at the midpoint.
- If $a > 1$: $k'(0) = a^2 - 1 > 0$, so $k > 0$ just to the right of 0, while $k(u) < a - u \le 0$ for $u \ge a$, because $\tanh < 1$. A strictly concave function that starts at 0, rises and later falls below 0 crosses zero exactly once on $u > 0$, at some $u^* \in (0, a)$. So $g$ increases on $(0, u^*)$ and decreases after it: two modes at $m \pm u^*\sigma$ and a local minimum at the midpoint.

Hence two modes if and only if $a > 1$, that is $|\mu_1 - \mu_2| > 2\sigma$. Schilling, Watkins and Watkins (2002, p. 224) prove the same theorem more briefly, from the curvature of the two components at the midpoint, using the fact, proved by Helguerro, that such a mixture has at most two modes; the argument above does not need that fact. The modes lie inside the component means: for $a = 1.2$ the equation $1.2\tanh(1.2u) = u$ gives $u^* = 1.001$.

For the heights, the difference is 13.77 cm and the pooled standard deviation 7.347 cm, so $a = 0.937 \le 1$ and the equal-weight mixture has one mode. Two modes would need a difference above $2 \times 7.347 = 14.69$ cm. The script confirms that $k$ has no positive value on $(0, 6]$ for $a = 0.937$, and has positive values for $a = 1.2$, and that the equal-weight mixture curve has one mode on a fine grid. The sample's actual proportions (48.3% men) and unequal standard deviations are covered by the $S(r)$ condition in the body, which gives the same verdict.

**Problem 2 (the mass a kernel estimate puts below zero, and two repairs).** Find a formula for the area of a Gaussian kernel estimate below zero, evaluate it for the 5,146 CRP values, and compare two repairs: Silverman's smaller bandwidth, and estimating on the log scale.

*Solution.* Each bump is a normal density with mean $x_i$ and standard deviation $h$, so its area below zero is $\Phi(-x_i/h)$, with $\Phi$ the standard normal distribution function, and

$$\int_{-\infty}^{0}\hat{f}_h(t)\,dt = \frac{1}{n}\sum_{i=1}^{n}\Phi\!\left(-\frac{x_i}{h}\right).$$

With Scott's bandwidth of 1.485 mg/L this is 0.1446. The terms show why: 2,158 of the 5,146 values (41.9%) lie within one bandwidth of zero, and each of them contributes more than $\Phi(-1) = 0.159$. Seaborn's default drawing range adds a visible tail as well, starting at $0.11 - 3 \times 1.4849 = -4.34$ mg/L.

Silverman's rule uses $\min(s, \mathrm{IQR}/1.34)$. For CRP the interquartile range is $4.48 - 0.88 = 3.60$, so $\mathrm{IQR}/1.34 = 2.69$, far below $s = 8.20$, and the bandwidth falls to 0.438 mg/L. The mass below zero falls to 3.15%, smaller but not zero: every bump of a Gaussian kernel puts $\Phi(-x_i/h) > 0$ below zero, at any bandwidth.

The log scale removes it; transforming the data is one of the approaches Silverman (1986, §2.10) describes for data on the positive half-line. Let $g$ be the kernel estimate of $y = \log_{10} x$. By the change of variables $y = \log_{10} x$, with $dy = dx/(x\ln 10)$, the density of $x$ is $f(x) = g(\log_{10} x)/(x \ln 10)$ for $x > 0$ and zero otherwise. It has area 1 because $g$ does (the script integrates it numerically over 0.001 to 3,162 mg/L and gets 1.0000) and puts nothing at or below zero. With Scott's bandwidth on the log scale, 0.0882 decades, each bump spans a factor of $10^{0.08824} = 1.23$ either side of its observation, so the smoothing is relative rather than absolute: narrow near 0.2 mg/L and wide near 100. Only 0.12% of the back-transformed estimate lies below the smallest recorded value of 0.11 mg/L. What this repair still hides is the detection limit: 0.32% of the estimate lies below 0.15 mg/L, and 0.20% between 0.11 and 0.15 mg/L, where the assay reported no value; the estimate has spread the 12 filled-in values, 0.23% of the data, into a smooth tail of concentrations nobody measured.

**Problem 3 (how much smoothing a peak survives).** For the heights and for the Old Faithful eruptions, find the **critical bandwidth**, the smallest bandwidth at which the Gaussian kernel estimate has a single mode, and compare it with Scott's bandwidth.

*Solution.* The method is bisection between a bandwidth with two modes and one with one, counting local maxima on a fine grid (0.025 cm for heights, 0.002 minutes for eruptions). Bisection needs the number of modes to fall as the bandwidth grows. For the Gaussian kernel, Ameijeiras-Alonso et al. (2018, §2) state that the number of modes is monotone in $h$, citing Silverman (1981); the script also checked it on these data, along 75 bandwidths for the heights and 59 for the eruptions, and the count never increases.

| Data | Scott's bandwidth | Critical bandwidth | Ratio |
|---|---|---|---|
| Heights (cm) | 1.802 | 1.27 | 0.71 |
| Eruptions (min) | 0.372 | 0.83 | 2.2 |

The bump at 171 cm vanishes at 71% of the rule-of-thumb bandwidth, so it exists only in estimates rougher than the default. The two eruption clusters survive smoothing at more than twice the default. The critical bandwidth turns "persists over a range of reasonable bandwidths" into a number. It can still hide two things: a mode narrower than the grid's spacing, and whether a surviving mode is more than sampling noise, which only a test or new data can settle.

## What a one-feature display can be trusted to show

Every display on this page is an estimate or a summary with settings, and on these data four of them hid something: a bandwidth made or removed a peak in the heights, a linear axis hid filled-in values and a gap in C-reactive protein, a box plot hid the two clusters of the Old Faithful eruptions, and a top-20 bar chart hid the tail and the choice of how to count combination products. In each case a second display or a computation with a different blind spot showed what the first had hidden, and the second looks had blind spots of their own: a coarser bin, a subgroup nobody thought to split by, sampling noise. A feature seen in one display is a lead. The two eruption clusters appeared in every display but the box plot and survived twice the default smoothing; the bump at 171 cm survived none of the checks applied to it; the filled-in CRP values are confirmed by the survey's own documentation, and the thin stretch just above the assay's 20 mg/L measurement limit remains a lead whose cause is unknown.

[[visualizing-multiple-features|Visualizing Data with Multiple Features]] adds the second and further variables, where a correlation of 0.035 among 5,232 adults hides a curve in diastolic pressure against age and a correlation of $-0.194$ between HDL cholesterol and height nearly vanishes within each sex. [[exploratory-data-analysis|Performing Exploratory Data Analysis]] runs these displays as one routine over the whole NHANES table. [[selective-inference|Selective Inference and the Garden of Forking Paths]] measures what choosing a result after seeing the data does to its p-value and interval, the reason a pattern found by looking needs confirmation. The definitions of the basic displays stay in [[tables-and-graphs-for-data|Tables and Graphs for Data]].

## In Python

```python
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

# adults: the NHANES table; eruptions: the 272 eruption times; drugs: one row per reported medicine
height = adults["height"].dropna().to_numpy()       # 5,444 heights (cm)
kde = stats.gaussian_kde(height)                    # Scott's factor: bandwidth = s * n**(-1/5)
bw = kde.factor * height.std(ddof=1)                # 1.802 cm
half = stats.gaussian_kde(height, bw_method=kde.factor / 2)
t = np.linspace(130, 205, 1501)
f = half(t)
n_peaks = ((f[1:-1] > f[:-2]) & (f[1:-1] > f[2:])).sum()   # 2 at half of Scott's bandwidth

crp = adults["crp"].dropna().to_numpy()             # 5,146 values (mg/L)
h_crp = crp.std(ddof=1) * len(crp) ** (-1 / 5)
below_zero = stats.norm.cdf(-crp / h_crp).mean()    # 0.1446 of the estimate's area
edges = np.logspace(np.log10(0.1), np.log10(200), 34)   # bins of equal ratio
fig, (ax1, ax2) = plt.subplots(1, 2)
ax1.hist(crp, bins=edges)
ax1.set_xscale("log")

jitter = np.random.default_rng(645).uniform(-0.18, 0.18, len(eruptions))
ax2.scatter(eruptions, jitter, s=8)                 # strip plot; the vertical position means nothing

coded = drugs["drug"].isin(["55555", "77777", "99999"])
counts = drugs.loc[~coded, "drug"].value_counts()   # 635 names, most reported first
share = counts.cumsum() / len(drugs)                # cumulative share of all 12,699 reports
ingredients = drugs.loc[~coded, "drug"].str.split("; ").explode().value_counts()  # 587 ingredients
```

The block was run on the tables built by `tools/experiments/data-science/exploredata.py` (`adults()` and `rx_drugs()`) and `dsdata.py` (`faithful()`), and gives the values in its comments. In seaborn 0.13.2 (documentation checked 27 December 2026; seaborn was not run here), `kdeplot` uses Scott's factor, draws three bandwidths past the data (`cut=3`) and with `hue` scales each group's curve by its share of the observations (`common_norm=True`), so that the areas show group sizes, as in the right panel of the first figure; `bw_adjust=0.5` halves the bandwidth. `violinplot` draws two bandwidths past the data (`cut=2`) and gives each violin the same area (`density_norm='area'`). The figures are drawn by `tools/figures/visualizing-one-feature.py` from the script's output.

## References

- Ameijeiras-Alonso, J., Crujeiras, R. M., and Rodríguez-Casal, A. (2018). multimode: An R package for mode assessment. arXiv:1803.00472v1. Authors' preprint. https://arxiv.org/abs/1803.00472
- Hall, P., and York, M. (2001). On the calibration of Silverman's test for multimodality. *Statistica Sinica*, 11, 515–536. Cited from Ameijeiras-Alonso et al. (2018).
- Hintze, J. L., and Nelson, R. D. (1998). Violin plots: A box plot-density trace synergism. *The American Statistician*, 52(2), 181–184.
- National Center for Health Statistics (2020a). *National Health and Nutrition Examination Survey 2017–2018 Data Documentation, Codebook, and Frequencies*: Prescription Medications (RXQ_RX_J). Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/RXQ_RX_J.htm
- National Center for Health Statistics (2020b). *National Health and Nutrition Examination Survey 2017–2018*: Demographics (DEMO_J), Body Measures (BMX_J), High-Sensitivity C-Reactive Protein (HSCRP_J) and Prescription Medications (RXQ_RX_J) data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- National Center for Health Statistics (2020c). *Laboratory Procedure Manual: High Sensitivity C-Reactive Protein (hs-CRP)* (NHANES 2017–2018; February 2020). Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/data/nhanes/public/2017/labmethods/HSCRP-J-MET-508.pdf
- Parzen, E. (1962). On estimation of a probability density function and mode. *The Annals of Mathematical Statistics*, 33(3), 1065–1076. Cited from Ameijeiras-Alonso et al. (2018).
- R Core Team. `bandwidth` (bandwidth selectors for kernel density estimation), documentation of the R package stats, R-devel (accessed 27 December 2026). https://stat.ethz.ch/R-manual/R-devel/library/stats/html/bandwidth.html
- Rosenblatt, M. (1956). Remarks on some nonparametric estimates of a density function. *The Annals of Mathematical Statistics*, 27(3), 832–837. Cited from Silverman (1986).
- Schilling, M. F., Watkins, A. E., and Watkins, W. (2002). Is human height bimodal? *The American Statistician*, 56(3), 223–229.
- SciPy developers. `scipy.stats.gaussian_kde`, documentation for version 1.15.2 (checked 27 December 2026). https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.stats.gaussian_kde.html
- Silverman, B. W. (1981). Using kernel density estimates to investigate multimodality. *Journal of the Royal Statistical Society, Series B*, 43(1), 97–99. Cited from Ameijeiras-Alonso et al. (2018).
- Silverman, B. W. (1986). *Density Estimation for Statistics and Data Analysis*. Chapman and Hall. Chapters 1 and 2 consulted; equation 3.31 cited from R Core Team.
- Waskom, M. L. `seaborn.kdeplot`, `seaborn.violinplot`, `seaborn.stripplot` and `seaborn.swarmplot`, documentation for version 0.13.2 (checked 27 December 2026). https://seaborn.pydata.org/generated/seaborn.kdeplot.html
- Wickham, H. (2010). A layered grammar of graphics. *Journal of Computational and Graphical Statistics*, 19(1), 3–28.
