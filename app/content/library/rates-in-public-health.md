---
title: Rates in Public Health
summary: How public health puts counts of deaths and disease on a common scale. Proportions, ratios and rates, and the units that tell them apart; person-time for people followed for different lengths of time, and the risk a rate implies; incidence and prevalence, with the steady-state relation P/(1 - P) = I x D derived and checked by simulation; and why a survey at one moment finds the long cases. Opens with the 2021 death rates of Maine and Alaska, which the next article takes apart.
tags: statistics, biostatistics, epidemiology, rates, mortality, incidence, prevalence, person-time, risk, length-biased sampling, vital statistics
parent: rates-and-standardization
---

A rate divides events by the person-time at risk and has units of 1/time, which separates it from a proportion (a part of a whole) and from a ratio. For a constant rate $\lambda$ and no competing risks, the risk over time $t$ is $1 - e^{-\lambda t}$, always below $\lambda t$, by about $(\lambda t)^2/2$ when $\lambda t$ is small: an eight-person cohort with 2 cases in 24.5 person-years has a rate of 0.0816 per person-year and a five-year risk of 0.335, not 0.41. In steady state the prevalence odds equal incidence times mean duration, $P/(1 - P) = I \times D$, for any distribution of durations; a simulation with $I = 0.02$ and $D = 5$ gave a median prevalence of 0.09124 over 30 seeds, against 0.09091. A survey at one moment finds episodes of mean length $D + \operatorname{Var}(T)/D$, twice $D$ for exponential durations.

In 2021, 17,269 residents of Maine died, and 6,208 residents of Alaska. The two numbers say how much work the two states' hospitals, hospices and funeral homes had that year. They cannot say where the risk of dying was higher, because Maine had nearly twice as many people. Dividing each count by its population gives 1,258.4 deaths per 100,000 residents in Maine and 847.3 in Alaska. Was a Maine resident's chance of dying that year really about half again an Alaskan's? Averaged over all residents it was, but the average says little about the risk a person of a given age faced. Maine's residents were much older, and once the two states are compared at the same ages, by the age-adjusted rates of [[direct-and-indirect-standardization|a later article]], Alaska's mortality is the higher of the two.

These figures are **crude death rates**: all of a population's deaths in a year divided by all of its residents. They appear to settle the question, and the conclusion they suggest is wrong. The reason it is wrong is the subject of this unit, [[rates-and-standardization|Rates and Standardization]], which corresponds to the course text's chapter of the same name (Pagano, Gauvreau and Mattie, 2022).

This article builds the measures themselves. First, we separate rates from proportions and ratios, and count the time people spend at risk. Then we distinguish incidence from prevalence and derive the relation between them. Finally we return to the two states. The next article, [[crude-rates-and-their-precision|Crude Rates and Their Precision]], assembles a crude rate from the rates of the age groups within it, measures how much random variation a rate based on a given number of deaths carries, and compares the two states. There the comparison of Maine and Alaska is seen to be statistically precise and still misleading. The adjustment that corrects it is the subject of [[direct-and-indirect-standardization|Direct Standardization]].

The article uses two sources of data:

- the final 2021 death counts published by the National Center for Health Statistics (NCHS) in *Deaths: Final Data for 2021* (Murphy et al., 2024);
- the Census Bureau's population estimates for July 1, 2021 by single year of age (U.S. Census Bureau, 2022), which NCHS used as its denominators.

Every number below is computed by a script in the site's repository. Where NCHS published the same figure, the script asserts that the two agree to the precision published.

## Counts, proportions, ratios and rates

Before we can compare the two states, we need to know what kind of number a "death rate" is. Three kinds of fraction appear in epidemiology, and the words for them are used loosely, sometimes by the agencies that publish them. They differ in what the denominator contains.

A **ratio** is any quotient of two quantities, with no requirement that the numerator be part of the denominator. The sex ratio is the standard example: on July 1, 2021, Maine had 676,493 male and 695,754 female residents, 97.2 males per 100 females. Alaska had 384,204 and 348,469, or 110.3. The numerator and denominator are separate groups, and the ratio can take any positive value.

