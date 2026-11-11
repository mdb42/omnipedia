---
title: Congruence Modulo an Ideal and Quotient Rings
summary: Working modulo any ideal of any ring. Congruence modulo an ideal as an equivalence relation that respects sums and products, its classes as cosets a + I, and the quotient ring R/I with its natural homomorphism, which include Z_n and F[x]/(p(x)) as special cases. A quotient of Z[x] computed by hand, a field with 25 elements beside a ring of the same size with zero divisors; prime ideals, whose quotients are integral domains, and maximal ideals, whose quotients are fields, with the prime and maximal ideals of Z, F[x], Z_45 and any principal ideal domain.
tags: abstract algebra, rings, ideals, quotient rings, cosets, prime ideals, maximal ideals, proofs
topic: ideals-and-quotient-rings
---

In $\mathbb{Z}[x]$, the [[ideals-and-principal-ideal-domains|previous article]] studied the ideal

$$J = (5, \, x - 2) = \{\, f(x) : 5 \text{ divides } f(2) \,\}.$$

Call two polynomials congruent modulo $J$ when their difference lies in $J$. Since $(f - g)(2) = f(2) - g(2)$, this happens exactly when $f(2) \equiv g(2) \pmod 5$. So $x^3$, whose value at 2 is 8, is congruent to the constant 3; $x^3 + x + 1$ (value 11) is congruent to 1; $2x^4 - 7x + 4$ (value 22) is congruent to 2. Every polynomial is congruent to exactly one of $0, 1, 2, 3, 4$, and congruent polynomials stay congruent when they are added or multiplied, because values at 2 add and multiply. The classes therefore form a ring with five elements, which behaves exactly like $\mathbb{Z}_5$.

The same construction works for every ideal of every ring. This article carries it out. It defines congruence modulo an ideal, shows that its classes, the cosets of the ideal, form a ring $R/I$, and recovers $\mathbb{Z}_n$ and $F[x]/(p(x))$ as two cases of one construction. It then asks when $R/I$ is an integral domain and when it is a field, and the answers single out two kinds of ideals, prime and maximal.

This is the second article of [[ideals-and-quotient-rings|Ideals and Quotient Rings]]. It covers §6.1 (congruence), the first half of §6.2 (quotient rings) and §6.3 (prime and maximal ideals) of the course text (Hungerford, 2014), with Judson (2026, §§16.3 and 16.4) as a free companion. It follows the two earlier constructions step by step, [[modular-arithmetic|the integers modulo $n$]] and [[polynomial-quotient-rings|congruence-class arithmetic in $F[x]$]], so the proofs below are those proofs with "multiple of $n$" replaced by "element of $I$". Throughout, $R$ is a ring and $I$ an ideal of $R$.

## Congruence modulo an ideal

**Definition.** For $a, b \in R$, $a$ is **congruent to $b$ modulo $I$**, written $a \equiv b \pmod I$, if $a - b \in I$.

With $R = \mathbb{Z}$ and $I = (n)$ this is [[congruence-modulo-n|congruence modulo $n$]], and with $R = F[x]$ and $I = (p(x))$ it is [[congruence-modulo-a-polynomial|congruence modulo $p(x)$]].

**Theorem.** Congruence modulo $I$ is an equivalence relation on $R$.

*Proof.* *Reflexive:* $a - a = 0 \in I$, since $I$ is a subring. *Symmetric:* if $a - b \in I$, then $b - a = -(a - b) \in I$, since a subring contains the negative of each of its elements. *Transitive:* if $a - b$ and $b - c$ are in $I$, so is their sum $a - c$. $\blacksquare$

Only the subring properties of $I$ were used. Absorption enters with the operations.

**Theorem.** If $a \equiv b \pmod I$ and $c \equiv d \pmod I$, then

$$a + c \equiv b + d \pmod I \qquad \text{and} \qquad ac \equiv bd \pmod I.$$

*Proof.* Write $a - b = i$ and $c - d = j$ with $i, j \in I$. Then $(a + c) - (b + d) = i + j \in I$. For products, add and subtract $bc$:

$$ac - bd = (a - b)c + b(c - d) = ic + bj.$$

