---
title: Best Practices for Visualizing Data
summary: What makes a chart accurate to read, and the check that exposes what each display hides. Cleveland and McGill's 1984 ranking of perceptual tasks and their experiments, with Heer and Bostock's 2010 replication; NHANES blood pressure shares as a pie, stacked bars and a dot chart; honest axes; drawing the data; data-ink and the evidence on embellishment; color scales measured for lightness along jet and viridis; color pairs and five palettes simulated for color-vision deficiency and reduced to lightness. Worked problems compute a color difference by hand, show why a blue and orange pair merges in grayscale, and find two values jet prints as one gray.
tags: data science, data visualization, graphical perception, Cleveland and McGill, pie chart, stacked bar chart, dot chart, color maps, color vision deficiency, data-ink, Anscombe's quartet
parent: data-exploration
---

A chart is read most accurately when it asks for positions along a common scale. In Cleveland and McGill's (1984) two experiments (51 usable subjects each), position judgments were 1.4 to 2.5 times as accurate as length judgments and 1.96 times as accurate as angle judgments on pies, by their log error; Heer and Bostock's (2010) replication kept position ahead of length but did not find angle worse than length. On NHANES 2017–2018 blood pressure categories, for adults aged 40 to 59 a pie shows the 2.34-point gap between stage 1 and stage 2 as 8.4 degrees, and across three age groups stacked bars shift the elevated segment's base by 45.6 points while its length changes by 5.0; a dot chart shows both. Jet's lightness peaks at 95.9 and falls to 25.4, so two values share a gray; viridis rises at every step. Simulated deuteranopia takes matplotlib's red and green from $\Delta E^*_{ab} = 119.8$ to 7.3; this site's blue and orange, which survive it, differ by only 1.88 in lightness. Limits: complete protanopia and deuteranopia only, the CIE 1976 difference, unweighted shares from one examination.

Among the 1,578 adults aged 40 to 59 examined in NHANES 2017–2018 whose blood pressure could be classified, 36.0% have measured pressure in the lowest of the four ranges of the 2017 American College of Cardiology and American Heart Association guideline (here called normal), 14.5% in the second (elevated), 25.9% in the third (stage 1) and 23.6% in the highest (stage 2). Drawn as a pie, the two hypertension slices differ by 2.34 points of 100, which is 8.4 degrees of arc, and they start at different angles around the circle. Asked which slice is larger, a reader of the pie has little to go on. Drawn as four dots along one axis, the same shares show their order at once, and the 2.34-point gap is a visible distance between two marks. The data did not change. The judgment the chart asks of its reader did.

**Graphical perception**, the term Heer and Bostock (2010) take from Cleveland, is the ability of viewers to interpret the visual encodings of a graph and so decode the information in it: whatever a chart looks like, a reader who wants a number from it must compare positions, lengths, angles, areas or shades. Some of these comparisons are made more accurately than others, so the choice of encoding decides which differences in the data reach the reader and which are lost. Every rule below follows from that, and so does every check: a second display or a computation that recovers what the first one hid, which can itself hide something else.

This page assumes the displays defined in [[tables-and-graphs-for-data|Tables and Graphs for Data]], which also works through the truncated bar axis on NHANES data, and the drawing commands of [[matplotlib|The matplotlib Package]]. It is the collection's home of the perceptual ranking of chart encodings, of color scales measured by their lightness, and of simulated color-vision deficiency. It follows Cleveland and McGill (1984, §§2–6), Heer and Bostock (2010), Machado, Oliveira and Fernandes (2009) and the matplotlib documentation on choosing colormaps. Numbers not credited to a source or another page are computed by `tools/experiments/data-science/data-visualization-best-practices.py` in the site's repository, run on 27 December 2026 with Python 3.13.5, matplotlib 3.10.1, NumPy 2.2.5 and pandas 2.2.3, on the NHANES adults built by `exploredata.py`.

## Graphical perception: the judgments a chart asks for

### Ten elementary perceptual tasks

Cleveland and McGill (1984, §2, p. 532) listed ten **elementary perceptual tasks**, the visual judgments a reader performs to extract quantitative values from a graph: position along a common scale, position along nonaligned scales, length, direction, angle, area, volume, curvature, shading and color saturation. They left color hue and texture off the list because neither has "an unambiguous single method of ordering from small to large", and suggested that both might be better for encoding categories than quantities. They then hypothesized an ordering of the tasks from most to least accurate (§3, p. 536):

1. Position along a common scale
2. Positions along nonaligned scales
3. Length, direction, angle
4. Area
5. Volume, curvature
6. Shading, color saturation

The ordering rests, in the authors' words, on "our own reasoning and experimentation with various graph forms, results of psychophysical experiments, and the theory of psychophysics" (p. 537). Two of their reasons show its logic. The power law of psychophysics relates a perceived magnitude $p$ to an actual magnitude $a$ by $p = k a^{\alpha}$; in the experiments Baird (1970) reviewed, $\alpha$ tends to be close to 1 for length, smaller for area and smaller still for volume (Cleveland and McGill, 1984, pp. 537–538, citing Baird). With $\alpha < 1$, a ratio of two areas is perceived as $(a_1/a_2)^{\alpha}$, smaller than it is, so a circle twice the area of another tends to look less than twice as large. Position along nonaligned scales ranks above length because a scale or frame adds cues: in a framed bar, the unfilled part of the frame is short when the bar is long, and a difference between two short lengths is easier to detect than the same difference between two long ones, by Weber's law (p. 538). Ranks 3, 5 and 6 hold more than one task because "at the moment there is not enough information to separate the ties" (p. 537). The authors also limit what the ordering is about. It ranks the accuracy of extracting quantities; they do not claim that conveying numbers precisely is the primary purpose of a graph, and their premise is that more accurate judgments raise the chance of perceiving patterns correctly (§3, pp. 535–536).