A **proportion** is a ratio whose numerator is a subset of its denominator: the share of a population with some characteristic. It is dimensionless and lies between 0 and 1. In 2021, 21.7% of Maine's residents were 65 or over, against 13.3% of Alaska's. The share of adults with hypertension, estimated from NHANES in [[inference-on-proportions|Inference on Proportions]], is a proportion. So is the share of a cohort that develops a disease within five years.

A **rate**, in the strict sense used here, measures how fast events occur. It is the number of events divided by the total amount of time the population spent at risk of them. Its denominator is not a number of people but a quantity of person-time. So a rate has units of events per person per unit of time, for example deaths per 100,000 person-years. A rate is not bounded by 1. Its value depends on the unit of time: 50 deaths per 1,000 person-years is the same rate as 4.2 per 1,000 person-months.

The terms blur in practice. A "death rate" of 1,258.4 per 100,000 is a rate in the strict sense. Its denominator, the midyear population, stands in for the person-years lived during the year (see below). The **infant mortality rate** divides infant deaths by live births in the same year, a ratio of two counts rather than a rate. Reading a published figure correctly starts with asking what its denominator contains, and over what time.

**Example (rates in name only).** A "case-fatality rate", the share of people with a disease who die of it, and a "prevalence rate", the share of a population who have a disease, are both proportions, despite their names. Each numerator (the people who died, the people who are ill) is part of its denominator, and neither denominator contains any time. The same goes for an "attack rate", the share of an exposed group who fall ill during an outbreak.

**Example (a common misstatement).** "Prevalence rate" is often listed among the types of rate, beside incidence rates. Prevalence is a proportion: the share of a population who have the disease at a point or over a period, with no time in its denominator. It is not a rate in the sense used here, and keeping it apart from the incidence rate is what makes the steady-state relation $P/(1 - P) = I \times D$ below intelligible.

**Example (a second common misstatement).** "The birth rate divides births by the number of women of reproductive age" describes a different measure. That restriction defines the general fertility rate, births per 1,000 women aged 15 to 44. The crude birth rate, by convention, divides births by the whole midyear population, as the crude death rate divides deaths. The example shows why the question to put to any published figure is what its denominator contains.

Every rate also has a scale, a power of 10 chosen so that the values are readable: per 100 (percent), per 1,000 or per 100,000 people per year. The scale is cosmetic, but rates compared with each other must share it, along with the definitions of the event and of the population at risk.

That leaves the denominator of a rate: time at risk. The next section counts it when people are watched for different lengths of time.

## Person-time

In a cohort study, people enter and leave observation at different times. Some join after the study opens, some are lost to follow-up, and some die of other causes. Those still under observation when the study closes are followed no further. A person watched for six months cannot contribute as much information about the rate of an event as a person watched for five years.

The solution is to count **person-time**. Each person contributes the time from their entry until they have the event, leave observation or the study ends, whichever comes first. The denominator of the rate is the sum of these contributions. [[poisson-regression|Poisson Regression and Rate Models]] shows why this denominator works: with a constant hazard, the likelihood of the deaths and the person-time is proportional to a Poisson likelihood with the person-time as exposure, and the model then compares rates across groups.

{{figure: person-time.svg | Eight people in a hypothetical five-year study, each line running from entry to exit, with the person-years contributed at the right. Two developed the disease (circles). Notice that the person lost to follow-up and the person who died of another cause still contribute the time they were watched. The total is 24.5 person-years, not the 40 that eight people followed for five years would give.}}

The figure shows a small cohort of our own construction.

- Persons 2 and 6 develop the disease, after 2.5 and 3.5 years of observation.
- Person 4 is lost after 3 years, and person 7 dies of another cause after 1.5 years.
- Persons 3, 5, 6 and 8 join after the study opens.

The person-years add up to

$$5.0 + 2.5 + 4.0 + 3.0 + 3.0 + 3.5 + 1.5 + 2.0 = 24.5,$$

and the **incidence rate** is

$$\hat\lambda = \frac{\text{new cases}}{\text{person-time at risk}} = \frac{2}{24.5\ \text{person-years}} = 0.0816 \text{ per person-year},$$

or 81.6 cases per 1,000 person-years. If the rate is constant, cases over person-time is also the maximum likelihood estimate of the rate of an exponential lifetime observed with incomplete follow-up ([[parametric-survival-models|Parametric Survival Models]], section "The exponential model").