By absorption $ic \in I$ and $bj \in I$, whatever $c$ and $b$ are, and so their sum is in $I$. $\blacksquare$

These are the course text's Theorems 6.4 and 6.5. The second proof is where a subring that is not an ideal fails. Modulo the subring $\mathbb{Z}$ of $\mathbb{Q}$, $\tfrac12 \equiv \tfrac32$, but the term $ic$ with $i = -1$ and $c = \tfrac12$ is $-\tfrac12$, not an integer, and the products $\tfrac14$ and $\tfrac34$ are not congruent.

## Cosets

The class of $a$ under congruence modulo $I$ consists of the elements $b$ with $b - a \in I$, that is, the elements $b = a + i$ with $i \in I$. It is written

$$a + I = \{\, a + i : i \in I \,\}$$

and called the **coset** of $I$ containing $a$. The notation $[a]$, used for $\mathbb{Z}_n$ and $F[x]/(p(x))$, means the same thing when the ideal is clear.

**Theorem.** $a + I = b + I$ if and only if $a \equiv b \pmod I$, that is, if and only if $a - b \in I$. Two cosets of $I$ are either equal or disjoint, and the cosets partition $R$.

*Proof.* The cosets are the classes of an equivalence relation, and the classes of any equivalence relation have these properties ([[equivalence-relations-and-partitions]]). $\blacksquare$

This is the course text's Theorem 6.6 and Corollary 6.7. In particular $a + I = 0 + I$ exactly when $a \in I$: the coset of 0 is $I$ itself, and the elements of $I$ are those that become 0. An element can be replaced by any other element of its coset; the choice of **representative** is free.

**Examples.**

- In $\mathbb{Z}$, the cosets of $(n)$ are the congruence classes $[0], [1], \ldots, [n - 1]$; for instance $2 + (7) = \{\ldots, -5, 2, 9, 16, \ldots\}$.
- In $\mathbb{Z}_{45}$, the ideal $(9) = \{0, 9, 18, 27, 36\}$ has nine cosets, each with five elements, such as $4 + (9) = \{4, 13, 22, 31, 40\}$. The cosets are the sets of elements of $\mathbb{Z}_{45}$ with the same remainder on division by 9.
- In $\mathbb{Z}[x]$, the cosets of $J = (5, x - 2)$ are the five sets $k + J$ for $k = 0, \ldots, 4$, consisting of the polynomials whose value at 2 leaves remainder $k$ on division by 5.
- In the Gaussian integers, the cosets of $(2 - i)$ are the five shifted copies of the square grid in the figure of [[ring-homomorphisms]]: $3 + 4i$ and $6$ lie in the same coset, since $(3 + 4i) - 6 = -3 + 4i = (2 - i)(-2 + i)$.

## The quotient ring

**Definition.** $R/I$ is the set of cosets of $I$ in $R$, with

$$(a + I) + (b + I) = (a + b) + I, \qquad (a + I)(b + I) = ab + I.$$

The rules say: pick a representative of each coset, combine them in $R$, and take the coset of the result. By the theorem on congruences, a different choice of representatives gives congruent results, hence the same coset. So the operations are well defined, which is the course text's Theorem 6.8. The name **quotient ring** is justified by the next theorem; Judson calls it the factor ring.

**Theorem.** $R/I$ is a ring, with zero element $0 + I = I$ and with $-(a + I) = (-a) + I$. If $R$ is commutative, so is $R/I$. If $R$ has an identity, then $1_R + I$ is an identity of $R/I$.

*Proof.* Let $\pi: R \to R/I$ be the function $\pi(a) = a + I$. The definitions of the operations say exactly that

$$\pi(a + b) = \pi(a) + \pi(b), \qquad \pi(ab) = \pi(a)\pi(b),$$

