---
title: Kernels and the First Isomorphism Theorem for Rings
summary: The kernel of a ring homomorphism, the set of elements sent to 0, is an ideal, and it decides when two elements have the same image and when the map is one-to-one. The first isomorphism theorem, proved in full, identifies the image of any homomorphism with the quotient by its kernel. Applications: the Gaussian integers modulo 3 + 2i as Z_13, the complex numbers and Q(sqrt 2) as quotients of polynomial rings at one stroke, Z_n/(d) as Z_d, the Gaussian integers modulo n and which of those quotients are fields, a prime ideal of Z[x] that is not maximal, homomorphisms out of a field and the Frobenius automorphism, and the Chinese remainder theorem for any commutative ring.
tags: abstract algebra, rings, homomorphisms, kernels, first isomorphism theorem, quotient rings, Chinese remainder theorem, Gaussian integers, proofs
topic: ideals-and-quotient-rings
---

Since $5^2 = 25 \equiv -1 \pmod{13}$, the number 5 can play the part of $i$ modulo 13, and the rule $g(a + bi) = [a + 5b]$ defines a [[ring-homomorphisms|homomorphism]] $g: \mathbb{Z}[i] \to \mathbb{Z}_{13}$, as checked below. It sends $4 + 3i$ to $[19] = [6]$, and it sends the integer 6 to $[6]$ as well. The two inputs differ by $-2 + 3i$, which $g$ sends to $[13] = [0]$, and which is the multiple $i(3 + 2i)$ of $3 + 2i$. That is no accident. Since $g$ respects subtraction, $g(z) = g(w)$ exactly when $g(z - w) = 0$, and the elements sent to 0 are, as shown below, the multiples of $3 + 2i$. So $g$ gives the same value to two Gaussian integers exactly when they lie in the same coset of the ideal $(3 + 2i)$. The values of $g$ correspond one for one with the cosets, and the correspondence respects sums and products. In other words $\mathbb{Z}[i]/(3 + 2i) \cong \mathbb{Z}_{13}$.

The argument used nothing about $g$ except that it is a homomorphism. The set of elements a homomorphism sends to 0 is its **kernel**; it is always an ideal, and the quotient by it is always isomorphic to the image. That is the **first isomorphism theorem**, and it is the main tool for recognizing a quotient ring: to identify $R/I$, find a homomorphism out of $R$ whose kernel is $I$ and whose image is known. The theorem also explains, in one proof, the isomorphisms that earlier units checked by hand, such as $\mathbb{R}[x]/(x^2 + 1) \cong \mathbb{C}$, and it gives the Chinese remainder theorem its general form.

This is the third article of [[ideals-and-quotient-rings|Ideals and Quotient Rings]]. It covers the second half of §6.2 of the course text (Hungerford, 2014), with Judson (2026, §16.3) as a free companion, and the Chinese remainder theorem for rings from the course text's optional §14.3. It uses [[ring-homomorphisms|homomorphisms and their first properties]], [[ideals-and-principal-ideal-domains|ideals]] and [[quotient-rings|quotient rings]]. Throughout, $f: R \to S$ is a homomorphism of rings.

## Kernels

**Definition.** The **kernel** of $f$ is

$$\ker f = \{\, r \in R : f(r) = 0_S \,\}.$$

It always contains $0_R$, because $f(0_R) = 0_S$ ([[ring-homomorphisms|first properties]]).

**Theorem.** $\ker f$ is an ideal of $R$.

*Proof.* Apply the [[ideals-and-principal-ideal-domains|ideal test]]. The kernel is nonempty. If $a, b \in \ker f$, then $f(a - b) = f(a) - f(b) = 0 - 0 = 0$. If $a \in \ker f$ and $r \in R$, then $f(ra) = f(r) f(a) = f(r) \cdot 0 = 0$ and likewise $f(ar) = 0$. $\blacksquare$