Why not simply report 2 cases among 8 people? The naive proportion 2/8 = 0.25 answers no well-defined question here, because the eight people were not all watched for the same length of time. It is neither a five-year risk, since several people were followed for much less, nor anything per year.

Person-time counts only time **at risk**. Once person 2 has the disease, the time after diagnosis is not added, because that person can no longer become a new case. For a study of deaths from all causes, everyone alive is at risk, and the distinction disappears.

### From a rate to a risk

A rate says how fast cases occur, but a patient usually wants something else: the chance of becoming a case within some period. The two are different quantities, but they are related.

Here is the idea. If cases occur at a constant rate among those still free of the disease, the pool of people who can become cases shrinks as they do. So the risk grows more slowly than the rate times the time.

**The formal version.** Suppose the rate $\lambda$ is constant over time. Among people still free of the disease at any moment, cases then occur at $\lambda$ per person-year. Let $S(t)$ be the proportion still free of disease after time $t$. It falls at a rate proportional to itself, $S'(t) = -\lambda S(t)$, with $S(0) = 1$, and the solution is $S(t) = e^{-\lambda t}$. To check that this is the only solution, differentiate the product $S(t)\,e^{\lambda t}$: its derivative is $S'(t)e^{\lambda t} + \lambda S(t)e^{\lambda t} = 0$, so the product is constant, and it equals $S(0) = 1$. The **risk** (cumulative incidence) over time $t$ is the probability of becoming a case by then:

$$\text{risk}(t) = 1 - e^{-\lambda t} \approx \lambda t \quad \text{when } \lambda t \text{ is small}.$$

The approximation comes from the series $e^{-x} = 1 - x + x^2/2 - \cdots$, which gives $1 - e^{-x} = x - x^2/2 + \cdots$. The risk is below $\lambda t$ for every $t > 0$: the function $x - (1 - e^{-x})$ is zero at $x = 0$ and has the positive derivative $1 - e^{-x}$ for $x > 0$. The shortfall is about $(\lambda t)^2/2$ when $\lambda t$ is small. Breslow and Day (1987, §2.2(b)) use the same conversion, $P = 1 - \exp(-\Lambda)$, to turn cumulative cancer rates over an age range into cumulative risks. For a rate that changes with time the conversion holds with the accumulated rate in place of $\lambda t$: $S(t) = e^{-H(t)}$, where $H(t)$ is the integral of the rate up to $t$, as [[censoring-and-survival-functions|Censoring, Survival Functions and Hazards]] proves (Theorem 1).

**Example (a five-year risk).** The hypothetical cohort's rate is 0.0816 per person-year, and its five-year risk is below $5 \times 0.0816 = 0.41$. It is $1 - e^{-5 \times 0.0816} = 0.335$, because people who have already become cases cannot become cases again. Over one year the shrinkage hardly matters: the one-year risk is $1 - e^{-0.0816} = 0.0784$, close to the rate itself.

The formula ignores competing causes of death, which remove people from risk without making them cases. With a common competing risk, the actual proportion of a cohort that becomes cases is lower.

### The midyear population as person-time

Back to the two states. Vital statistics do not follow individuals, so where is the person-time in a state's death rate? A state's death rate for a calendar year divides that year's deaths by the population on July 1. Suppose the population changes roughly linearly during the year. Then its average over the year is close to its midyear value. If the change is exactly linear, $N(t) = N_0 + ct$ for $t$ from 0 to 1 year, the two are equal: $\int_0^1 (N_0 + ct)\,dt = N_0 + c/2 = N(1/2)$. That average is exactly the person-years lived divided by one year, since the integral adds up the people present at each moment. So the midyear population is an estimate of person-years, and the annual death rate is a rate in the strict sense. NCHS computes rates for years other than census years with populations "estimated as of July 1" (Murphy et al., 2024, Technical Notes). [[life-tables|Life Tables]] converts such death rates, age by age, into probabilities of dying and a life expectancy.

## Incidence and prevalence

A death happens once, but a disease has a beginning and a duration, and that gives two different ways to say how common it is. They answer different questions.

- **Incidence** measures new cases. The incidence rate is the number of new cases per unit of person-time among people free of the disease. The cumulative incidence (risk) is the proportion of an initially disease-free group who become cases within a stated period. Incidence describes the flow into the diseased state and is the measure for studying causes, since an exposure that raises the risk of disease raises the incidence.
- **Prevalence** is the proportion of a population who have the disease at a given time (point prevalence) or at any time during a period (period prevalence). It describes the stock of existing cases and is the measure for planning services, since everyone with the disease needs care, however long ago they became ill.