and $\pi$ is onto, since every coset is the coset of one of its elements. Each ring axiom is an equation between expressions built with sums and products, such as $(a + I)\big((b + I) + (c + I)\big) = (a + I)(b + I) + (a + I)(c + I)$. Writing every coset as $\pi$ of a representative and applying the two rules from the inside out turns each side into $\pi$ of the corresponding expression in $R$, here $\pi(a(b + c))$ and $\pi(ab + ac)$, and these are equal because the axiom holds in $R$. The same argument gives commutativity when $R$ is commutative. The element $\pi(0) = I$ is a zero because $\pi(a) + \pi(0) = \pi(a + 0) = \pi(a)$, negatives are $\pi(-a)$ because $\pi(a) + \pi(-a) = \pi(0)$, and $\pi(1_R)$ is an identity because $\pi(1_R)\pi(a) = \pi(a) = \pi(a)\pi(1_R)$. $\blacksquare$

This is the course text's Theorem 6.9 and Judson's Theorem 16.3.10, and it is the argument already given for $\mathbb{Z}_n$ and for $F[x]/(p(x))$. The proof established a fact worth naming.

**Theorem.** The map $\pi: R \to R/I$, $\pi(a) = a + I$, is a homomorphism of $R$ onto $R/I$, and the elements it sends to 0 are exactly the elements of $I$.

This is the **natural homomorphism** (course text, Theorem 6.12; Judson, Theorem 16.3.11). It is the map $\mathbb{Z} \to \mathbb{Z}_n$ that reduces an integer modulo $n$, and the map $F[x] \to F[x]/(p(x))$ that takes a remainder. Its second statement says that every ideal is the set of elements some homomorphism sends to 0, which the [[first-isomorphism-theorem-for-rings|next article]] turns around.

Two extreme cases: $R/R$ has a single coset and is the zero ring, in which $0 = 1$; and $R/\{0\}$ has one coset $\{a\}$ for each element $a$, so it is $R$ under new names. When $R$ has an identity and $I$ is proper, $1_R \notin I$, so $1_R + I \neq 0 + I$ and the quotient has $1 \neq 0$.

### The earlier constructions

The notation $\mathbb{Z}/(n)$, read "$\mathbb{Z}$ modulo $n$", names the ring $\mathbb{Z}_n$: same cosets, same operations. The ring $F[x]/(p(x))$ of [[polynomial-quotient-rings]] is the quotient of $F[x]$ by the principal ideal $(p(x))$, and the parentheses in its name, introduced there as shorthand for "the multiples of $p(x)$", now have their official meaning. What the earlier units knew and the general construction does not is a convenient set of representatives: the remainders $0, \ldots, n - 1$, or the polynomials of degree less than $\deg p$. In a general quotient, finding good representatives is part of the work.

## A quotient computed by hand

The ring $\mathbb{Z}[x]/(5, \, x^2 - 3)$ combines the two earlier constructions: the coefficients are reduced modulo 5, and $x^2$ is replaced by 3. Write $I = (5, x^2 - 3)$.

**Representatives.** Every polynomial is congruent modulo $I$ to exactly one polynomial $a + bx$ with $a, b \in \{0, 1, 2, 3, 4\}$.

*Proof.* *Existence.* Divide $f(x)$ by the monic polynomial $x^2 - 3$ in $\mathbb{Z}[x]$: $f = (x^2 - 3)q + (c + dx)$ with integers $c$ and $d$. The term $(x^2 - 3)q$ lies in $I$, and replacing $c$ and $d$ by their remainders $a$ and $b$ modulo 5 changes $c + dx$ by $5(\cdot)$, which also lies in $I$.

*Uniqueness.* If two representatives $a + bx$ and $a' + b'x$ in the allowed range are congruent, their difference $c + dx$ lies in $I$, with $c = a - a'$ and $d = b - b'$ between $-4$ and 4. It suffices to show that every element $c + dx$ of $I$ with integer $c, d$ has $5 \mid c$ and $5 \mid d$, for then $c = d = 0$. Elements of $I$ have the form $5g + (x^2 - 3)h$. Reducing all coefficients modulo 5 respects sums and products ([[irreducible-polynomials|reduction modulo a prime]]), so it sends $5g + (x^2 - 3)h$ to $(x^2 - 3)\bar h$, a multiple of $x^2 - 3$ in $\mathbb{Z}_5[x]$. A nonzero multiple of $x^2 - 3$ has degree at least 2, because degrees add in $\mathbb{Z}_5[x]$. So the reduction $\bar c + \bar d x$ of $c + dx$, of degree at most 1, is zero, which means 5 divides $c$ and $d$. $\blacksquare$