This is the course text's Theorem 6.10 and Judson's Proposition 16.3.8. Absorption comes from the fact that 0 times anything is 0 in $S$. The image $f(R)$, by contrast, is a [[ring-homomorphisms|subring]] of $S$ but usually not an ideal: the inclusion of $\mathbb{Z}$ in $\mathbb{Q}$ has image $\mathbb{Z}$.

**Theorem.** For $a, b \in R$, $f(a) = f(b)$ if and only if $a - b \in \ker f$, that is, if and only if $a + \ker f = b + \ker f$. In particular, $f$ is one-to-one if and only if $\ker f = \{0_R\}$.

*Proof.* $f(a) = f(b)$ is equivalent to $f(a) - f(b) = 0$, that is, $f(a - b) = 0$. If $\ker f = \{0\}$, then $f(a) = f(b)$ forces $a - b = 0$, so $f$ is one-to-one. Conversely, if $f$ is one-to-one and $f(a) = 0 = f(0)$, then $a = 0$. $\blacksquare$

This is the course text's Theorem 6.11. It reduces the test for one-to-one maps to a single equation: instead of comparing all pairs, check which elements go to 0. The level sets of $f$, the sets of elements with a common value, are exactly the cosets of the kernel.

### Examples

| Homomorphism | Kernel |
|---|---|
| $\mathbb{Z} \to \mathbb{Z}_n$, $a \mapsto [a]$ | $(n)$ |
| $\mathbb{Z}_{45} \to \mathbb{Z}_9$, $[a]_{45} \mapsto [a]_9$ | $([9]) = \{0, 9, 18, 27, 36\}$ |
| $\mathbb{Z}[i] \to \mathbb{Z}_{13}$, $a + bi \mapsto [a + 5b]$ | $(3 + 2i)$ |
| $\mathbb{Q}[x] \to \mathbb{R}$, $f \mapsto f(\sqrt 2)$ | $(x^2 - 2)$ |
| $\mathbb{Z}[x] \to \mathbb{Z}_5$, $f \mapsto [f(2)]$ | $(5, x - 2)$ |
| $R \to R/I$, the natural homomorphism | $I$ |
| $\mathbb{Z} \to R$, $n \mapsto n1_R$ | $(c)$, $c$ the characteristic of $R$ |
| the Frobenius map of $\mathbb{Z}_3[i]$ | $\{0\}$ |

The first is the [[modular-arithmetic|reduction map]]; the second is the [[ring-homomorphisms|change of modulus]], and its kernel consists of the classes of multiples of 9, which the script lists. The kernel of the third is found below, and those of the next two in [[ideals-and-principal-ideal-domains]]. The natural homomorphism shows that every ideal is a kernel. The kernel of $n \mapsto n1_R$ is the set of $n$ with $n1_R = 0$, which [[ring-homomorphisms|the article on homomorphisms]] showed to be the multiples of the characteristic $c$; when $c = 0$ the kernel is $(0) = \{0\}$. The Frobenius map of $\mathbb{Z}_3[i]$ is the bijection $a + bi \mapsto a - bi$, and its kernel is $\{0\}$.

### Homomorphisms out of a field

A field has only two ideals, so a homomorphism out of a field has only two possible kernels.

**Proposition.** Let $F$ be a field and $f: F \to S$ a homomorphism. Then either $f$ sends every element to 0, or $f$ is one-to-one.

*Proof.* $\ker f$ is an ideal of $F$, so it is $\{0\}$ or $F$ ([[ideals-and-principal-ideal-domains|ideals containing a unit]]). In the first case $f$ is one-to-one; in the second it is the zero map. $\blacksquare$

The proposition explains a computation of the [[ring-homomorphisms|previous unit]], where the Frobenius map $\Phi(a) = a^3$ of the nine-element field $\mathbb{Z}_3[i]$ turned out, element by element, to be the bijection $a + bi \mapsto a - bi$. In any finite field of characteristic $p$, the Frobenius map $\Phi(a) = a^p$ is a homomorphism (by the proposition proved there) and is not the zero map, since $\Phi(1) = 1$. So it is one-to-one, and a one-to-one function from a finite set to itself is onto. Every finite field therefore has the Frobenius map as an automorphism, with no computation. The script confirms the instance for the 49-element field $\mathbb{Z}_7[i]$ met below: $(a + bi)^7 = a - bi$ for all 49 elements, for example $(2 + 3i)^7 = 2 - 3i = 2 + 4i$.