The proportion of NHANES adults with hypertension is a prevalence. Prevalence depends on both how often people become ill and how long they stay ill. A disease that is common but brief, such as influenza, has a high incidence and, outside an epidemic, a low prevalence. A chronic disease with few new cases each year can have a high prevalence, because the cases accumulate.

### The steady-state relation

The exact dependence of prevalence on incidence and duration follows from one idea: in a population whose disease level has settled, as many people must enter the diseased state each year as leave it. Keeping prevalence (a proportion) apart from incidence (a rate) is what makes the resulting relation intelligible.

**The formal version.** Suppose that disease-free people become cases at rate $I$ per person-year. Each case lasts for a time with mean $D$ years, ending in recovery (or death, if those who die are replaced). Let the population have $N$ members and let the prevalence be $P$.

- $N(1 - P)$ people are free of the disease, and they enter it at rate $I$.
- $NP$ people are diseased, and if durations are exponential with mean $D$, they leave at rate $1/D$.

In steady state the two flows are equal:

$$I \, N(1 - P) = \frac{NP}{D} \quad\Longrightarrow\quad \frac{P}{1 - P} = I \times D, \qquad P = \frac{ID}{1 + ID}.$$

The prevalence odds equal incidence times mean duration, and for a rare disease, where $1 - P \approx 1$, this gives $P \approx I \times D$.

The exponential durations only make the outflow easy to write down. Whatever the distribution of durations, the steady state still balances. The number of people who have the disease equals the number who become cases per year times the average number of years each remains a case: $NP = I\,N(1 - P) \times D$, the same relation.

Here is the argument for a general duration $T$ with mean $D$, working with expected numbers. Let $\nu = I\,N(1 - P)$ be the number of new cases per year, constant in steady state. Steady state here means that cases have begun at this constant rate for longer than any episode can last, and that every episode's duration has the same distribution, whenever it began. The cases present now are those that began some time $u$ ago and have lasted longer than $u$. About $\nu\,du$ cases began between $u$ and $u + du$ years ago, and a fraction $P(T > u)$ of them are still ill. Adding over all $u$,

$$NP = \int_0^\infty \nu\,P(T > u)\,du = \nu\,E(T) = \nu D.$$

