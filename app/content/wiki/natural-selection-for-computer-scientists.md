---
title: Natural Selection for Computer Scientists
summary: The biology that evolutionary algorithms borrow, stated as biologists state it: the three conditions for selection, fitness as reproductive success, genes, alleles, genotype and phenotype, mutation, recombination, genetic drift, and the modern synthesis. For each, what an evolutionary algorithm keeps, simplifies, or discards, with a seeded experiment on drift in a small population.
tags: evolutionary computation, natural selection, population genetics, biology
topic: evolutionary-computing-foundations
---

Two strains of bacteria grow in a flask of nutrient broth with food to spare. One divides slightly faster than the other. Nothing struggles, nothing starves, and no individual is killed, yet after enough generations the faster strain makes up nearly the whole culture. Richard Lewontin used this example to make a point about Darwin's theory: competition for scarce resources is not part of its logic (Lewontin, 1970). What the theory needs is less dramatic and more general, and it is exactly the part that [[what-is-evolutionary-computation|evolutionary algorithms]] borrow.

This article sets out the biology as biologists state it, then says for each idea what an evolutionary algorithm (EA) keeps, what it simplifies, and what it leaves out. Eiben and Smith (2015, ch. 2) give a short account of the same inspiration, explicitly simplified. The aim here is to be precise about the simplifications, because several common misunderstandings about EAs start with a biological word used in a sense biology does not give it. The [[limits-of-the-evolutionary-metaphor|limits of the evolutionary metaphor]] take up the consequences.

## Selection in three conditions

Darwin (1859) argued that species change over time by natural selection acting on heritable variation. He did not know how inheritance worked. Lewontin (1970) reduced the argument to three principles that make no assumption about mechanism:

1. **Variation.** Individuals in a population differ in their morphology, physiology, and behavior.
2. **Differential fitness.** Different variants survive and reproduce at different rates.
3. **Heritability.** Offspring resemble their parents, so that parents' fitness is correlated with their offspring's.

While all three hold, the population changes. Lewontin stressed how little the principles specify. Inheritance can be genetic, cytoplasmic, or cultural, and the reason one variant out-reproduces another is left open. Any set of entities with variation, reproduction, and heritability can evolve, which is why the principles transfer to programs and bitstrings at all.

**What an EA keeps.** All three, deliberately. A population of candidate solutions supplies variation, a selection operator makes reproduction depend on a score, and copying with small changes makes offspring resemble their parents.

**What it adds.** The principles say that the population changes. They do not say that it improves, still less that it finds anything best. An EA becomes an optimizer only because its designer fixes what counts as fitness and holds it constant, as the next section explains.

## Fitness is reproductive success

In biology, **fitness** is a measure of reproductive success: roughly, the expected number of offspring an individual or a genotype contributes to the next generation, usually expressed relative to the rest of the population (Futuyma and Kirkpatrick, 2017). Three features of this definition matter for computing.

- **Fitness is an outcome, not a cause.** No organism is scored. Fitness describes how many descendants a variant leaves, which is the result of everything it does in its environment. "Survival of the fittest" is therefore close to circular if read as a law, and biologists do not use it as one.
- **Fitness is relative and environment-dependent.** A variant that is fitter in one environment can be less fit in another, and the environment includes the other members of the population. When the advantage of a variant depends on how common it is, fitness changes as the population changes.
- **Fitness is a property of a variant in context, not of a design.** Selection favors whatever leaves more descendants now. It does not look ahead.

**What an EA does instead.** An EA defines an explicit **fitness function** that maps each candidate to a number before reproduction happens, and uses that number to decide who reproduces (parent selection) and who stays in the population (survivor selection) (Eiben and Smith, 2015, ch. 5). The fitness function is fixed for the whole run in most EAs. It is a property of the candidate alone, so it does not depend on what else is in the population, and it encodes what the designer wants.

The two meanings meet in one place. Under **fitness-proportional selection**, a population of $N$ individuals with fitness values $f_1, \dots, f_N$ chooses each parent with probability $f_i / \sum_j f_j$. Over $N$ draws, individual $i$ receives on average