## The first isomorphism theorem

**Theorem (first isomorphism theorem).** Let $f: R \to S$ be a homomorphism of rings with kernel $K$. Then the rule

$$\bar f(a + K) = f(a)$$

defines an isomorphism $\bar f$ from $R/K$ onto the image $f(R)$, and $f = \bar f \circ \pi$, where $\pi: R \to R/K$ is the natural homomorphism. In particular, if $f$ is onto, then $R/K \cong S$.

*Proof.* *Well defined and one-to-one.* By the previous theorem, $a + K = b + K$ if and only if $f(a) = f(b)$. Read from left to right, this says that the value $\bar f(a + K)$ does not depend on the representative $a$, so $\bar f$ is a function. Read from right to left, it says that $\bar f$ is one-to-one.

*A homomorphism.* For cosets $a + K$ and $b + K$,

$$\bar f\big((a + K) + (b + K)\big) = \bar f\big((a + b) + K\big) = f(a + b) = f(a) + f(b) = \bar f(a + K) + \bar f(b + K),$$

and the same computation with products in place of sums shows $\bar f\big((a + K)(b + K)\big) = \bar f(a + K)\,\bar f(b + K)$.

*Onto $f(R)$.* Every element of $f(R)$ is $f(a) = \bar f(a + K)$ for some $a$.

So $\bar f$ is a bijective homomorphism from $R/K$ to $f(R)$, an isomorphism. Finally $\bar f(\pi(a)) = \bar f(a + K) = f(a)$ for every $a$. $\blacksquare$

The course text states the theorem for onto homomorphisms (Theorem 6.13); Judson (2026, Theorem 16.3.12) states it with the image, as here, and adds that $\bar f$ is the only isomorphism with $f = \bar f \circ \pi$, which holds because $\pi$ is onto, so the values of $\bar f$ are forced. The factorization $f = \bar f \circ \pi$ describes every homomorphism as two steps: first collapse each coset of the kernel to a point, which is the only information $f$ loses, and then rename the result without loss.

### How to use it

To show that $R/I \cong T$ for a given ideal $I$ and a known ring $T$:

1. write down a homomorphism $f: R \to T$;
2. show that $f$ is onto;
3. show that $\ker f = I$. Usually one inclusion, $I \subseteq \ker f$, is a direct check on the generators of $I$, and the other needs an argument such as a division.

The theorem then supplies the isomorphism $a + I \mapsto f(a)$, with no need to check by hand that it is well defined or respects the operations. The examples below follow this recipe.

## Quotients recognized

### The Gaussian integers modulo $3 + 2i$

**Proposition.** The rule $g(a + bi) = [a + 5b]$ defines a homomorphism from $\mathbb{Z}[i]$ onto $\mathbb{Z}_{13}$ with kernel $(3 + 2i)$. So

$$\mathbb{Z}[i]/(3 + 2i) \cong \mathbb{Z}_{13}, \qquad (a + bi) + (3 + 2i) \mapsto [a + 5b].$$

*Proof.* *A homomorphism.* The value $a + 5b$ is additive in the pair $(a, b)$, so $g$ respects sums. The product $(a + bi)(c + di) = (ac - bd) + (ad + bc)i$ goes to $[ac - bd + 5ad + 5bc]$, while $[a + 5b][c + 5d] = [ac + 5ad + 5bc + 25bd]$. The two differ by $[26bd] = [0]$, since $26 = 2 \cdot 13$. *Onto.* The integer $k$ goes to $[k]$.

*The kernel.* $g(3 + 2i) = [13] = [0]$, and the kernel is an ideal, so it contains $(3 + 2i)$. For the other inclusion, two products do the work: $(3 + 2i)(3 - 2i) = 13$ and $(3 + 2i)(1 - i) = 5 - i$. If $g(a + bi) = [0]$, then $a + 5b = 13k$ for an integer $k$, and