### What the two experiments measured

Cleveland and McGill (1984, §4) tested parts of the ordering in two experiments with printed charts. In the position-length experiment, 55 subjects judged pairs of marked values on grouped and divided bar charts drawn five ways: three that allowed a judgment of position along a common scale and two (divided, or stacked, bars) that required a judgment of length. For each chart they wrote down what percentage the smaller value was of the larger, after an instruction to make "a quick visual judgment and not try to make precise measurements" (§4.2, p. 539). In the position-angle experiment, 54 subjects judged ten sets of five values, each drawn as a pie chart and as a bar chart, stating what percentage each value was of the largest. After removing subjects who had not followed the instructions (four and three), 51 remained in each experiment. They came from two groups, women without technical experience and a mixed group with technical training, and the authors detected no difference in accuracy between the groups (§4.3, p. 539). Accuracy was the log error $\log_2(|\text{judged percent} - \text{true percent}| + 1/8)$, where the $1/8$ keeps a perfect judgment from giving minus infinity, summarized by the midmean (the mean of the middle half) over subjects for each judgment.

The results agreed with the ordering (§4.3–4.4, pp. 540–543):

- In the position-length experiment, the mean log errors of the two length types exceeded those of the three position types by 0.51 to 1.32 log units, factors of 1.4 to 2.5. Bootstrap simultaneous intervals over subjects found every pair of the five types significantly different at the 0.05 level except two of the position types.
- In the position-angle experiment, angle judgments on the pies had a mean log error 0.97 units above position judgments on the bars, a factor of 1.96, with a 95% bootstrap interval of 0.79 to 1.15 units; the pie was more accurate on average in only 3 of the 40 judged ratios.
- Large errors (log error above 4) were 136 of 2,550 judgments in the first experiment, 78% of them length judgments, and 219 of 4,080 in the second, 88% of them angle judgments.
- Length and angle judgments were biased downward in the middle of the range; the authors' summary puts it at true percentages "in the range of 25-50" (§4.5, p. 544).

One result revised the theory. Among the three position types, error grew as the two marked values sat farther apart across the axis, 0 cm, 2.8 cm and 5.6 cm apart for the three types, and the authors suggested treating position as a continuum of tasks whose accuracy falls with that distance (§6, p. 552), although the second and third position types did not differ significantly. The authors also name the main threat to all of this: asking people to record judgments may make them judge differently from the way they read graphs in everyday use, which they tried to limit by asking for quick judgments and omitting tick marks (§6, p. 553). The two experiments used different task formats, so their factors are not comparable with each other: the paper itself warns against comparing the means of the first experiment with those of the second (p. 541).

### The replication