$$N \cdot \frac{f_i}{\sum_j f_j} = \frac{f_i}{\bar{f}}$$

copies, where $\bar{f}$ is the population's mean fitness. That ratio is exactly the biologist's relative fitness: expected offspring compared with the average. Other schemes, such as tournament selection, give each individual an expected number of offspring that depends only on its rank, and the number the fitness function returns is then just an ordering. Either way, the algorithm's "fitness" is an engineering quantity that becomes reproductive success only through the selection operator. [[selection-pressure-and-premature-convergence|Selection pressure]] is the measure of how strongly that operator favors the best.

**What an EA discards.** Coevolution aside, the moving environment: in nature the target shifts as other species evolve. [[competitive-coevolution|Competitive coevolution]] restores this feature on purpose, and with it some of the instability that natural evolution shows, such as [[red-queen-dynamics|Red Queen dynamics]].

## Heredity: genes, alleles, genotype, phenotype

Darwin's mechanism needed heredity but lacked a theory of it. Gregor Mendel's crosses of garden peas, published in 1866, showed that traits are passed on as discrete units that do not blend (Mendel, 1866). The units came to be called genes.

- A **gene** is a unit of heredity, in molecular terms a stretch of DNA that is transcribed into a functional product.
- A **locus** is the position of a gene on a chromosome.
- An **allele** is one of the alternative variants that can occupy a locus. Most animals are diploid, carrying two copies of each chromosome and so two alleles at each locus, one from each parent.

Wilhelm Johannsen introduced the terms in 1909 and set out in English the distinction between **genotype**, the hereditary constitution of an organism, and **phenotype**, its observable characteristics (Johannsen, 1911). The phenotype is produced by development, the long process by which a genotype builds an organism in interaction with its environment. Selection acts on phenotypes. Only genotypes are inherited.

**What an EA keeps.** The vocabulary, mapped onto data structures (Eiben and Smith, 2015, ch. 3). In a genetic algorithm on bitstrings, the string is the chromosome or genotype, each position is a locus, and the value 0 or 1 at a position is its allele. The **phenotype** is the solution the string represents, such as a set of real-valued parameters decoded from the bits by a [[binary-encoding-and-gray-codes|binary or Gray code]]. Fitness is computed from the phenotype.

**What it simplifies.** The genotype-to-phenotype map is usually a direct decoding with no development, no environmental influence, and no noise. EAs are almost always haploid: one string per individual, no dominance, no pairs of alleles. A few representations reintroduce indirect, development-like mappings, such as the grammar-based mappings of [[gp-representations-beyond-trees|grammatical evolution]], which turn an integer string into a program, and the compositional pattern-producing networks of [[cppns-and-hyperneat|HyperNEAT]], where a small genotype generates a large, regular phenotype.

**What it can break.** Biological inheritance does not pass on traits an organism acquires in its lifetime; the phenotype does not write back to the genotype. An EA is free to break this rule. A **memetic algorithm** improves each offspring with a local search such as [[hill-climbing|hill climbing]] and may write the improved solution back into the genotype, which is Lamarckian inheritance. Alternatively, it may keep the original genotype but score it by the improved phenotype, which is called the Baldwinian variant (Eiben and Smith, 2015, ch. 10).

## Variation: mutation and recombination

**Mutation** in biology is any change in the DNA sequence: a substituted nucleotide, an insertion or deletion, a duplicated gene, a rearranged chromosome. Mutation is random with respect to its effect: it does not occur preferentially where it would help. Most mutations that affect fitness are harmful, and many have little or no effect. Rates are low. In humans, Kong and colleagues (2012) measured an average of $1.20 \times 10^{-8}$ new mutations per nucleotide per generation, which over a diploid genome of about $6 \times 10^9$ nucleotides is roughly 70 new mutations per child.

**Recombination** shuffles existing variation. In sexual reproduction, meiosis assigns each gamete one copy of each chromosome, chosen independently, and crossing over exchanges segments between the two copies of a chromosome before they separate. Each offspring therefore carries a new combination of its parents' alleles. Because the paired chromosomes are aligned gene by gene, crossing over normally exchanges corresponding segments.