$$a + bi = (a + 5b) - b(5 - i) = (3 + 2i)\big(k(3 - 2i) - b(1 - i)\big),$$

a multiple of $3 + 2i$. The first isomorphism theorem gives the isomorphism. $\blacksquare$

Each coset contains exactly one of the integers $0, 1, \ldots, 12$: since $g(k) = [k]$, the coset of $a + bi$ contains the integer $k$ in that range with $k \equiv a + 5b \pmod{13}$. In the opening example, $4 + 3i$ and 6 lie in the coset of 6. As $\mathbb{Z}_{13}$ is a field, $(3 + 2i)$ is a [[quotient-rings|maximal ideal]] of $\mathbb{Z}[i]$, and so $3 + 2i$ is a prime element of the Gaussian integers, although 13, its product with $3 - 2i$, is a prime of $\mathbb{Z}$ that is not prime in $\mathbb{Z}[i]$ (see below). The kernel computed in [[ring-homomorphisms]] for the map $a + bi \mapsto [a + 2b]$ onto $\mathbb{Z}_5$ gives $\mathbb{Z}[i]/(2 - i) \cong \mathbb{Z}_5$ by the same theorem.

### Evaluation at a root

[[polynomial-quotient-rings|Congruence-class arithmetic]] identified $\mathbb{R}[x]/(x^2 + 1)$ with $\mathbb{C}$ and $\mathbb{Q}[x]/(x^2 - 2)$ with $\mathbb{Q}(\sqrt 2)$ by checking sums and products of classes. The theorem does both at once and explains what they have in common.

**Proposition.** Let $F$ be a subfield of a field $E$ and $c \in E$, and let $\varepsilon: F[x] \to E$ be evaluation at $c$, $\varepsilon(f) = f(c)$. Write $F[c] = \{f(c) : f \in F[x]\}$ for its image. If some nonzero polynomial over $F$ has $c$ as a root, then $\ker \varepsilon = (p(x))$ for an irreducible $p(x)$, and

$$F[x]/(p(x)) \cong F[c],$$

so $F[c]$ is a field.

*Proof.* Evaluation at $c$ is a homomorphism ([[polynomial-rings|evaluation]]), so its kernel is an ideal of $F[x]$, hence principal: $\ker \varepsilon = (p(x))$ ([[ideals-and-principal-ideal-domains|principal ideal domains]]). It is nonzero by hypothesis, so $p \neq 0$. By the first isomorphism theorem, $F[x]/(p) \cong F[c]$. The ring $F[c]$ is a subring of the field $E$ containing 1, so it is an integral domain, and therefore $(p)$ is a nonzero prime ideal ([[quotient-rings|prime ideals]]). In the principal ideal domain $F[x]$ a nonzero prime ideal is maximal, so $F[x]/(p)$, and with it $F[c]$, is a field, and $p(x)$ is irreducible. $\blacksquare$

The generator $p(x)$, taken monic, is the polynomial of least degree with $c$ as a root, called the **minimal polynomial** of $c$ over $F$. Two cases:

- **$\mathbb{Q}$ and $\sqrt 2$.** The [[ideals-and-principal-ideal-domains|previous article]] found the kernel of evaluation at $\sqrt 2$ to be $(x^2 - 2)$, so $\mathbb{Q}[x]/(x^2 - 2) \cong \mathbb{Q}[\sqrt 2] = \{a + b\sqrt 2 : a, b \in \mathbb{Q}\}$, and this ring is a field.
- **$\mathbb{R}$ and $i$.** Evaluation $\mathbb{R}[x] \to \mathbb{C}$ at $i$ is onto, since $a + bx \mapsto a + bi$. Its kernel contains $x^2 + 1$ and no nonzero polynomial of degree less than 2, since $a + bi = 0$ forces $a = b = 0$. So the kernel is $(x^2 + 1)$, and $\mathbb{R}[x]/(x^2 + 1) \cong \mathbb{C}$.