So the quotient has $5^2 = 25$ elements. To reduce a polynomial, reduce its coefficients and use $x^2 \equiv 3$, $x^3 \equiv 3x$: the script reduces $7x^3 + 6x^2 - 9$ to $2x^3 + x^2 + 1$ and then to $6x + 3 + 1 \equiv x + 4$. Products of representatives follow one rule,

$$(a + bx)(c + dx) = ac + (ad + bc)x + bd\,x^2 \equiv (ac + 3bd) + (ad + bc)x,$$

with the coefficients taken modulo 5. For example $(1 + x)(2 + x) = 2 + 3x + x^2 \equiv 5 + 3x \equiv 3x$, and $(1 + x)(2 + 3x) = 2 + 5x + 3x^2 \equiv 11 + 5x \equiv 1$.

**Every nonzero element is a unit.** The last product says that $1 + x$ has inverse $2 + 3x$. In general, $(a + bx)(a - bx) = a^2 - b^2x^2 \equiv a^2 - 3b^2$, a constant. If $a^2 - 3b^2 \equiv 0 \pmod 5$ with $(a, b) \neq (0, 0)$, then $b \not\equiv 0$ (otherwise $a^2 \equiv 0$ and $a \equiv 0$), and $(ab^{-1})^2 \equiv 3$ in $\mathbb{Z}_5$. But the squares in $\mathbb{Z}_5$ are 0, 1 and 4. So $a^2 - 3b^2$ is a nonzero element of the field $\mathbb{Z}_5$, and

$$(a + bx)^{-1} = (a^2 - 3b^2)^{-1}(a - bx).$$

For $1 + x$, $a^2 - 3b^2 = -2 \equiv 3$, whose inverse modulo 5 is 2, giving $2(1 - x) = 2 - 2x \equiv 2 + 3x$. For $2 + x$, $4 - 3 = 1$, so the inverse is $2 - x \equiv 2 + 4x$. The script confirms that all 24 nonzero elements are units and that the inverse of $2 + x$ is $2 + 4x$. The quotient is a field with 25 elements in which $x$ is a square root of 3, the same idea as $\mathbb{Q}(\sqrt 2)$ and as the nine-element field of [[finite-fields-and-field-extensions]], here reached in one step from the integers. Its 24 nonzero elements include eight whose powers run through all of them (the script finds the orders of the units: 1, 2, 3, 4, 6, 8, 12 and 24; $1 + x$ has order 24, $x$ has order 8 and $2 + x$ has order 3).

**The same construction with $x^2 - 4$.** Replace 3 by 4, which is a square modulo 5. The ring $\mathbb{Z}[x]/(5, x^2 - 4)$ again has the 25 representatives $a + bx$, by the same proof, and products obey the rule with $4bd$ in place of $3bd$. Now

$$(x - 2)(x + 2) = x^2 - 4 \equiv 0,$$

while neither $x - 2$ nor $x + 2$ is congruent to 0. The script counts 16 units and 8 zero divisors among the 24 nonzero elements, and four solutions of $y^2 = 4$, namely $2, 3, x$ and $4x$: a quadratic equation with four roots, which can happen only in a ring that is not an integral domain ([[irreducible-polynomials|a polynomial over a field has at most as many roots as its degree]]). The difference between the two quotients lies entirely in the ideals, and the next two sections name it.

## Prime ideals

**Definition.** An ideal $P$ of a commutative ring $R$ is **prime** if $P \neq R$ and, whenever $ab \in P$, then $a \in P$ or $b \in P$.

**Theorem.** Let $R$ be a commutative ring with identity and $P$ an ideal of $R$. Then $P$ is a prime ideal if and only if $R/P$ is an integral domain.