**What an EA keeps.** Both kinds of variation, as operators the designer chooses (see [[crossover-and-mutation-operators|crossover and mutation operators]]). Bit-flip mutation flips each bit independently with a small probability, and one-point or uniform crossover combines two parent strings position by position, much as aligned chromosomes do.

**What it changes.** The rates and the targets. A common default flips each bit with probability $1/L$ for a string of length $L$, so each offspring carries one mutation on average. For $L = 100$, the per-site rate is 0.01, nearly a million times the human rate of $1.2 \times 10^{-8}$. Mutation in an EA need not be blind to the problem: operators are designed for a representation, and [[mu-lambda-selection-and-self-adaptation|self-adaptive evolution strategies]] evolve their own mutation step sizes. Recombination need not respect any biological constraint. It can combine three parents, average real-valued vectors, or be omitted entirely.

## Genetic drift

Selection is not the only force that changes allele frequencies. In a finite population, which individuals happen to reproduce is partly a matter of chance, so the frequency of an allele wanders from generation to generation even when it has no effect on fitness. This is **genetic drift**. Drift eventually fixes or eliminates every neutral allele. A neutral allele at frequency $p$ becomes fixed, present in every individual, with probability $p$. Drift is stronger in small populations. A common rule of thumb is that selection dominates an allele's fate only when its selective advantage $s$ is large compared with the reciprocal of the population size; when $s$ is comparable to $1/N$ or smaller, the allele behaves almost as if it were neutral (Futuyma and Kirkpatrick, 2017). Kimura (1968) argued that much of evolutionary change at the molecular level is the fixation of neutral mutations by drift, not adaptation.

EA populations are tiny by biological standards, typically tens to hundreds of individuals, so drift is strong. The script `tools/experiments/evolution/neutral_drift.py` in the site repository measures it. Each run uses $N = 50$ random bitstrings of length 20 and no mutation, so the only sources of change are selection and sampling. All results are over 30 seeded runs.

**Neutral, no crossover.** Every individual has the same fitness, so each generation draws 50 parents uniformly at random with replacement. This is the haploid Wright-Fisher model of population genetics. Every run ended with all 50 individuals descended from a single founder, after a median of 95.5 generations (interquartile range 71 to 128.5; minimum 42, maximum 228). Coalescent theory predicts a mean of $2N(1 - 1/N) = 98$ generations; the 30 runs averaged 107.3, within the large run-to-run spread.

**Neutral, uniform crossover.** With each bit of a child taken from one of two random parents, the 20 loci drift almost independently. The population still became uniform in every run, after a median of 199.5 generations (interquartile range 183 to 219).

**Weak selection on OneMax.** With strings of length 100 and fitness equal to the number of ones (the OneMax problem), every 1 is the right allele. Under fitness-proportional selection with uniform crossover, every run converged to a single string, after a median of 253 generations, and a median of 30 of the 100 loci were fixed at the wrong allele (interquartile range 28 to 33). No run found the optimum. Under binary tournament selection the population converged in a median of 35 generations with a median of 2 wrong loci (interquartile range 1 to 2), and 5 of 30 runs found the optimum.

The rule of thumb explains the difference. Under fitness-proportional selection, carrying a 1 at one locus adds 1 to a fitness of about 50 to 70, a relative advantage of about $1/50$ to $1/70$, which is no larger than $1/N = 0.02$. Each locus is close to neutral, and drift fixes many of them at 0 before selection can act. Tournament selection uses only comparisons, so a one-bit difference decides any contest between two individuals that are otherwise tied, however large their fitness values are. Part of what EA practitioners call **premature convergence** is drift, not too much selection: the population loses alleles by chance, and without mutation nothing can bring them back. Mutation, larger populations, and diversity-preserving schemes such as [[island-model-genetic-algorithms|island models]] and [[speciation-in-neat|speciation]] are the usual remedies.

## The modern synthesis