This is the converse direction of [[finite-fields-and-field-extensions|Kronecker's theorem]]. Kronecker started from an irreducible $p(x)$ and built a field $F[x]/(p(x))$ in which $p$ has a root; the proposition starts from a root $c$ in a known field and shows that the field it generates is of Kronecker's kind.

### Changing the modulus

**Proposition.** If $d$ is a positive divisor of $n$, then $\mathbb{Z}_n/([d]) \cong \mathbb{Z}_d$.

*Proof.* The change of modulus $[a]_n \mapsto [a]_d$ is a [[ring-homomorphisms|homomorphism]] from $\mathbb{Z}_n$ onto $\mathbb{Z}_d$. Its kernel consists of the $[a]_n$ with $d \mid a$, which is the ideal $([d]_n)$ of $\mathbb{Z}_n$. $\blacksquare$

So $\mathbb{Z}_{45}/(9) \cong \mathbb{Z}_9$: the nine cosets of $\{0, 9, 18, 27, 36\}$ listed in [[quotient-rings]] are the remainders modulo 9. This confirms the quotients drawn beside the ideals of $\mathbb{Z}_{45}$ in the [[ideals-and-principal-ideal-domains|figure of the first article]], and with them the list of prime and maximal ideals: $\mathbb{Z}_{45}/(d) \cong \mathbb{Z}_d$ is a field exactly when $d$ is 3 or 5.

### A quotient of $\mathbb{Z}[x]$ with five elements

The opening of [[quotient-rings]] observed that the cosets of $J = (5, x - 2)$ in $\mathbb{Z}[x]$ behave like $\mathbb{Z}_5$. The map $f \mapsto [f(2)]$ is a homomorphism from $\mathbb{Z}[x]$ to $\mathbb{Z}_5$, as a composite of evaluation at 2 and reduction modulo 5 ([[ring-homomorphisms|composites of homomorphisms]]). It is onto, since the constant $k$ goes to $[k]$, and its kernel is $J$ by definition. So $\mathbb{Z}[x]/(5, x - 2) \cong \mathbb{Z}_5$, and $(5, x - 2)$ is a maximal ideal of $\mathbb{Z}[x]$, generated by two elements and by no single one.

## The Gaussian integers modulo $n$

The [[integral-domains-and-fields|rings $\mathbb{Z}_n[i]$]], pairs $a + bi$ with coordinates in $\mathbb{Z}_n$ and the rule $i^2 = -1$, were introduced as a family of finite rings. They are quotients of the Gaussian integers.

**Proposition.** For $n \ge 2$, the map $\rho(a + bi) = [a] + [b]i$ is a homomorphism from $\mathbb{Z}[i]$ onto $\mathbb{Z}_n[i]$ with kernel $(n)$. So $\mathbb{Z}[i]/(n) \cong \mathbb{Z}_n[i]$.

*Proof.* The sum and product of $a + bi$ and $c + di$ are given by the formulas $(a + c) + (b + d)i$ and $(ac - bd) + (ad + bc)i$ in both rings, with the coordinates reduced modulo $n$ in $\mathbb{Z}_n[i]$; since reduction modulo $n$ respects sums and products of integers, $\rho$ respects both operations. It is onto, since $[a] + [b]i$ is the image of $a + bi$. Its kernel consists of the $a + bi$ with $n \mid a$ and $n \mid b$. These are exactly the multiples of $n$ in $\mathbb{Z}[i]$: a multiple $n(c + di) = nc + ndi$ has both coordinates divisible by $n$, and $nc + ndi$ is the multiple $n(c + di)$. $\blacksquare$

With the theorem of [[integral-domains-and-fields]] that $\mathbb{Z}_p[i]$ is a field exactly when $p \equiv 3 \pmod 4$, for $p$ an odd prime, this decides which primes of $\mathbb{Z}$ generate maximal ideals of $\mathbb{Z}[i]$.

**Corollary.** For an odd prime $p$, the ideal $(p)$ of $\mathbb{Z}[i]$ is maximal if and only if $p \equiv 3 \pmod 4$. For $p \equiv 1 \pmod 4$, and for $p = 2$, it is not even prime.

*Proof.* $\mathbb{Z}[i]/(p) \cong \mathbb{Z}_p[i]$ is a field exactly when $p \equiv 3 \pmod 4$. In the remaining cases $\mathbb{Z}_p[i]$ has zero divisors, so it is not an integral domain and $(p)$ is not prime. $\blacksquare$

The script confirms the three cases it is given. For $p = 7$, all 48 nonzero elements of $\mathbb{Z}_7[i]$ are units, so $\mathbb{Z}[i]/(7)$ is a field with 49 elements; $-1$ is not a square modulo 7. For $p = 13$, $-1 \equiv 5^2 \equiv 8^2$, and the factorization $13 = (3 + 2i)(3 - 2i)$ shows directly that $(13)$ is not prime: the product lies in $(13)$, but neither factor is a multiple of 13 in $\mathbb{Z}[i]$, since $\tfrac{3}{13}$ is not an integer. The script counts 144 units and 24 zero divisors in $\mathbb{Z}_{13}[i]$. For $p = 2$, $(1 + i)^2 = 2i$ lies in $(2)$ while $1 + i$ does not; in $\mathbb{Z}_2[i]$, with four elements, $1 + i$ is a nonzero element whose square is 0.

## A prime ideal that is not maximal

In a principal ideal domain the nonzero prime ideals are maximal ([[quotient-rings]]). The polynomial ring $\mathbb{Z}[x]$ is not a principal ideal domain, and the Gaussian integers supply a prime ideal of it that is not maximal.

**Proposition.** Evaluation at $i$ is a homomorphism from $\mathbb{Z}[x]$ onto $\mathbb{Z}[i]$ with kernel $(x^2 + 1)$. So $\mathbb{Z}[x]/(x^2 + 1) \cong \mathbb{Z}[i]$, and $(x^2 + 1)$ is a prime ideal of $\mathbb{Z}[x]$ that is not maximal.

*Proof.* $\mathbb{Z}$ is a subring of the commutative ring $\mathbb{Z}[i]$, so evaluation at $i$ is a homomorphism ([[ring-homomorphisms|evaluation]]). It is onto, since $a + bx \mapsto a + bi$. Every multiple of $x^2 + 1$ goes to 0, since $i^2 + 1 = 0$. Conversely, let $f(i) = 0$. Dividing $f$ by the monic polynomial $x^2 + 1$ in $\mathbb{Z}[x]$ gives $f = (x^2 + 1)q + (c + dx)$ with integers $c$ and $d$, and then $0 = f(i) = c + di$, so $c = d = 0$ and $f \in (x^2 + 1)$. The theorem gives the isomorphism. The Gaussian integers are an integral domain but not a field (2 has no inverse, since $2(a + bi) = 1$ would need $2a = 1$), so the ideal is prime and not maximal. $\blacksquare$

For example, $f = x^4 + 3x^3 + x + 5$ has $f(i) = 1 - 3i + i + 5 = 6 - 2i$, and the script's division gives $f = (x^2 + 1)(x^2 + 3x - 1) + (6 - 2x)$: the remainder, read with $x = i$, is the value.

The ideal $(x^2 + 1)$ lies inside a maximal ideal. Compose evaluation at $i$ with the map $\rho$ of the previous section for $n = 7$: $f \mapsto f(i)$ reduced modulo 7 is a homomorphism from $\mathbb{Z}[x]$ onto $\mathbb{Z}_7[i]$. Its kernel is $(7, x^2 + 1)$. Indeed, a combination $7g + (x^2 + 1)h$ goes to $7g(i)$, whose coordinates are multiples of 7. Conversely, if $f(i) = c + di$ has $7 \mid c$ and $7 \mid d$, then dividing as before, $f = (x^2 + 1)q + (c + dx)$, and $c + dx = 7(c/7 + (d/7)x)$, so $f \in (7, x^2 + 1)$. For instance $x^4 + 7x + 6 = (x^2 + 1)(x^2 - 1) + 7(x + 1)$, with value $7 + 7i$ at $i$. Since $\mathbb{Z}_7[i]$ is a field,

$$(x^2 + 1) \subsetneq (7, \, x^2 + 1) \subsetneq \mathbb{Z}[x],$$

with quotients $\mathbb{Z}[i]$, an integral domain, and $\mathbb{Z}_7[i]$, a field with 49 elements.

## The Chinese remainder theorem for rings

The [[chinese-remainder-theorem|Chinese remainder theorem]] was proved twice, for integers and for polynomials, with the same three ingredients: Bezout's identity $ms + nt = 1$, the idempotents $e_1 = nt$ and $e_2 = ms$, and a counting or divisibility argument for one-to-one. The first isomorphism theorem turns the two proofs into one, valid in any commutative ring.

**Theorem.** Let $R$ be a commutative ring with identity and $I$, $J$ ideals of $R$ for which there are $a \in I$ and $b \in J$ with $a + b = 1$. Then

$$R/(I \cap J) \cong R/I \times R/J, \qquad r + (I \cap J) \mapsto (r + I, \; r + J).$$

*Proof.* Let $h(r) = (r + I, r + J)$. Each coordinate is a natural homomorphism, so $h$ is a homomorphism into the [[subrings-and-direct-products|direct product]] (by the lemma on maps into a product in [[chinese-remainder-theorem]]). Its kernel consists of the $r$ with $r + I = I$ and $r + J = J$, that is, $r \in I$ and $r \in J$, so $\ker h = I \cap J$; in particular $I \cap J$ is an ideal, being a kernel. For onto, the element $b = 1 - a$ satisfies $b + I = 1 + I$, since $1 - b = a \in I$, and $b + J = 0 + J$, since $b \in J$; likewise $a + I = 0 + I$ and $a + J = 1 + J$. Given cosets $u + I$ and $v + J$, the element $r = ub + va$ has

$$h(r) = (u + I, \; 0 + J) + (0 + I, \; v + J) = (u + I, \; v + J),$$

using that $h$ respects sums and products. The first isomorphism theorem gives the isomorphism. $\blacksquare$

The elements $b$ and $a$ play the roles of the idempotents $e_1$ and $e_2$, and the hypothesis $a + b = 1$ replaces Bezout's identity. For $R = \mathbb{Z}$, $I = (m)$ and $J = (n)$ with $ms + nt = 1$, take $a = ms$ and $b = nt$; the intersection $(m) \cap (n)$ consists of the common multiples of $m$ and $n$, which are the multiples of $mn$ when $\gcd(m, n) = 1$ ([[fermats-little-theorem|lemma on relatively prime moduli]]), and the theorem becomes $\mathbb{Z}_{mn} \cong \mathbb{Z}_m \times \mathbb{Z}_n$. The course text treats this version in §14.3, and Judson (2026, §16.7, Exercise 39) poses it.

**An example in $\mathbb{Z}[x]$.** Take $I = (x)$ and $J = (x - 1)$. Then $a = x \in I$ and $b = 1 - x \in J$ have $a + b = 1$. Dividing by $x$ or by $x - 1$ shows that $I$ is the set of polynomials with $f(0) = 0$ and $J$ the set with $f(1) = 0$, so evaluation at 0 and at 1 identify $\mathbb{Z}[x]/(x)$ and $\mathbb{Z}[x]/(x - 1)$ with $\mathbb{Z}$, by the first isomorphism theorem. The intersection $I \cap J$ is $(x^2 - x)$: dividing $f$ by the monic $x^2 - x$ gives $f = (x^2 - x)q + c + dx$, with $f(0) = c$ and $f(1) = c + d$, which are both 0 exactly when $c = d = 0$. So

$$\mathbb{Z}[x]/(x^2 - x) \cong \mathbb{Z} \times \mathbb{Z}, \qquad f + (x^2 - x) \mapsto \big(f(0), \, f(1)\big).$$

The pair $(a', b')$ comes from $a' + (b' - a')x$. For example $f = x^3 + 2x + 5$ goes to $(5, 8)$, and its remainder on division by $x^2 - x$ is $5 + 3x$, as the script finds. The class of $x$ corresponds to $(0, 1)$ and the class of $1 - x$ to $(1, 0)$: they are idempotents, $x^2 \equiv x$, with product $x(1 - x) \equiv 0$ and sum 1, the counterparts of 36 and 10 in $\mathbb{Z}_{45}$. The script checks that products of the classes $a + bx$, for coefficients from $-3$ to 3, match the coordinatewise products in all 2,401 cases.

## Every image is a quotient

The theorem says that the homomorphic images of a ring $R$, up to isomorphism, are exactly its quotients $R/I$: every image is a quotient by the kernel, and every quotient is the image of the natural homomorphism. Knowing the ideals of $R$ therefore means knowing every ring that $R$ can be mapped onto.

- **Images of $\mathbb{Z}$.** The ideals of $\mathbb{Z}$ are the $(n)$, so the images of $\mathbb{Z}$ are $\mathbb{Z}$ and the rings $\mathbb{Z}_n$. Applied to $n \mapsto n1_R$ in a ring $R$ with identity, the theorem says that the multiples of $1_R$ form a copy of $\mathbb{Z}$ (characteristic 0) or of $\mathbb{Z}_c$ (characteristic $c$), the dichotomy that [[ring-homomorphisms]] found by a direct argument. The script records the cases $\mathbb{Z}_{45}$ (kernel $(45)$), $\mathbb{Z}_7[i]$ (kernel $(7)$) and $\mathbb{Z} \times \mathbb{Z}$ (kernel $(0)$).
- **Images of $\mathbb{Z}_{45}$.** The six ideals give the six images $\mathbb{Z}_d$, $d \mid 45$, as in the [[ideals-and-principal-ideal-domains|figure of the first article]].

There are further isomorphism theorems, describing the quotient of a sum $(I + J)/J$ and quotients of quotients (Judson, 2026, Theorems 16.3.13 and 16.3.14); they follow from the first, and the course did not need them.

## The same theorem for groups

Groups have homomorphisms, kernels and quotients too, and the theorem holds there with the same proof. The kernel of a group homomorphism is a [[normal-subgroups-and-quotient-groups|normal subgroup]], the subgroups one can work modulo, and the [[first-isomorphism-theorem-for-groups|first isomorphism theorem for groups]] identifies the quotient by the kernel with the image. Judson proves the group version first and derives the ring version from it, by applying the group theorem to the additive groups and then checking products; the proof here is self-contained, since groups come later in this course.

## Where it leads

- [[group-homomorphisms|Group homomorphisms]] and [[normal-subgroups-and-quotient-groups|quotient groups]] repeat the theory of this unit with one operation instead of two.
- Fields of the form $F[x]/(p(x))$, now recognized as $F[c]$ for a root $c$, are the starting point of field theory and Galois theory, which study the automorphisms, such as the Frobenius map, of such fields.
- The Chinese remainder theorem for rings, with its applications, is developed further in the optional Chapter 14 of the course text.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.). Brooks/Cole, Cengage Learning. The course text: §6.2, the kernel is an ideal (Theorem 6.10), a homomorphism is one-to-one exactly when its kernel is zero (Theorem 6.11), the natural homomorphism (Theorem 6.12), the first isomorphism theorem for onto homomorphisms (Theorem 6.13); §14.3, the Chinese remainder theorem for rings (cited from the section title only).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §16.3: kernels (Proposition 16.3.8), the first isomorphism theorem with the image and the uniqueness of the induced map (Theorem 16.3.12), the second and third isomorphism theorems (Theorems 16.3.13 and 16.3.14); §16.7, Exercise 39, the Chinese remainder theorem for rings.