*Proof.* $R/P$ is commutative with identity $1 + P$, and $1 + P \neq 0 + P$ exactly when $1 \notin P$, that is, when $P \neq R$. It remains to match the other condition. The product $(a + P)(b + P) = ab + P$ is zero exactly when $ab \in P$, and a coset $a + P$ is zero exactly when $a \in P$. So "$ab \in P$ implies $a \in P$ or $b \in P$" says, word for word, "$(a + P)(b + P) = 0$ implies $a + P = 0$ or $b + P = 0$", which is the absence of zero divisors. $\blacksquare$

This is the course text's Theorem 6.14 and Judson's Proposition 16.4.4. The definition copies Euclid's lemma: with $P = (p)$ in $\mathbb{Z}$, "$ab \in (p)$ implies $a \in (p)$ or $b \in (p)$" is "$p \mid ab$ implies $p \mid a$ or $p \mid b$". More generally, in an integral domain a nonzero nonunit $p$ is a [[ideals-and-principal-ideal-domains|prime element]] exactly when $(p)$ is a prime ideal.

**Examples.**

- In $\mathbb{Z}$ the prime ideals are $(0)$ and $(p)$ for the primes $p$. For $n \ge 2$, $\mathbb{Z}/(n) = \mathbb{Z}_n$ is an integral domain exactly when $n$ is prime ([[units-and-zero-divisors-in-zn]]); $\mathbb{Z}/(1)$ is the zero ring, and $\mathbb{Z}/(0)$ is a copy of $\mathbb{Z}$. Since every ideal is $(n)$ for some $n \ge 0$, that is the complete list.
- In any integral domain $D$, the zero ideal is prime, since $D/(0)$ is a copy of $D$.
- $(5, x^2 - 4)$ is not a prime ideal of $\mathbb{Z}[x]$: it contains $(x - 2)(x + 2)$ but neither factor. The quotient's zero divisors say the same thing.
- In $\mathbb{Z}_{45}$, $(15) = \{0, 15, 30\}$ is not prime, since $3 \cdot 5 = 15$ lies in it and neither 3 nor 5 does.

## Maximal ideals

**Definition.** An ideal $M$ of a ring $R$ is **maximal** if $M \neq R$ and the only ideals containing $M$ are $M$ and $R$.

In the [[ideals-and-principal-ideal-domains|figure of the ideals of $\mathbb{Z}_{45}$]], the maximal ideals are $(3)$ and $(5)$, the two ideals directly below the top.

**Theorem.** Let $R$ be a commutative ring with identity and $M$ an ideal of $R$. Then $M$ is a maximal ideal if and only if $R/M$ is a field.

*Proof.* Suppose $M$ is maximal. Then $M \neq R$, so $R/M$ is a commutative ring with $1 + M \neq 0 + M$. Let $a + M$ be a nonzero coset, so $a \notin M$. Consider

$$K = \{\, m + ra : m \in M, \; r \in R \,\}.$$

It is an ideal: it contains $0 = 0 + 0a$; the difference $(m + ra) - (m' + r'a) = (m - m') + (r - r')a$ is in $K$; and $t(m + ra) = tm + (tr)a$ is in $K$ because $tm \in M$. It contains $M$ (take $r = 0$) and $a$ (take $m = 0$, $r = 1$), so it is strictly larger than $M$. By maximality $K = R$, so $1 = m + ra$ for some $m \in M$ and $r \in R$. Then $1 - ra = m \in M$, which says $(r + M)(a + M) = ra + M = 1 + M$. So every nonzero coset is a unit, and $R/M$ is a field.

Conversely, suppose $R/M$ is a field. Then $1 + M \neq 0 + M$, so $1 \notin M$ and $M \neq R$. Let $K$ be an ideal with $M \subsetneq K$, and choose $a \in K$ with $a \notin M$. The coset $a + M$ is nonzero, so it has an inverse $b + M$: $ab + M = 1 + M$, that is, $1 - ab \in M$. Now $1 - ab \in M \subseteq K$ and $ab \in K$ by absorption, so $1 = (1 - ab) + ab \in K$, and $K = R$. So $M$ is maximal. $\blacksquare$

This is the course text's Theorem 6.15 and Judson's Theorem 16.4.1. Since every field is an integral domain, it has an immediate consequence.

**Corollary.** In a commutative ring with identity, every maximal ideal is prime.