Mendelian genetics and Darwinian selection at first looked like rivals. Early Mendelians saw discrete mutations, not gradual selection, as the driver of change. Between about 1918 and 1932, Ronald Fisher, Sewall Wright, and J. B. S. Haldane showed mathematically that Mendelian inheritance and selection on small differences are compatible, founding population genetics (Fisher, 1930; Wright, 1931). In the following decade, naturalists and paleontologists brought evidence from their fields into the same framework. Julian Huxley's book named the result the modern synthesis (Huxley, 1942). Its core claims are that evolution is change in allele frequencies within populations; that the change is driven by mutation, recombination, selection, drift, and migration; and that the large differences between species accumulate from these small changes over long periods.

Classical EAs sit squarely inside this picture. A genetic algorithm is a population-genetics model with a chosen fitness function: a fixed population of haploid genotypes, allele frequencies changed by selection and drift, and new variation supplied by mutation and recombination. Wright's image of populations moving across a surface of fitness values became the [[fitness-landscapes|fitness landscape]] that EA researchers use to reason about difficulty. Later developments in biology, such as the neutral theory, the role of development in shaping which variants can arise, and the genomics of gene regulation, have had less influence on mainstream EAs, though each has inspired research directions.

## Summary: what an EA keeps, simplifies, and discards

| Biology | In a typical EA | Status |
|---|---|---|
| Variation, differential fitness, heritability | Population, selection operator, copying with variation | Kept |
| Fitness as realized reproductive success, relative and environment-dependent | Explicit fitness function, fixed for the run, scored per candidate | Replaced |
| Variable population size, overlapping generations | Fixed size; generational or steady-state replacement | Simplified |
| Diploid genotypes, dominance | One haploid string per individual | Simplified |
| Development from genotype to phenotype | Direct decoding; indirect encodings are the exception | Mostly discarded |
| Mutation random with respect to effect, about $10^{-8}$ per site | Designed operators, typically one change per offspring, sometimes self-adapted | Changed |
| Recombination of aligned chromosomes in meiosis | Crossover of any kind, any number of parents, or none | Generalized |
| Acquired traits not inherited | Lamarckian writing-back allowed in memetic algorithms | Optional |
| Genetic drift | Present and strong, since populations are small | Kept, usually unintentionally |
| Changing environment, coevolving species | Fixed objective, except in coevolutionary algorithms | Discarded by default |

Eiben and Smith (2015, §2.1) summarize the borrowed analogy as a correspondence between natural evolution and problem solving: environment to problem, individual to candidate solution, fitness to quality. The table shows how much each side of that correspondence has been reshaped. What remains is the logic Lewontin identified, applied to a population that the designer sizes, scores, and controls.

## References

- Darwin, C. (1859). *On the Origin of Species by Means of Natural Selection, or the Preservation of Favoured Races in the Struggle for Life*. John Murray.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed., chapters 2, 3, 5, and 10. Springer.
- Fisher, R. A. (1930). *The Genetical Theory of Natural Selection*. Clarendon Press.
- Futuyma, D. J., and Kirkpatrick, M. (2017). *Evolution*, 4th ed. Sinauer Associates.
- Huxley, J. (1942). *Evolution: The Modern Synthesis*. George Allen and Unwin.
- Johannsen, W. (1911). The genotype conception of heredity. *The American Naturalist*, 45(531), 129–159.
- Kimura, M. (1968). Evolutionary rate at the molecular level. *Nature*, 217(5129), 624–626.
- Kong, A., Frigge, M. L., Masson, G., Besenbacher, S., Sulem, P., Magnusson, G., et al. (2012). Rate of de novo mutations and the importance of father's age to disease risk. *Nature*, 488(7412), 471–475.
- Lewontin, R. C. (1970). The units of selection. *Annual Review of Ecology and Systematics*, 1, 1–18.
- Mendel, G. (1866). Versuche über Pflanzen-Hybriden. *Verhandlungen des naturforschenden Vereines in Brünn*, 4, 3–47.
- Wright, S. (1931). Evolution in Mendelian populations. *Genetics*, 16(2), 97–159.