The middle step uses the identity $E(T) = \int_0^\infty P(T > u)\,du$ for a nonnegative duration. It holds because $T = \int_0^\infty \mathbf{1}\{T > u\}\,du$ (the integrand is 1 until $u$ reaches $T$ and 0 after), the expected value of the indicator $\mathbf{1}\{T > u\}$ is $P(T > u)$, and the expectation may be taken inside the integral because the integrand is nonnegative (Tonelli's theorem). For exponential durations, $P(T > u) = e^{-u/D}$ and the integral is $D$ directly.

The script checks the relation by simulation, in continuous time. It starts 100,000 people disease-free at time 0 and follows them for 100 years. They become cases at $I = 0.02$ per year and recover after exponential durations with mean $D = 5$ years.

The formula gives $ID = 0.1$ and $P = 0.1/1.1 = 0.09091$, and across 30 seeds the simulated prevalence at year 100 had median 0.09124 (interquartile range 0.09054 to 0.09197). The incidence measured among the disease-free in years 50 to 100 had median 0.02000 per person-year.

### Why prevalent cases are long cases

The same simulation shows a less obvious consequence.

**Example (the episodes a survey finds).** Every episode in the simulation lasts 5 years on average, yet the cases present at year 100 have episodes that last about 10 years from start to finish, not 5. In the simulation their average total length was 10.01 years, twice the mean duration $D = 5$ of all episodes.

This is **length-biased sampling**. A survey at one moment is more likely to find a long episode than a short one, simply because the long episode occupies more of the time line. The doubling is exact here because two conditions hold. The process is in steady state, with new episodes starting at a constant rate for a long time, and durations are exponential.

Then, at a fixed moment, the time already spent in a current episode is exponential with mean $D$, and so is the time remaining, so their sum has mean $2D$. Both halves can be shown directly, again with expected numbers and $\nu$ new episodes per year.

- **Time already spent.** By the argument of the previous section, the episodes present now that began between $u$ and $u + du$ years ago number $\nu\,P(T > u)\,du = \nu\,e^{-u/D}\,du$. Dividing by their total, $\nu D$, the elapsed time $u$ of a present episode has density $e^{-u/D}/D$, the exponential density with mean $D$.
- **Time remaining.** Take a present episode that has lasted $u$ so far. The chance that it lasts at least $r$ more is $P(T > u + r \mid T > u) = e^{-(u + r)/D}/e^{-u/D} = e^{-r/D}$, whatever $u$ is. This is the memoryless property of the exponential distribution. So the remaining time is exponential with mean $D$ for every present episode.

The total length of a present episode is the time spent plus the time remaining, and the mean of a sum is the sum of the means: $D + D = 2D$.

For other duration distributions the bias remains, but its size changes. Let durations have density $f(t)$. Episodes with length between $t$ and $t + dt$ begin at rate $\nu f(t)\,dt$ per year, and one of them is under way at the moment of the survey exactly when it began within the previous $t$ years. So the expected number present is $\nu\,t f(t)\,dt$: a survey finds episodes of length $t$ in proportion to $t f(t)$, not $f(t)$. Normalizing by $\int_0^\infty t f(t)\,dt = E(T)$, the lengths of prevalent episodes have density $t f(t)/E(T)$, and their mean is

$$\int_0^\infty t \cdot \frac{t f(t)}{E(T)}\,dt = \frac{E(T^2)}{E(T)} = \frac{\operatorname{Var}(T) + D^2}{D} = D + \frac{\operatorname{Var}(T)}{D},$$

where $T$ is the duration of an episode and $E(T^2) = \operatorname{Var}(T) + D^2$ is the definition of the variance rearranged. That is twice $D$ when the standard deviation equals the mean, as for the exponential. (For the exponential, integrating by parts gives $E(T^2) = \int_0^\infty t^2 e^{-t/D}/D\,dt = 2D\int_0^\infty t\,e^{-t/D}/D\,dt = 2D^2$, so the ratio is $2D$, in agreement with the direct argument.) It is more when durations are more variable, and exactly $D$ only when every episode lasts the same time.

The practical lesson is that a cross-sectional sample of people who have a disease is not a sample of the disease's cases. A prevalence survey over-represents slow, chronic and survivable cases. It under-represents the quickly fatal and the quickly cured. Studies of the causes or the course of a disease are built on incident cases for this reason.

## The death rates of the two states

Back to Maine and Alaska. Their death rates of 1,258.4 and 847.3 per 100,000 are crude rates, and a crude rate is a weighted average of the death rates at each age, with the population's own age structure as the weights. The random variation in such a rate depends only on the number of deaths behind it: its relative standard error is $1/\sqrt{D}$ for $D$ deaths. [[crude-rates-and-their-precision|Crude Rates and Their Precision]] proves both results and compares the two states. It finds a difference of 28.6 standard errors, and shows that age structure alone would give Maine a crude rate 57% above Alaska's.

## Summary

| Quantity | Definition |
|---|---|
| Proportion | Part over whole, between 0 and 1: prevalence, risk |
| Ratio | Any quotient of two quantities: sex ratio, infant deaths per live birth |
| Incidence rate | New cases / person-time at risk; units of 1/time |
| Risk over time $t$ (constant rate) | $1 - e^{-\lambda t} \approx \lambda t$ |
| Prevalence and incidence (steady state) | $P/(1 - P) = I \times D$ |

## Worked problems

These two problems are posed on the article's own examples: the eight-person cohort and the steady-state model. Each exercises one of the main results, and the script named under "In Python" computes every number and asserts the main ones.

**Problem 1 (a rate in other units, and the risks it implies).** *The eight-person cohort has an incidence rate of 0.0816 per person-year. (a) Express it per 1,000 person-months. (b) Assuming the rate stays constant, find the two-year and ten-year risks, and compare each with the rate times the time. (c) After how long does the risk reach one half?*

*Solution.* (a) A person-year is 12 person-months, so the rate is $0.08163/12 = 0.00680$ per person-month, or 6.80 per 1,000 person-months. It is the same rate; only the unit of time has changed.

(b) The risk over time $t$ is $1 - e^{-\lambda t}$. Over two years it is $1 - e^{-0.1633} = 0.1506$, against $\lambda t = 0.1633$. Over ten years it is $1 - e^{-0.8163} = 0.5579$, against $\lambda t = 0.8163$. The rate times the time overstates the risk by 8% of its value at two years and by 46% at ten, and beyond $t = 1/\lambda = 12.25$ years it exceeds 1, which no risk can.

(c) Setting $1 - e^{-\lambda t} = 1/2$ gives $e^{-\lambda t} = 1/2$, so $t = \ln 2/\lambda = 0.6931/0.08163 = 8.49$ years.

**Problem 2 (prevalence, incidence and duration).** *(a) In the simulated population, incidence is 0.02 per person-year and mean duration 5 years. A treatment that does not cure the disease doubles the time people live with it. What happens to the prevalence? (b) A chronic condition has prevalence 0.10 and incidence 0.004 per person-year, in steady state. What is its mean duration? (c) If episodes last between 0 and 10 years, with every length equally likely, how long on average are the episodes found by a survey at one moment?*

*Solution.* (a) The prevalence rises from 0.0909 to 0.1667, without any change in how often people fall ill. With $D = 10$, $ID = 0.2$ and $P = ID/(1 + ID) = 0.2/1.2 = 0.1667$. The prevalence does not quite double, because the larger pool of cases leaves fewer disease-free people to become new ones. The approximation $P \approx ID = 0.2$ is too high by a fifth, since the disease is no longer rare.

(b) Solving $P/(1 - P) = ID$ for the duration, $D = P/\big((1 - P)\,I\big) = 0.10/(0.90 \times 0.004) = 27.8$ years. The rare-disease shortcut $P/I = 25.0$ years is 10% too low.

(c) About 6.67 years, against a mean of 5 years for all episodes. A duration uniform on the interval from 0 to 10 has mean $D = 5$ and second moment $E(T^2) = \int_0^{10} t^2/10\,dt = 100/3$, so its variance is $100/3 - 25 = 100/12 = 8.33$. The prevalent episodes have mean length $E(T^2)/E(T) = (100/3)/5 = 6.67$ years, which is also $D + \operatorname{Var}(T)/D = 5 + 8.33/5$. The bias is smaller than for exponential durations (10 years), because uniform durations are less variable relative to their mean.

## What we have learned

A rate divides events by the person-time at risk, which is what separates it from a proportion or a ratio. A constant rate implies a risk, $1 - e^{-\lambda t}$, that grows more slowly than the rate times the time. Incidence counts new cases and prevalence counts existing ones. In steady state the prevalence odds equal incidence times mean duration, and a prevalence survey over-represents the long cases.

The next article, [[crude-rates-and-their-precision|Crude Rates and Their Precision]], takes up the death rates of Maine and Alaska. It establishes that a crude rate is a weighted average of age-specific rates, that its precision depends only on the number of deaths, and that the gap between the two states is far beyond chance and still mostly a matter of age structure.

## In Python

Every number in this article is computed by `tools/experiments/applied-statistics/rates-in-public-health.py` in the site's repository. The script downloads the Census estimates, checks the crude rates against the published NCHS figures, and runs the simulation with fixed seeds. The same script holds the checks for [[crude-rates-and-their-precision|Crude Rates and Their Precision]], whose Python examples (a rate's standard error, exact limits for a small count and a rate ratio) are in that article.

## References

- Breslow, N. E., and Day, N. E. (1987). *Statistical Methods in Cancer Research, Volume II: The Design and Analysis of Cohort Studies*, Chapter 2 (Rates and rate standardization). IARC Scientific Publications No. 82. International Agency for Research on Cancer.
- Murphy, S. L., Kochanek, K. D., Xu, J., and Arias, E. (2024). Deaths: Final data for 2021. *National Vital Statistics Reports*, 73(8). National Center for Health Statistics. Table 17 and the Technical Notes.
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- U.S. Census Bureau, Population Division (2022). *Annual State Resident Population Estimates for 6 Race Groups (5 Race Alone Groups and Two or More Races) by Age, Sex, and Hispanic Origin: April 1, 2020 to July 1, 2021* (Vintage 2021; released June 2022), file sc-est2021-alldata6. https://www2.census.gov/programs-surveys/popest/datasets/2020-2021/state/asrh/