This is the course text's Corollary 6.16. The converse fails: in $\mathbb{Z}$, the zero ideal is prime but not maximal, since $(0) \subsetneq (2) \subsetneq \mathbb{Z}$, matching the fact that $\mathbb{Z}$ is an integral domain but not a field.

### The maximal ideals of $\mathbb{Z}$ and $F[x]$

**Corollary.** An ideal $(n)$ of $\mathbb{Z}$ with $n \ge 0$ is maximal if and only if $n$ is prime. If $F$ is a field, an ideal $(p(x))$ of $F[x]$ is maximal if and only if $p(x)$ is irreducible.

*Proof.* $\mathbb{Z}/(n) = \mathbb{Z}_n$ is a field exactly when $n$ is prime ([[units-and-zero-divisors-in-zn]]), and $\mathbb{Z}/(0)$, a copy of $\mathbb{Z}$, is not a field. The quotient $F[x]/(p(x))$ is a field exactly when $p(x)$ is irreducible ([[finite-fields-and-field-extensions]]); for $p = 0$ the quotient is a copy of $F[x]$, which is not a field, and for a nonzero constant $p$ the ideal is all of $F[x]$, which is not maximal by definition. $\blacksquare$

So the theorem that built finite fields, "$F[x]/(p(x))$ is a field exactly when $p(x)$ is irreducible", is a case of the theorem on maximal ideals, as the [[finite-fields-and-field-extensions|article on building fields]] anticipated, and the construction of fields from irreducible polynomials is the construction $R/M$ for a maximal ideal $M$. The ring $\mathbb{Z}[x]/(5, x^2 - 3)$ above is a field, so $(5, x^2 - 3)$ is a maximal ideal of $\mathbb{Z}[x]$; it is not principal, by the argument used for $(5, x - 2)$ in the previous article, so maximal ideals of $\mathbb{Z}[x]$ need not have the form $(p)$ or $(p(x))$.

### Principal ideal domains

In $\mathbb{Z}$ and in $F[x]$, the prime ideals other than $(0)$ turned out to be maximal. That is a property of every principal ideal domain.

**Proposition.** In a principal ideal domain, every nonzero prime ideal is maximal.

*Proof.* Let $D$ be a principal ideal domain and $P = (p)$ a nonzero prime ideal, so $p \neq 0$. Let $K$ be an ideal with $P \subseteq K$; it is principal, $K = (a)$. Since $p \in (a)$, $p = ab$ for some $b$. Then $ab \in P$, so $a \in P$ or $b \in P$. If $a \in P$, then $K = (a) \subseteq P$, so $K = P$. If $b \in P$, write $b = pc$; then $p = apc$, and cancelling $p \neq 0$ in the integral domain gives $ac = 1$, so $a$ is a unit and $K = D$. Since $P$ is prime it is proper, so $P$ is maximal. $\blacksquare$

In rings that are not principal ideal domains, prime ideals can sit strictly inside other proper ideals. The [[first-isomorphism-theorem-for-rings|next article]] shows that $\mathbb{Z}[x]/(x^2 + 1)$ is the ring of Gaussian integers, an integral domain but not a field, so $(x^2 + 1)$ is a nonzero prime ideal of $\mathbb{Z}[x]$ that is not maximal; it lies inside the maximal ideal $(7, x^2 + 1)$.

### Finite rings

**Proposition.** In a finite commutative ring with identity, every prime ideal is maximal.

*Proof.* If $P$ is prime, $R/P$ is an integral domain, and it is finite because it has at most as many elements as $R$. Every [[integral-domains-and-fields|finite integral domain is a field]], so $P$ is maximal. $\blacksquare$

In $\mathbb{Z}_{45}$ the maximal ideals are $(3)$ and $(5)$, since by the list of [[ideals-and-principal-ideal-domains|ideals of $\mathbb{Z}_{45}$]] the only ideal containing $(3)$ properly is the whole ring, and likewise for $(5)$, while each of the other proper ideals, $(9)$, $(15)$ and $(0)$, lies inside $(3)$. By the proposition these are also the only prime ideals. The script confirms that among the quotients by the six ideals, only those by $(3)$ and $(5)$, with 3 and 5 cosets, are integral domains.