Heer and Bostock (2010) repeated the position-length experiment on Amazon's Mechanical Turk, copying the number, values and look of the original charts at 380 by 380 pixels, with 50 paid subjects per chart, the same "quick visual judgment" task and the same log error (Experiment 1A). They added a pie chart and a bubble chart in the same task format, so that, unlike in the original, angle and circular area could be compared with length directly. The ranking of the five original judgment types was preserved, and "position encoding still significantly outperformed length encoding"; for the two new types the results matched the prediction that area does worse than angle and both significantly worse than position. Theory also suggests that angle should do worse than length, "but the results do not support this" (Experiment 1A, Results). In their Figure 4 the pie's mean log error falls between those of the two length types (the site's reading of the plot). The replication traded control for scale: the authors note that crowdsourced subjects' displays, lighting and viewing distance were not controlled (Introduction).

{{figure: perception.svg | The same blood pressure categories of NHANES adults, three ways. Left: a pie for ages 40 to 59; stage 1 (25.9%) and stage 2 (23.6%) must be compared by angle and area. Middle: stacked bars for three age groups; only the bottom segment (normal, from 0) and the top segment (stage 2, up to 100%) share a common baseline, and the middle segments must be compared by length. Right: a dot chart of the same shares; every comparison, within and across age groups, is a judgment of position along one scale.}}

## Pies, stacked bars and dot charts on the same shares

The figure applies the ordering to the blood pressure categories of 5,232 NHANES 2017–2018 adults: 1,742 aged 18 to 39, 1,578 aged 40 to 59 and 1,912 aged 60 and over (NHANES records ages from 80 up as 80; National Center for Health Statistics, 2020). Each adult's systolic and diastolic pressure is the mean of those of the first three readings in the blood pressure file that were taken, with diastolic readings of zero set aside, and the 5,232 are those with both a systolic and a usable diastolic mean ([[introduction-to-data-wrangling|Introduction to Data Wrangling]] follows the counts). A category is assigned from the four ranges that, according to Muntner et al. (2018, Methods), represent the blood pressure stages of the 2017 guideline (Whelton et al., 2018): below 120 systolic and 80 diastolic mm Hg, 120 to 129 with diastolic below 80, 130 to 139 or 80 to 89, and at least 140 or 90, with the higher category when the two pressures disagree. This page labels the four normal, elevated, stage 1 and stage 2. These are categories of the pressure measured at one examination, not diagnoses: the guideline bases a person's blood pressure on readings at two or more visits, and NHANES measures once (Muntner et al., 2018). The shares are counts of the examined adults, not weighted to the US population, and people taking blood pressure medication are classified by their measured pressure like everyone else.

| Age group | Adults | Normal | Elevated | Stage 1 | Stage 2 |
|---|---|---|---|---|---|
| 18–39 | 1,742 | 65.6% | 13.4% | 15.3% | 5.7% |
| 40–59 | 1,578 | 36.0% | 14.5% | 25.9% | 23.6% |
| 60 and over | 1,912 | 20.0% | 18.4% | 21.9% | 39.7% |

The pie asks for angles: within ages 40 to 59 the two hypertension slices differ by 2.34 points of 100, 8.4 degrees of arc. The stacked bars do well for normal pressure, whose segment starts at zero in every bar, and for stage 2, whose segment ends at 100%. The middle segments float. Elevated pressure rises from 13.4% to 14.5% to 18.4% across the three age groups, a change of 5.0 points in the segment's length, while the segment's base, which sits on top of the normal share, falls by 45.6 points from the youngest group to the oldest. A reader comparing the three segments must compare lengths that do not share a baseline, the task the position-length experiment found 1.4 to 2.5 times less accurate. The dot chart places every share on one axis: normal pressure falls from 65.6% to 36.0% to 20.0% across the age groups, stage 2 rises from 5.7% to 23.6% to 39.7%, and the 5.0-point rise in elevated pressure is a distance along the same scale as the large changes. These are descriptions of the examined adults by age group; no test was run on them here.

Cleveland and McGill (1984, §5.1, p. 545) proposed dot charts, and grouped dot charts, as replacements for pies and divided bar charts. None of this forbids a pie or a stacked bar. A pie with two or three slices answers "about what share of the whole?", and a stacked bar shows totals with their parts. The rule the experiments support is narrower: put the comparison the reader most needs on a common scale. In a stacked bar, that means putting the most important category at the bottom, where every bar gives it the same baseline.

## Axes that keep their encoding

A chart is a set of encoding rules, and it misleads when it breaks its own rules. [[tables-and-graphs-for-data|Tables and Graphs for Data]] works through the first three cases below on NHANES data; the rest follow from the same idea.

- **Bars start at zero.** A bar encodes a value by its length, so the length must be measured from zero. A bar chart of hypertension in 58.6% of men and 51.1% of women, with the axis starting at 50%, draws bars in a ratio of 7.9 to 1 for proportions in a ratio of 1.15 ([[tables-and-graphs-for-data|Tables and Graphs for Data]]). Points and lines encode by position and may use an axis that leaves out zero.
- **No unearned dimensions.** Three-dimensional bars and pies, and icons scaled in both height and width, add depth and area that stand for no value, and area and volume sit low in the perceptual ordering.
- **One scale per axis.** Two vertical scales on one chart can each be stretched and shifted independently, so any two series can be made to appear to move together. Two panels with their own axes, one above the other, show the same data without the implied comparison.
- **Direction stated.** An axis drawn with larger values lower or further left reverses how every mark on it is read; it needs a reason (depth below a surface, a rank where 1 is best) and a label that says so.
- **Scale changes labeled.** A logarithmic axis turns equal ratios into equal distances; it is often the right choice ([[visualizing-one-feature|Visualizing Data with One Feature]]), labeled in original units at evenly spaced ratios so that a reader knows what equal distances mean.
- **Aspect ratio chosen.** The drawn slope of a line depends on the chart's width and height as much as on the data. Cleveland, McGill and McGill (1988) found that viewers judge the ratio of the slopes of two adjacent segments most accurately when the angle between the segments is largest, which for two segments happens when their mean orientation is 45 degrees, and Cleveland (1993) proposed "banking to 45": choosing the aspect ratio so that the average absolute orientation of the line segments is 45 degrees (both cited from Heer and Agrawala, 2006, §2). Heer and Agrawala (2006, Figure 1) show the limit of a single choice: banking a monthly carbon dioxide series reveals the shape of each yearly cycle and hides the bend in the long-term trend, which a narrower chart shows.

## Draw the data, not only its summary

Summary statistics can agree while the data behind them differ. Anscombe (1973, §3) built four fictitious sets of eleven points for which a regression program prints the same output (means 9.0 and 7.5, the line $y = 3 + 0.5x$, $R^2 = 0.667$), and whose plots show a line, a smooth curve, a line with one point far from it, and a slope that rests on a single observation; [[introduction-to-regression|Introduction to Regression]] draws the four and recomputes their summaries, which agree to about two decimal places, and [[linear-regression-assumptions|Linear Regression Assumptions]] reads their residual plots. Other pages meet the same failure on real data. A box plot of the 272 Old Faithful eruptions shows one wide box, while 92 eruptions lasted 2.5 minutes or less, 168 lasted 3.5 or more and only 12 fell between ([[visualizing-one-feature|Visualizing Data with One Feature]]). The Pearson correlation of diastolic pressure with age among NHANES adults is 0.035, while the mean diastolic pressure rises from 63.8 mm Hg among those under 20 to 77.7 in their fifties and falls to 67.4 among those 70 and over ([[visualizing-multiple-features|Visualizing Data with Multiple Features]]). The correlation of HDL cholesterol with height is −0.194 over all adults and 0.006 among men and 0.035 among women; the same page traces the pooled value to the difference between the sexes, women being shorter on average with a higher mean HDL (57.75 against 48.20 mg/dL).

The practical consequence: where the number of observations allows, draw the observations and not only their summary, points over a box plot or individual values beside a mean and its error bar. A bar chart of group means hides how many observations each mean rests on and how widely they vary, and a reader needs both to judge a difference. A summary that reaches a report or a dashboard before anyone has plotted the data behind it has not been checked against them.

## Ink that encodes nothing

Tufte (1983) defined **data-ink** as "the non-erasable core of a graphic, the non-redundant ink arranged in response to variation in the numbers represented", and the **data-ink ratio** as data-ink divided by the total ink of a graphic, and proposed maximizing it; he also allowed a place for "complexity, structure, density, and even beauty" (both cited from Parsons and Shukla, 2020, §2). The ratio is a design principle, not an experimental result, and the evidence on it is mixed. Bateman et al. (2010) showed 20 participants recruited at a university fourteen charts, each in an embellished version by the designer Nigel Holmes or in a plain version of the same data. They found no difference in how accurately participants described the two kinds, and significantly better recall of the embellished charts after a gap of two to three weeks (12 to 22 days, ten participants in that group, one-tailed t-tests). A failure to find a difference among 20 people does not show the two equal, and Parsons and Shukla (2020, §2.1) note concerns raised about the study's method; Bateman et al. themselves are "cautious about recommending that all charts be produced in this style".

What survives the debate is a narrower rule: remove ink that competes with the data and helps no reading, such as heavy grids, hatched fills, three-dimensional effects and saturated backgrounds, and keep the non-data ink that helps: light gridlines to read values off, tick labels that anchor the scale, a caption that says what to look for. Several related habits remove work from the reader:

- **Label directly.** A label beside a line or a group saves matching colors to a legend and back, which Okabe and Ito (2008) single out as hard for readers with color-vision deficiency: "label elements of the graph on the graph itself rather than making a separate color-coded key". A legend is unavoidable when marks are too dense to label, and then it lists entries in the order they appear in the chart.
- **Encode consistently.** A category drawn as dark squares in one chart of an analysis is dark squares in every chart of it, so that the reader learns the mapping once.
- **Sort categories by something meaningful,** usually their value, unless the categories have an order of their own, which is kept ([[visualizing-one-feature|Visualizing Data with One Feature]] sorts 635 medicine names by frequency).
- **Title and caption say what the chart shows and what to notice,** with units on every axis.
- **Fit the display to the reader.** A violin plot or a parallel coordinates plot may summarize best for an analyst and stop a general reader; a dot chart with a sentence of explanation often serves the second better (the site's practice, not a measured result).

## Color

Color scales come in kinds that match the data. The matplotlib documentation (version 3.11.2, "Classes of colormaps") names four: **sequential** scales change in lightness, often in one hue, for ordered data; **diverging** scales change in lightness and saturation away from an unsaturated middle color, for data with a critical middle value such as zero; **cyclic** scales meet at their ends, for values that wrap around, such as wind direction or time of day; and **qualitative** palettes, for data with no order. Cleveland and McGill's exclusion of hue from their list of quantitative tasks, because hue has no order from small to large, gives the reason qualitative palettes vary hue and the others vary lightness.

### Lightness carries order

A color scale for ordered data should change monotonically in lightness. The matplotlib documentation (Overview) gives the reason: "Researchers have found that the human brain perceives changes in the lightness parameter as changes in the data much better than, for example, changes in hue." Lightness can be measured. CIELAB, a color space of the International Commission on Illumination (CIE), has a lightness coordinate $L^*$ from 0 (black) to 100 (white), a red-green coordinate $a^*$ and a yellow-blue coordinate $b^*$; Crameri, Shephard and Heron (2020, Methods) describe it as a "perceptually uniform rectangular coordinate system" and name a later space, CIECAM02-UCS, "the current gold standard to describe how we perceive colour and colour differences". The script computes CIELAB from sRGB with the D65 white point; the documentation's own lightness plots use CAM02-UCS.

{{figure: colormaps.svg | CIELAB lightness L* along five of matplotlib's color maps, computed at 256 points. Jet rises from 12.9 to a peak of 95.9 at 0.64 of the way along and falls back to 25.4, so low and high values end up similarly dark and the brightest band, yellow, sits at an arbitrary value. The hsv map is cyclic and rises and falls several times. Viridis and cividis rise steadily, from 14.9 and 13.9 to 90.9 and 91.2, as a grayscale does from 0 to 100.}}

Measured at 256 points, the rainbow map jet hides order. Its lightness rises from 12.9 at the low end to 95.9 at 64% of the way along, at the yellow band, and falls to 25.4 at the high end, with three reversals of direction in all; hsv has five. Values near the bottom and near the top are therefore similarly dark, the brightest color marks a value with no special meaning, and equal steps in the data change lightness by unequal amounts (Worked problem 3 finds two values that jet prints as one gray). Viridis rises from 14.9 to 90.9 and cividis from 13.9 to 91.2, with no reversal. A diverging map is meant to reverse once, at its middle: measured the same way, `RdBu` is lightest at the center, 97.1, and darkens to 20.0 and 20.1 at its two ends, and `coolwarm` peaks at 88.0 and falls to 37.7 at both ends, each with that one reversal and no other. Lightness then carries the distance from the middle value, and hue tells the two sides apart. Rainbow maps were once the default in common software, "e.g., MatLab, Paraview, VisAd, IrisExplorer" (Crameri et al., 2020, opening section). Crameri et al. (2020, Figs. 1 and 2) color known images (a photograph, the Earth from space, an apple) with jet and with a uniform map to show the distortion, and show jet beside uniform maps under simulated color-vision deficiency and in grayscale. The matplotlib documentation ("Grayscale conversion") warns that maps such as jet and hsv "change from darker to lighter and back to darker grey throughout the colormap", which "would make it impossible for a viewer to interpret the information in a plot once it is printed in grayscale". The lightness profile is the check that exposes this; it says nothing about whether the colors of a map stay apart for a reader who lacks one kind of cone, which the next check does.

### Color-vision deficiency

Crameri et al. (2020, opening section) give "the general estimate" that 8% of men and 0.5% of women worldwide have a color-vision deficiency, lower and "almost" disappearing in populations of sub-Saharan Africa and likely higher in populations such as Scandinavia's. Machado, Oliveira and Fernandes (2009, Table 1) give red-green deficiency in 7.9% of Caucasian, 4.2% of Asian and 2.6% of African men, and 0.42%, 0.58% and 0.54% of women; both papers cite earlier compilations, and their figures for Africa differ. The commonest forms involve the L and M cones: in protanopia and deuteranopia one type of cone photopigment is lacking, and in the milder anomalous forms the sensitivity of one is shifted (Machado et al., 2009, §1, §4.1 and §4.2).

Machado et al. (2009, §4.3) model these conditions with one matrix per deficiency and severity, mapping a color's red, green and blue components to the color a person with the deficiency perceives; on the authors' page of precomputed matrices, severity 1.0 is dichromacy. The script applies their severity-1.0 matrices for protanopia and deuteranopia (from the authors' table of matrices) to linear RGB, before the gamma encoding of sRGB, as the colorspacious library does (version 1.1.2, `conversion.py`, checked 27 December 2026); neither the paper nor the matrix page states which encoding the matrices expect. It measures the difference between the two colors of a pair as the Euclidean distance in CIELAB, the CIE 1976 difference $\Delta E^*_{ab}$.

{{figure: cvd.svg | Four pairs of colors as seen with normal color vision, simulated for protanopia and deuteranopia (Machado et al., 2009), and reduced to lightness alone. ΔE is the CIELAB distance between the two colors of a pair (for the last row, the difference in L*). Matplotlib's default red and green differ by 120 units, and by 7 under deuteranopia, when both become olive. Blue and orange stay distinct under both deficiencies, but this site's blue and orange have almost the same lightness and merge in grayscale.}}

Matplotlib's default red and green (`tab:red` and `tab:green`) differ by $\Delta E^*_{ab} = 119.8$ with normal vision, by 37.6 under simulated protanopia and by only 7.3 under deuteranopia, when both become muddy olive. Pure red and pure green fall from 170.6 to 27.8 under deuteranopia (65.9 under protanopia). Both blue and orange pairs tested survive: this site's blue and orange differ by 113.9 with normal vision, 97.3 under protanopia and 113.8 under deuteranopia, and the blue and vermilion of Okabe and Ito's (2008) palette by 114.6, 91.9 and 108.4. These numbers depend on the encoding convention. Applied directly to the gamma-encoded values, the same matrices leave the red and green 51.6 apart under protanopia and 17.9 under deuteranopia, and the site's blue and orange 94.2 and 108.8: the red-green pair loses most of its difference under either convention, by different amounts. Hence the standard advice, which the matplotlib documentation gives for colormaps ("avoiding colormaps with both red and green will avoid many problems in general") and Okabe and Ito (2008) for fluorescence micrographs ("do not use the combination of red and green"): do not distinguish categories by red against green alone.

The simulation is the check that exposes a red-green failure, and it is blind to a failure of lightness. The site's blue and orange have $L^* = 55.9$ and $54.1$, a WCAG contrast ratio of 1.07 (Worked problem 2), so in grayscale print, or for a reader with no color vision at all (the case Crameri et al., 2020, Fig. 2, represent by grayscale), they are the same gray. Matplotlib's red and green, which the simulation collapses, differ by 11.1 in lightness. Each check sees one loss of information and not the other.

### Palettes of eight colors, checked three ways

A palette has many pairs, and the check has to cover all of them. The table gives, for five palettes of eight colors, the closest pair under each simulation and the closest pair in lightness alone: this site's eight series colors, the first eight of matplotlib's `tab10`, Okabe and Ito's eight colors (the RGB values printed in their Fig. 16), and the first eight of seaborn's `deep` palette, which `set_theme` applies by default, and of its `colorblind` palette (seaborn 0.13.2, `palettes.py` and `rcmod.py`).

| Palette | Protanopia, closest pair ($\Delta E^*_{ab}$) | Deuteranopia, closest pair ($\Delta E^*_{ab}$) | Lightness, closest pair ($\lvert\Delta L^*\rvert$) |
|---|---|---|---|
| This site | blue, violet: 2.50 | aqua, magenta: 4.75 | orange, magenta: 0.45 |
| tab10, first eight | orange, green: 4.64 | green, red: 7.31 | blue, red: 1.14 |
| Okabe and Ito | sky blue, reddish purple: 20.66 | orange, yellow: 17.03 | orange, sky blue: 0.78 |
| seaborn `deep` | blue, purple: 2.73 | blue, purple: 8.58 | purple, brown: 0.59 |
| seaborn `colorblind` | green, brown: 12.78 | green, gray: 10.81 | purple, gray: 0.25 |

Okabe and Ito's palette keeps every pair at least 17.03 apart under both simulations, the most of the five; this site's palette and seaborn's default each have a pair under 3 under protanopia. In lightness alone, every one of the five has a pair within 1.14 of each other. The site's palette was chosen so that adjacent slots stay distinct and is used in order (the docstring of `tools/figures/wikifig.py`): the smallest difference between neighboring slots is 76.5 with normal vision, 27.6 under protanopia and 40.5 under deuteranopia. Since every palette tested has a pair that lightness alone barely separates (within 1.14 in $L^*$), the safe practice does not rest on color: use few colors, encode the same distinction redundantly by shape, line style or position, and label directly. Okabe and Ito (2008) give the same advice ("Show difference BOTH in color and shape"), and WCAG 2.2 (W3C, 2024) requires that color not be "the only visual means of conveying information" (success criterion 1.4.1, Level A).

These differences are $\Delta E^*_{ab}$, the simplest CIELAB distance; a newer formula such as CIEDE2000, or distances in CAM02-UCS, was not computed here and could reorder close pairs. The simulations cover complete protanopia and deuteranopia only: not the milder anomalous forms, not tritanopia, and not the variation between people that a single matrix cannot hold.

## A checklist

1. Put the most important comparison on a common scale: positions along one axis, bars from one baseline.
2. Start bars at zero; let points and lines use the range of the data.
3. Prefer sorted bars or dots to pies, and dots to stacked segments for comparing parts across groups.
4. Draw the data, not only summaries; state $n$.
5. Label axes with units, label scale changes, and label lines and groups directly.
6. Remove ink that encodes nothing; keep what helps reading.
7. Match the color scale to the data: sequential, diverging, cyclic or qualitative; for ordered data use one whose lightness changes in one direction at every step (for a diverging scale, in each direction away from the middle).
8. Do not rely on red against green, or on color alone; check every pair of colors under simulated color-vision deficiency and in grayscale, since each check misses what the other finds.

## Two common claims, made precise

**Example (lengths against angles).** A common summary says that studies consistently show lengths to be compared far more accurately than angles. The experiment most often cited for it, Cleveland and McGill (1984), compared position judgments with length judgments in one experiment and with angle judgments in another, with different task formats, so it does not compare lengths with angles directly, and the authors warn against comparing the two experiments' means (p. 541). Its ranking separates position from length as well as from angle, and the case for dot charts rests on that first separation. Heer and Bostock (2010), who put all three kinds of judgment in the same format, found position significantly more accurate than length and did not find angle less accurate than length.

**Example (default palettes and color-vision deficiency).** A default palette is sometimes assumed to be safe for color-vision deficiency. Seaborn's documentation (version 0.13.2) says its default has "the same ordering as the default matplotlib color palette, `"tab10"`", with colors "a bit less intense". The script finds that both carry the red-green failure: `tab10`'s green and red differ by 7.3 under simulated deuteranopia, and seaborn's `deep` green (`#55A868`) and red (`#C44E52`) fall from 88.1 to 9.6. A default is checked, not assumed safe; seaborn's separate `colorblind` palette raises the closest pair under the two simulations to 12.78 and 10.81 (table above), and still has a pair 0.25 apart in lightness.

## Worked problems

The problems take the color measurements apart: one difference computed by hand, the reason a pair can survive color-vision deficiency and still fail in grayscale, and the failure of jet stated as two values with one gray. The article's script asserts each number.

**Problem 1 (a color difference by hand).** Compute $\Delta E^*_{ab}$ between matplotlib's `tab:red` (`#d62728`) and `tab:green` (`#2ca02c`) from their hexadecimal codes, and say which coordinate carries the difference.

*Solution.* The conversion has four steps, each undoing one layer of how a screen color is stored.

1. *Hexadecimal to sRGB.* Each pair of hexadecimal digits is a value from 0 to 255; dividing by 255 gives red $(0.8392, 0.1529, 0.1569)$ and green $(0.1725, 0.6275, 0.1725)$.
2. *Remove the gamma encoding.* sRGB stores values on a piecewise curve, so each component $c$ becomes $c/12.92$ if $c \le 0.04045$ and $((c + 0.055)/1.055)^{2.4}$ otherwise (the curve WCAG 2.2 uses for relative luminance; W3C, 2024, glossary). Red becomes $(0.6724, 0.0203, 0.0212)$ and green $(0.0252, 0.3515, 0.0252)$. These linear values are proportional to light intensity.
3. *Linear RGB to XYZ.* A fixed matrix for the sRGB primaries and the D65 white point gives the tristimulus values. Its middle row, $Y = 0.2126R + 0.7152G + 0.0722B$, is the relative luminance of WCAG 2.2: 0.1590 for red and 0.2586 for green.
4. *XYZ to CIELAB.* Divide each coordinate by the white point's, apply $f(u) = u^{1/3}$ (with a linear piece near zero), and set $L^* = 116 f(Y) - 16$, $a^* = 500(f(X) - f(Y))$, $b^* = 200(f(Y) - f(Z))$. Red is $(46.8, 65.1, 44.4)$ and green $(57.9, -54.1, 48.7)$.

The differences are $\Delta L^* = -11.1$, $\Delta a^* = 119.2$ and $\Delta b^* = -4.3$, so $\Delta E^*_{ab} = \sqrt{11.1^2 + 119.2^2 + 4.3^2} = 119.8$ (rounded to one decimal from the unrounded coordinates). The $a^*$ axis, which runs from green to red, carries 99% of the squared difference. Under simulated deuteranopia that axis collapses: the two colors become $(52.0, -4.8, 49.6)$ and $(56.4, -4.6, 43.8)$, two olive colors 7.3 units apart. The pair was distinct almost only in the dimension the simulated reader lacks.

**Problem 2 (why blue and orange merge in grayscale).** The site's blue `#3987e5` and orange `#d95926` differ by $\Delta E^*_{ab} = 113.9$ and keep 97.3 and 113.8 under the two simulations. Show where that difference lies, and compute their WCAG contrast ratio.

*Solution.* In CIELAB the blue is $(55.94, 8.08, -54.48)$ and the orange $(54.07, 47.76, 52.32)$. The lightness difference is 1.88, and its square is 0.03% of $\Delta E^2$; the rest lies in $a^*$ and $b^*$, mostly in $b^*$, the yellow-blue axis, which the two simulations leave largely in place here (97.3 and 113.8). That is why the pair survives both. Grayscale keeps lightness only, and lightness is what the pair lacks. The WCAG contrast ratio measures the same thing on relative luminance $Y$, as $(Y_1 + 0.05)/(Y_2 + 0.05)$ with $Y_1$ the lighter: with $Y = 0.2385$ for blue and $0.2204$ for orange, the ratio is $(0.2385 + 0.05)/(0.2204 + 0.05) = 1.07$, against the ratio of at least 3 to 1 that WCAG 2.2 requires between parts of graphics needed to understand the content and the colors next to them (W3C, 2024, success criterion 1.4.11, Level AA). A pair robust to one loss of information is not robust to another, which is why the checklist asks for a redundant encoding by shape or position.

**Problem 3 (two values, one gray).** Find a value that the jet map prints with the same lightness as its top value, and compare how much lightness jet and viridis change over two intervals of the data of equal width.

*Solution.* Jet's lightness at the top of the scale, $t = 1$, is 25.4. On its way up from 12.9 at $t = 0$, jet first reaches 25.4 at $t = 0.069$, by interpolating between the 256 sampled points. A value 7% of the way along the scale and the maximum therefore print as the same gray; in color they are dark blue and dark red. Over $t \in [0, 0.3]$ jet's lightness rises by 56.0, and over $[0.35, 0.65]$, an interval of the same width, by only 10.6. Viridis changes by 24.5 and 22.2 over the same two intervals, and its lightness increases at every one of the 256 points, so no two of them share a gray.

## Each encoding decides which differences reach the reader

A chart is accurate for the comparisons it puts on a common scale and loses the others. Cleveland and McGill measured that loss for lengths and angles, and Heer and Bostock confirmed it for lengths; on one set of NHANES shares, the pie turned a 2.34-point gap into 8.4 degrees, the stacked bars hid a 5.0-point rise under a 45.6-point shift of its base, and the dot chart showed both. Color scales lose order the same way when their lightness reverses at values with no special meaning, as jet's does, and color pairs lose their difference when it lies in a dimension the reader lacks. Each check recovers one loss and misses another: the dot chart recovers the comparisons a pie hides, the lightness profile exposes jet, the simulation exposes red against green and passes a blue and orange that grayscale merges, and every one of the five palettes measured here has a pair within 1.14 of each other in lightness. So a chart is checked by more than one view, and a distinction that matters is carried by more than color.

[[data-visualization-tools|Tools for Visualizing Data]] turns to the software that draws charts and to the grammar of graphics, in which a pie is a stacked bar in polar coordinates. [[exploratory-data-analysis|Performing Exploratory Data Analysis]] puts these displays to work on the NHANES table, and [[visualizing-multiple-features|Visualizing Data with Multiple Features]] shows the correlations and overplotting that a single summary or scatter plot can hide.

## In Python

```python
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import colormaps

# a dot chart: every share on one axis, one marker shape per age group (counts from the NHANES table)
names = ["Normal", "Elevated", "Stage 1", "Stage 2"]
counts = {"18-39": [1142, 234, 267, 99], "40-59": [568, 229, 409, 372], "60+": [382, 352, 419, 759]}
fig, ax = plt.subplots()
for (group, c), marker in zip(counts.items(), ["o", "s", "^"]):
    share = 100 * np.array(c) / sum(c)
    ax.plot(share, range(len(names)), marker, linestyle="none", label=f"ages {group}")
ax.set_yticks(range(len(names)), names)
ax.set_xlim(0, 70)
ax.set_xlabel("Percent of age group")
ax.legend()

# CIELAB lightness (D65) along a colormap: does it rise at every step?
def lightness(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])          # relative luminance, white = 1
    f = np.where(y > (6 / 29) ** 3, np.cbrt(y), y / (3 * (6 / 29) ** 2) + 4 / 29)
    return 116 * f - 16

t = np.linspace(0, 1, 256)
for name in ["jet", "viridis"]:
    L = lightness(colormaps[name](t)[:, :3])
    print(name, round(L[0], 1), round(L.max(), 1), round(L[-1], 1), "rises everywhere:", bool(np.all(np.diff(L) > 0)))

# simulate complete deuteranopia (Machado et al., 2009, severity 1.0) on linear RGB
M_DEUT = np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
                   [-0.011820, 0.042940, 0.968881]])
def deuteranopia(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    out = np.clip(lin @ M_DEUT.T, 0, 1)
    return np.where(out <= 0.0031308, 12.92 * out, 1.055 * out ** (1 / 2.4) - 0.055)

print(deuteranopia(np.array([[214, 39, 40], [44, 160, 44]]) / 255))   # tab:red, tab:green: two olives

plt.imshow(np.random.default_rng(0).random((10, 10)), cmap="viridis")  # sequential: rising lightness
# seaborn: sns.set_palette("colorblind") sets the color cycle to its colorblind palette
```

Under matplotlib 3.10.1 the loop prints jet's lightness as 12.9, 95.9 and 25.4 and viridis's as 14.9, 90.9 and 90.9, and the simulation turns `tab:red` and `tab:green` into the olives `#8b7c1f` and `#968838`. The figures are drawn by `tools/figures/data-visualization-best-practices.py` from the script's output.

## References

- Anscombe, F. J. (1973). Graphs in statistical analysis. *The American Statistician*, 27(1), 17–21.
- Baird, J. C. (1970). *Psychophysical Analysis of Visual Space*. Pergamon Press. Cited from Cleveland and McGill (1984).
- Bateman, S., Mandryk, R. L., Gutwin, C., Genest, A., McDine, D., and Brooks, C. (2010). Useful junk? The effects of visual embellishment on comprehension and memorability of charts. In *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems (CHI '10)* (pp. 2573–2582). https://doi.org/10.1145/1753326.1753716
- Cleveland, W. S. (1993). *Visualizing Data*. Hobart Press. Cited from Heer and Agrawala (2006).
- Cleveland, W. S., McGill, M. E., and McGill, R. (1988). The shape parameter of a two-variable graph. *Journal of the American Statistical Association*, 83(402), 289–300. Cited from Heer and Agrawala (2006).
- Cleveland, W. S., and McGill, R. (1984). Graphical perception: Theory, experimentation, and application to the development of graphical methods. *Journal of the American Statistical Association*, 79(387), 531–554.
- Crameri, F., Shephard, G. E., and Heron, P. J. (2020). The misuse of colour in science communication. *Nature Communications*, 11, 5444. https://doi.org/10.1038/s41467-020-19160-7 Consulted in PubMed Central (PMC7595127).
- Heer, J., and Agrawala, M. (2006). Multi-scale banking to 45 degrees. *IEEE Transactions on Visualization and Computer Graphics*, 12(5), 701–708. Authors' copy.
- Heer, J., and Bostock, M. (2010). Crowdsourcing graphical perception: Using Mechanical Turk to assess visualization design. In *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems (CHI '10)* (pp. 203–212). https://doi.org/10.1145/1753326.1753357 Authors' copy.
- Machado, G. M., Oliveira, M. M., and Fernandes, L. A. F. (2009). A physiologically-based model for simulation of color vision deficiency. *IEEE Transactions on Visualization and Computer Graphics*, 15(6), 1291–1298. Simulation matrices at https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html
- matplotlib developers. Choosing colormaps in Matplotlib, documentation for version 3.11.2 (checked 27 December 2026). https://matplotlib.org/stable/users/explain/colors/colormaps.html
- Muntner, P., Carey, R. M., Gidding, S., Jones, D. W., Taler, S. J., Wright, J. T., Jr., and Whelton, P. K. (2018). Potential U.S. population impact of the 2017 American College of Cardiology/American Heart Association high blood pressure guideline. *Circulation*, 137(2), 109–118. https://doi.org/10.1161/CIRCULATIONAHA.117.032582 Consulted in PubMed Central (PMC5873602).
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: Demographics (DEMO_J) and Blood Pressure (BPX_J) data files and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Okabe, M., and Ito, K. (2008). *Color Universal Design (CUD): How to make figures and presentations that are friendly to colorblind people*. https://jfly.uni-koeln.de/color/
- Parsons, P., and Shukla, P. (2020). Data visualization practitioners' perspectives on chartjunk. arXiv:2009.02634.
- Smith, N. J. (2018). colorspacious, version 1.1.2 (Python package). https://github.com/njsmith/colorspacious Code consulted 27 December 2026.
- Tufte, E. R. (1983). *The Visual Display of Quantitative Information*. Graphics Press. Cited from Parsons and Shukla (2020).
- W3C (2024). *Web Content Accessibility Guidelines (WCAG) 2.2*, W3C Recommendation, 12 December 2024. https://www.w3.org/TR/WCAG22/
- Waskom, M. L. Choosing color palettes, seaborn documentation for version 0.13.2 (checked 27 December 2026); palette definitions in `seaborn/palettes.py` at tag v0.13.2. https://seaborn.pydata.org/tutorial/color_palettes.html
- Whelton, P. K., Carey, R. M., Aronow, W. S., et al. (2018). 2017 ACC/AHA/AAPA/ABC/ACPM/AGS/APhA/ASH/ASPC/NMA/PCNA guideline for the prevention, detection, evaluation, and management of high blood pressure in adults. *Journal of the American College of Cardiology*, 71(19), e127–e248. Cited from Muntner et al. (2018).