## Ideals of a quotient

The ideals of $\mathbb{Z}_{45} = \mathbb{Z}/(45)$ matched the ideals of $\mathbb{Z}$ that contain $(45)$, divisor for divisor. This is an instance of the **correspondence theorem**: for an ideal $I$ of $R$, the map $J \mapsto J/I = \{a + I : a \in J\}$ is a one-to-one correspondence between the ideals of $R$ that contain $I$ and the ideals of $R/I$, and it preserves inclusion (Judson, 2026, Theorem 16.3.15). Under it, maximal ideals correspond to maximal ideals, which is another way to see that the maximal ideals of $\mathbb{Z}_{45}$ come from the primes 3 and 5 dividing 45. The theorem is not proved here; it is the ring version of a statement about subgroups proved later in the course.

## Summary

| Ideal $I$ of $R$ | $R/I$ | prime? | maximal? |
|---|---|---|---|
| $(p)$ in $\mathbb{Z}$, $p$ prime | $\mathbb{Z}_p$, a field | yes | yes |
| $(0)$ in $\mathbb{Z}$ | a copy of $\mathbb{Z}$ | yes | no |
| $(n)$ in $\mathbb{Z}$, $n$ composite | $\mathbb{Z}_n$, with zero divisors | no | no |
| $(p(x))$ in $F[x]$, $p$ irreducible | a field | yes | yes |
| $(5, x - 2)$ in $\mathbb{Z}[x]$ | five cosets, like $\mathbb{Z}_5$ | yes | yes |
| $(5, x^2 - 3)$ in $\mathbb{Z}[x]$ | a field with 25 elements | yes | yes |
| $(5, x^2 - 4)$ in $\mathbb{Z}[x]$ | 25 elements, 8 zero divisors | no | no |
| $(3)$ and $(5)$ in $\mathbb{Z}_{45}$ | $\mathbb{Z}_{45}/(3)$, $\mathbb{Z}_{45}/(5)$, fields | yes | yes |

The claim that the quotient by $(5, x - 2)$ is a copy of $\mathbb{Z}_5$, made informally in the opening section, and that $\mathbb{Z}_{45}/(d)$ is a copy of $\mathbb{Z}_d$, are proved in [[first-isomorphism-theorem-for-rings]].

## Where it leads

- The [[first-isomorphism-theorem-for-rings|first isomorphism theorem]] identifies quotient rings with images of homomorphisms, which is usually the quickest way to recognize $R/I$: it shows at once that $\mathbb{Z}[i]/(3 + 2i) \cong \mathbb{Z}_{13}$ and $\mathbb{Z}[x]/(x^2 + 1) \cong \mathbb{Z}[i]$.
- Groups have the same construction: the cosets of a [[normal-subgroups-and-quotient-groups|normal subgroup]] form a quotient group, and normality plays the part that absorption plays here. The equal sizes of cosets lead to [[lagranges-theorem|Lagrange's theorem]].
- Fields built as $R/M$ for a maximal ideal $M$ include every finite field and every field obtained by adjoining a root of an irreducible polynomial ([[finite-fields-and-field-extensions]]).

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §§6.1 to 6.3. Brooks/Cole, Cengage Learning. The course text: congruence modulo an ideal is an equivalence relation (Theorem 6.4) compatible with sums and products (Theorem 6.5); cosets (Theorem 6.6, Corollary 6.7); well-defined coset operations (Theorem 6.8) and the quotient ring (Theorem 6.9); the natural homomorphism (Theorem 6.12); prime ideals and integral domains (Theorem 6.14), maximal ideals and fields (Theorem 6.15), maximal ideals are prime (Corollary 6.16).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §16.3: the quotient or factor ring (Theorem 16.3.10), the natural homomorphism (Theorem 16.3.11), the correspondence theorem (Theorem 16.3.15); §16.4: maximal ideals and fields (Theorem 16.4.1), prime ideals and integral domains (Proposition 16.4.4), the prime ideals of $\mathbb{Z}$ (Example 16.4.5), maximal ideals are prime (Corollary 16.4.6).
