---
title: Kernels and the First Isomorphism Theorem for Rings
summary: The kernel of a ring homomorphism, the set of elements sent to 0, is an ideal, and it decides when two elements have the same image and when the map is one-to-one. The first isomorphism theorem, proved in full, identifies the image of any homomorphism with the quotient by its kernel. Applications: Z[x] modulo (2, x^2 + x + 1) as the field with four elements, the complex numbers and Q(sqrt 2) as quotients of polynomial rings at one stroke, Z_n/(d) as Z_d, the Gaussian integers modulo n and which of those quotients are fields, a prime ideal of Z[x] that is not maximal, homomorphisms out of a field and the Frobenius automorphism, and the Chinese remainder theorem for any commutative ring.
tags: abstract algebra, rings, homomorphisms, kernels, first isomorphism theorem, quotient rings, Chinese remainder theorem, Gaussian integers, proofs
parent: ideals-and-quotient-rings
---

The kernel $\ker f = \{r \in R : f(r) = 0\}$ of a ring homomorphism $f: R \to S$ is an ideal, and $f(a) = f(b)$ exactly when $a - b \in \ker f$, so $f$ is one-to-one exactly when $\ker f = \{0\}$. The first isomorphism theorem: $a + \ker f \mapsto f(a)$ is an isomorphism of $R/\ker f$ onto the image $f(R)$. So to identify $R/I$, find a homomorphism onto a known ring with kernel $I$. Applications: $\mathbb{Z}[x]/(2, x^2 + x + 1)$ is the field with four elements; $\mathbb{R}[x]/(x^2 + 1) \cong \mathbb{C}$; $\mathbb{Z}_n/([d]) \cong \mathbb{Z}_d$; for an odd prime $p$, $\mathbb{Z}[i]/(p)$ is a field exactly when $p \equiv 3 \pmod 4$; $(x^2 + 1)$ is a prime ideal of $\mathbb{Z}[x]$ that is not maximal; and $R/(A \cap B) \cong R/A \times R/B$ in any commutative ring with identity where $a + b = 1$ for some $a \in A$, $b \in B$.

Take a polynomial with integer coefficients, reduce its coefficients modulo 2, and divide the result by $x^2 + x + 1$ in $\mathbb{Z}_2[x]$. The remainder names a class in the four-element field $K = \mathbb{Z}_2[x]/(x^2 + x + 1)$ of [[finite-fields-and-field-extensions]]. The rule $\varphi(f) = [\bar f]$ defines a [[ring-homomorphisms|homomorphism]] $\varphi: \mathbb{Z}[x] \to K$, as proved below. Since $x^3 = (x^2 + x + 1)(x + 1) + 1$ over $\mathbb{Z}_2$, it sends $x^3 + x$ to $[x + 1]$, and it sends $x + 3$ to $[x + 1]$ as well. The two inputs differ by $x^3 - 3 = (x^2 + x + 1)(x - 1) - 2$, which $\varphi$ sends to 0, and which lies in the ideal $J = (2, x^2 + x + 1)$ of the [[ideals-and-principal-ideal-domains|first article]]. That is no accident. Inputs with equal values always differ by an element of $J$, and so the quotient ring $\mathbb{Z}[x]/J$ is $K$ under another name.

Since $\varphi$ respects subtraction, $\varphi(f) = \varphi(g)$ exactly when $\varphi(f - g) = 0$, and the elements sent to 0 are, by the description of $J$ in the first article, exactly the elements of $J$. So the values of $\varphi$ correspond one for one with the cosets of $J$, the correspondence respects sums and products, and $\mathbb{Z}[x]/J \cong K$.

The argument used only that $\varphi$ is a homomorphism. The set of elements a homomorphism sends to 0 is its **kernel**. It is always an ideal, and the quotient by it is always isomorphic to the image. That is the **first isomorphism theorem**: to identify $R/I$, find a homomorphism out of $R$ whose kernel is $I$ and whose image is known.

First we show that kernels are ideals and decide when a map is one-to-one. Then we prove the theorem and apply it to quotients met earlier, to the Gaussian integers modulo $n$ and to a prime ideal of $\mathbb{Z}[x]$ that is not maximal. Finally it gives the Chinese remainder theorem its general form. The article closes with worked problems from the course's assignments.

This is the third article of [[ideals-and-quotient-rings|Ideals and Quotient Rings]]. It covers the second half of §6.2 of the course text (Hungerford, 2014), with Judson (2026, §16.3) as a free companion, and the Chinese remainder theorem for rings from the course text's optional §14.3. It uses [[ring-homomorphisms|homomorphisms and their first properties]], [[ideals-and-principal-ideal-domains|ideals]] and [[quotient-rings|quotient rings]]. Throughout, $f: R \to S$ is a homomorphism of rings.

## Kernels

**Definition.** The **kernel** of $f$ is

$$\ker f = \{\, r \in R : f(r) = 0_S \,\}.$$

It always contains $0_R$, because $f(0_R) = 0_S$ ([[ring-homomorphisms|first properties]]).

**Theorem.** If $L$ is an ideal of $S$, then its preimage $f^{-1}(L) = \{\, r \in R : f(r) \in L \,\}$ is an ideal of $R$. In particular, $\ker f$, the preimage of the zero ideal $\{0_S\}$, is an ideal of $R$.

The idea: $f$ carries the two properties of $L$ back to $R$. Differences go to differences, and products go to products, which $L$ absorbs.

*Proof.* Apply the [[ideals-and-principal-ideal-domains|ideal test]] to $f^{-1}(L)$. It contains $0_R$, since $f(0_R) = 0_S \in L$. If $f(a)$ and $f(b)$ lie in $L$, then so does $f(a - b) = f(a) - f(b)$, because $L$ is closed under subtraction. If $f(a) \in L$ and $r \in R$, then $f(ra) = f(r) f(a)$ and $f(ar) = f(a) f(r)$ lie in $L$, because $L$ absorbs products. The zero ideal $\{0_S\}$ is an ideal of $S$, and its preimage is $\ker f$. $\blacksquare$

For the kernel this is the course text's Theorem 6.10 and Judson's Proposition 16.3.8. The running ideal is a preimage of this kind: $J$ is the set of polynomials whose reduction modulo 2 lies in the ideal $(x^2 + x + 1)$ of $\mathbb{Z}_2[x]$. The image $f(R)$, by contrast, is a [[ring-homomorphisms|subring]] of $S$ but usually not an ideal: the inclusion of $\mathbb{Z}$ in $\mathbb{Q}$ has image $\mathbb{Z}$.

**Theorem.** For $a, b \in R$, $f(a) = f(b)$ if and only if $a - b \in \ker f$, that is, if and only if $a + \ker f = b + \ker f$. In particular, $f$ is one-to-one if and only if $\ker f = \{0_R\}$.

The idea is the opening computation: equal values means the difference has value 0.

*Proof.* $f(a) = f(b)$ is equivalent to $f(a) - f(b) = 0$, that is, $f(a - b) = 0$. If $\ker f = \{0\}$, then $f(a) = f(b)$ forces $a - b = 0$, so $f$ is one-to-one. Conversely, if $f$ is one-to-one and $f(a) = 0 = f(0)$, then $a = 0$. $\blacksquare$

This is the course text's Theorem 6.11. It reduces the test for one-to-one maps to a single equation: instead of comparing all pairs, check which elements go to 0. The level sets of $f$, the sets of elements with a common value, are exactly the cosets of the kernel. For $\varphi$, the level set of $[x + 1]$ contains $x + 3$, $x^3 + x$ and every other element of the coset $(x + 1) + J$.

### Examples

| Homomorphism | Kernel |
|---|---|
| $\mathbb{Z} \to \mathbb{Z}_n$, $a \mapsto [a]$ | $(n)$ |
| $\mathbb{Z}_n \to \mathbb{Z}_d$ for $d \mid n$, $[a]_n \mapsto [a]_d$ | $([d]_n)$ |
| $\mathbb{Z}[x] \to K$, $f \mapsto [\bar f]$ | $J = (2, x^2 + x + 1)$ |
| $\mathbb{Q}[x] \to \mathbb{R}$, $f \mapsto f(\sqrt 2)$ | $(x^2 - 2)$ |
| $R \to R/I$, the natural homomorphism | $I$ |
| $\mathbb{Z} \to R$, $n \mapsto n1_R$ | $(c)$, $c$ the characteristic of $R$ |
| the Frobenius map of $\mathbb{Z}_3[i]$ | $\{0\}$ |

The first is the [[modular-arithmetic|reduction map]]. The second is the [[ring-homomorphisms|change of modulus]], and its kernel consists of the classes of multiples of $d$, which the script checks for every divisor of 45. The kernels of the next two were found in [[ideals-and-principal-ideal-domains]]: the kernel of $\varphi$ is $J$ by its definition there, and the kernel of evaluation at $\sqrt 2$ is $(x^2 - 2)$. The natural homomorphism shows that every ideal is a kernel. The kernel of $n \mapsto n1_R$ is the set of $n$ with $n1_R = 0$, which [[ring-homomorphisms|the article on homomorphisms]] showed to be the multiples of the characteristic $c$; when $c = 0$ the kernel is $(0) = \{0\}$. The Frobenius map of $\mathbb{Z}_3[i]$ is the bijection $a + bi \mapsto a - bi$, and its kernel is $\{0\}$.

**Example (the kernel of the first step).** The map $\varphi$ is the reduction $f \mapsto \bar f$ from $\mathbb{Z}[x]$ to $\mathbb{Z}_2[x]$ followed by the natural homomorphism onto $K$. The kernel of the first step alone is the principal ideal $(2)$, and it lies strictly inside $J$. It is $(2)$, the set of polynomials whose coefficients are all even, since $\bar f = 0$ means that every coefficient is divisible by 2. Anything the first step sends to 0, $\varphi$ also sends to 0, because a homomorphism sends 0 to 0. So $(2) \subseteq J$. The inclusion is strict: $x^2 + x + 1$ lies in $J$ but has odd coefficients. Composing with a second map can only enlarge the kernel.

### Homomorphisms out of a field

A field has only two ideals, so a homomorphism out of a field has only two possible kernels.

**Proposition.** Let $F$ be a field and $f: F \to S$ a homomorphism. Then either $f$ sends every element to 0, or $f$ is one-to-one.

*Proof.* $\ker f$ is an ideal of $F$, so it is $\{0\}$ or $F$ ([[ideals-and-principal-ideal-domains|ideals containing a unit]]). In the first case $f$ is one-to-one; in the second it is the zero map. $\blacksquare$

The proposition explains a computation of the [[ring-homomorphisms|previous unit]], where the Frobenius map $\Phi(a) = a^3$ of the nine-element field $\mathbb{Z}_3[i]$ turned out, element by element, to be the bijection $a + bi \mapsto a - bi$. In any finite field of characteristic $p$, the Frobenius map $\Phi(a) = a^p$ is a homomorphism (by the proposition proved there) and is not the zero map, since $\Phi(1) = 1$. So it is one-to-one, and a one-to-one function from a finite set to itself is onto. Every finite field therefore has the Frobenius map as an automorphism, with no computation. The script confirms the instance for the 49-element field $\mathbb{Z}_7[i]$ met below: $(a + bi)^7 = a - bi$ for all 49 elements, for example $(2 + 3i)^7 = 2 - 3i = 2 + 4i$.

## The first isomorphism theorem

Here is the opening argument for every homomorphism.

**Theorem (first isomorphism theorem).** Let $f: R \to S$ be a homomorphism of rings with kernel $K$. Then the rule

$$\bar f(a + K) = f(a)$$

defines an isomorphism $\bar f$ from $R/K$ onto the image $f(R)$, and $f = \bar f \circ \pi$, where $\pi: R \to R/K$ is the natural homomorphism. In particular, if $f$ is onto, then $R/K \cong S$.

The idea: $f$ forgets which element of a coset of $K$ it was given, and nothing more, so cosets and values match one for one.

*Proof.* *Well defined and one-to-one.* By the previous theorem, $a + K = b + K$ if and only if $f(a) = f(b)$. Read from left to right, this says that the value $\bar f(a + K)$ does not depend on the representative $a$, so $\bar f$ is a function. Read from right to left, it says that $\bar f$ is one-to-one.

*A homomorphism.* For cosets $a + K$ and $b + K$,

$$\bar f\big((a + K) + (b + K)\big) = \bar f\big((a + b) + K\big) = f(a + b) = f(a) + f(b) = \bar f(a + K) + \bar f(b + K),$$

and for products

$$\bar f\big((a + K)(b + K)\big) = \bar f(ab + K) = f(ab) = f(a) f(b) = \bar f(a + K)\,\bar f(b + K).$$

*Onto $f(R)$.* Every element of $f(R)$ is $f(a) = \bar f(a + K)$ for some $a$.

So $\bar f$ is a bijective homomorphism from $R/K$ to $f(R)$, an isomorphism. Finally $\bar f(\pi(a)) = \bar f(a + K) = f(a)$ for every $a$. $\blacksquare$

The course text states the theorem for onto homomorphisms (Theorem 6.13). Judson (2026, Theorem 16.3.12) states it with the image, as here, and adds that $\bar f$ is the only isomorphism with $f = \bar f \circ \pi$. That holds because $\pi$ is onto, so the values of $\bar f$ are forced. The factorization $f = \bar f \circ \pi$ describes every homomorphism as two steps: first collapse each coset of the kernel to a point, which is the only information $f$ loses, and then rename the result without loss.

**Example (the image, not the codomain).** Evaluation at $\sqrt 2$, from $\mathbb{Q}[x]$ to $\mathbb{R}$, has kernel $(x^2 - 2)$, but the theorem does not say that $\mathbb{Q}[x]/(x^2 - 2) \cong \mathbb{R}$. The map is not onto. The theorem identifies the quotient with the image, which is the set $\mathbb{Q}[\sqrt 2]$ of numbers $a + b\sqrt 2$ with $a, b$ rational. Dividing $f$ by $x^2 - 2$ leaves a remainder $a + bx$ with $f(\sqrt 2) = a + b\sqrt 2$, so every value has this form. Conversely, $a + b\sqrt 2$ is the value of the polynomial $a + bx$.

### How to use it

To show that $R/I \cong T$ for a given ideal $I$ and a known ring $T$:

1. write down a homomorphism $f: R \to T$;
2. show that $f$ is onto;
3. show that $\ker f = I$. Usually one inclusion, $I \subseteq \ker f$, is a direct check on the generators of $I$, and the other needs an argument such as a division.

The theorem then supplies the isomorphism $a + I \mapsto f(a)$, with no need to check by hand that it is well defined or respects the operations. The examples below follow this recipe.

## Quotients recognized

### The running example: $\mathbb{Z}[x]$ modulo $J$

Back to the opening map.

**Proposition.** The map $\varphi(f) = [\bar f]$ is a homomorphism from $\mathbb{Z}[x]$ onto the four-element field $K = \mathbb{Z}_2[x]/(x^2 + x + 1)$ with kernel $J = (2, x^2 + x + 1)$. So

$$\mathbb{Z}[x]/J \cong K, \qquad f + J \mapsto [\bar f],$$

and $J$ is a maximal ideal of $\mathbb{Z}[x]$.

The idea: $\varphi$ is two known homomorphisms in a row, and its kernel is $J$ by the way $J$ was defined.

*Proof.* *A homomorphism.* Reduction modulo 2 is a homomorphism from $\mathbb{Z}[x]$ to $\mathbb{Z}_2[x]$ ([[irreducible-polynomials|reduction modulo a prime]]), and the natural map from $\mathbb{Z}_2[x]$ onto $K$ is one ([[quotient-rings|the natural homomorphism]]). Their composite is $\varphi$, and a composite of homomorphisms is a homomorphism ([[ring-homomorphisms]]). *Onto.* The four elements of $K$ are the classes of $0, 1, x$ and $x + 1$, and these integer polynomials are their own reductions. *The kernel.* $\varphi(f) = 0$ exactly when $x^2 + x + 1$ divides $\bar f$ in $\mathbb{Z}_2[x]$, which is the definition of $J$; the [[ideals-and-principal-ideal-domains|first article]] showed that $J = (2, x^2 + x + 1)$. The first isomorphism theorem gives the isomorphism. Finally, $x^2 + x + 1$ has no root in $\mathbb{Z}_2$, so being of degree 2 it is irreducible there, and $K$ is a field ([[finite-fields-and-field-extensions]]). A quotient that is a field comes from a [[quotient-rings|maximal ideal]]. $\blacksquare$

So the informal claim that opened [[quotient-rings]] is now proved: each coset of $J$ contains exactly one of $0, 1, x, 1 + x$, since $\varphi$ sends these four to the four different elements of $K$. In the opening example, $x + 3$ and $x^3 + x$ lie in the coset of $1 + x$. The ideal $J$ is maximal, generated by two elements and, as the first article showed, by no single one.

**Example (membership by reduction).** The polynomial $x^4 + 3x^2 + 5$ lies in $J$. Modulo 2 it becomes $x^4 + x^2 + 1$, which is $(x^2 + x + 1)^2$ in $\mathbb{Z}_2[x]$, since the cross terms $2x^3$, $2x^2$ and $2x$ vanish there. Over the integers, the script finds $x^4 + 3x^2 + 5 = (x^2 + x + 1)^2 + 2(2 - x - x^3)$, an explicit combination of the two generators.

### Evaluation at a root

[[polynomial-quotient-rings|Congruence-class arithmetic]] identified $\mathbb{R}[x]/(x^2 + 1)$ with $\mathbb{C}$ and $\mathbb{Q}[x]/(x^2 - 2)$ with $\mathbb{Q}(\sqrt 2)$ by checking sums and products of classes. The theorem does both at once and explains what they have in common.

**Proposition.** Let $F$ be a subfield of a field $E$ and $c \in E$, and let $\varepsilon: F[x] \to E$ be evaluation at $c$, $\varepsilon(f) = f(c)$. Write $F[c] = \{f(c) : f \in F[x]\}$ for its image. If some nonzero polynomial over $F$ has $c$ as a root, then $\ker \varepsilon = (p(x))$ for an irreducible $p(x)$, and

$$F[x]/(p(x)) \cong F[c],$$

so $F[c]$ is a field.

The idea: the kernel is principal, and the quotient sits inside a field, so its kernel is prime and hence maximal.

*Proof.* Evaluation at $c$ is a homomorphism ([[polynomial-rings|evaluation]]), so its kernel is an ideal of $F[x]$, hence principal: $\ker \varepsilon = (p(x))$ ([[ideals-and-principal-ideal-domains|principal ideal domains]]). It is nonzero by hypothesis, so $p \neq 0$. By the first isomorphism theorem, $F[x]/(p) \cong F[c]$. The ring $F[c]$ is a subring of the field $E$ containing 1, so it is an integral domain, and therefore $(p)$ is a nonzero prime ideal ([[quotient-rings|prime ideals]]). In the principal ideal domain $F[x]$ a nonzero prime ideal is maximal. So $F[x]/(p)$, and with it $F[c]$, is a field, and $p(x)$ is irreducible, by the [[quotient-rings|corollary on the maximal ideals of $F[x]$]]. $\blacksquare$

The generator $p(x)$, taken monic, is the polynomial of least degree with $c$ as a root, called the **minimal polynomial** of $c$ over $F$. Two cases:

- **$\mathbb{Q}$ and $\sqrt 2$.** The [[ideals-and-principal-ideal-domains|first article]] found the kernel of evaluation at $\sqrt 2$ to be $(x^2 - 2)$, so $\mathbb{Q}[x]/(x^2 - 2) \cong \mathbb{Q}[\sqrt 2] = \{a + b\sqrt 2 : a, b \in \mathbb{Q}\}$, and this ring is a field. The image is this set: the remainder $a + bx$ of $f$ on division by $x^2 - 2$ has the same value at $\sqrt 2$ as $f$, and every $a + b\sqrt 2$ is the value of $a + bx$.
- **$\mathbb{R}$ and $i$.** Evaluation $\mathbb{R}[x] \to \mathbb{C}$ at $i$ is onto, since $a + bx \mapsto a + bi$. Its kernel contains $x^2 + 1$ and no nonzero polynomial of degree less than 2, since $a + bi = 0$ forces $a = b = 0$. So $x^2 + 1$ is the monic element of least degree in the kernel, the kernel is $(x^2 + 1)$ by the [[ideals-and-principal-ideal-domains|theorem on the ideals of $F[x]$]], and $\mathbb{R}[x]/(x^2 + 1) \cong \mathbb{C}$.

This is the converse direction of [[finite-fields-and-field-extensions|Kronecker's theorem]]. Kronecker started from an irreducible $p(x)$ and built a field $F[x]/(p(x))$ in which $p$ has a root. The proposition starts from a root $c$ in a known field and shows that the field it generates is of Kronecker's kind.

### Changing the modulus

**Proposition.** If $d$ is a positive divisor of $n$, then $\mathbb{Z}_n/([d]) \cong \mathbb{Z}_d$.

The idea: reducing modulo $d$ forgets exactly the multiples of $d$.

*Proof.* The change of modulus $[a]_n \mapsto [a]_d$ is a [[ring-homomorphisms|homomorphism]] from $\mathbb{Z}_n$ onto $\mathbb{Z}_d$. It is onto because $[a]_d$ is the image of $[a]_n$. Its kernel consists of the $[a]_n$ with $d \mid a$. These are the elements of the ideal $([d]_n)$ of $\mathbb{Z}_n$: if $a = dk$, then $[a]_n = [k]_n[d]_n$, and conversely each element $[k]_n[d]_n = [kd]_n$ of the ideal goes to $[kd]_d = [0]_d$. The first isomorphism theorem gives the isomorphism. $\blacksquare$

The cosets of $([d])$ described in [[quotient-rings]], the sets of elements with the same remainder on division by $d$, are exactly the level sets of this map. For the running ring $\mathbb{Z}_{45}$ the proposition confirms the quotients $\mathbb{Z}_d$ drawn beside the six ideals in the [[ideals-and-principal-ideal-domains|figure of the first article]], and with them the list of prime and maximal ideals: $\mathbb{Z}_{45}/(d) \cong \mathbb{Z}_d$ is a field exactly when $d$ is 3 or 5.

## The Gaussian integers modulo $n$

What do ordinary integers $n$ give as moduli in $\mathbb{Z}[i]$? The [[integral-domains-and-fields|rings $\mathbb{Z}_n[i]$]], pairs $a + bi$ with coordinates in $\mathbb{Z}_n$ and the rule $i^2 = -1$, were introduced as a family of finite rings. They are quotients of the Gaussian integers.

**Proposition.** For $n \ge 2$, the map $\rho(a + bi) = [a] + [b]i$ is a homomorphism from $\mathbb{Z}[i]$ onto $\mathbb{Z}_n[i]$ with kernel $(n)$. So $\mathbb{Z}[i]/(n) \cong \mathbb{Z}_n[i]$.

The idea: reduce both coordinates modulo $n$.

*Proof.* The sum and product of $a + bi$ and $c + di$ are given by the formulas $(a + c) + (b + d)i$ and $(ac - bd) + (ad + bc)i$ in both rings, with the coordinates reduced modulo $n$ in $\mathbb{Z}_n[i]$. Reduction modulo $n$ respects sums and products of integers, so $\rho$ respects both operations. It is onto, since $[a] + [b]i$ is the image of $a + bi$. Its kernel consists of the $a + bi$ with $n \mid a$ and $n \mid b$. These are exactly the multiples of $n$ in $\mathbb{Z}[i]$: a multiple $n(c + di) = nc + ndi$ has both coordinates divisible by $n$, and $nc + ndi$ is the multiple $n(c + di)$. $\blacksquare$

With the theorem of [[integral-domains-and-fields]] that $\mathbb{Z}_p[i]$ is a field exactly when $p \equiv 3 \pmod 4$, for $p$ an odd prime, this decides which primes of $\mathbb{Z}$ generate maximal ideals of $\mathbb{Z}[i]$.

**Corollary.** For an odd prime $p$, the ideal $(p)$ of $\mathbb{Z}[i]$ is maximal if and only if $p \equiv 3 \pmod 4$. For $p \equiv 1 \pmod 4$, and for $p = 2$, it is not even prime.

*Proof.* $\mathbb{Z}[i]/(p) \cong \mathbb{Z}_p[i]$ is a field exactly when $p \equiv 3 \pmod 4$, so $(p)$ is maximal exactly then, by the [[quotient-rings|theorem on maximal ideals]]. In the remaining cases $\mathbb{Z}_p[i]$ is not a field: for $p \equiv 1 \pmod 4$ by the same theorem, and for $p = 2$ because $(1 + i)^2 = 2i = 0$ there while $1 + i \neq 0$. A [[integral-domains-and-fields|finite integral domain is a field]], so $\mathbb{Z}_p[i]$ is not an integral domain, and $(p)$ is not prime. $\blacksquare$

The script confirms the three cases it is given.

- For $p = 7$, all 48 nonzero elements of $\mathbb{Z}_7[i]$ are units, so $\mathbb{Z}[i]/(7)$ is a field with 49 elements; $-1$ is not a square modulo 7.
- For $p = 13$, $-1 \equiv 5^2 \equiv 8^2$, and the factorization $13 = (3 + 2i)(3 - 2i)$ shows directly that $(13)$ is not prime: the product lies in $(13)$, but neither factor is a multiple of 13 in $\mathbb{Z}[i]$, since $\tfrac{3}{13}$ is not an integer. The script counts 144 units and 24 zero divisors in $\mathbb{Z}_{13}[i]$.
- For $p = 2$, $(1 + i)^2 = 2i$ lies in $(2)$ while $1 + i$ does not; in $\mathbb{Z}_2[i]$, with four elements, $1 + i$ is a nonzero element whose square is 0.

**Example (two rings with four elements).** $\mathbb{Z}[i]/(2) \cong \mathbb{Z}_2[i]$ has four elements, and so does $\mathbb{Z}_4$, which also has a nonzero element with square 0. The two rings are not isomorphic. $\mathbb{Z}_2[i]$ has characteristic 2 and $\mathbb{Z}_4$ has characteristic 4, and an isomorphism [[ring-homomorphisms|preserves the characteristic]].

## A prime ideal that is not maximal

In a principal ideal domain the nonzero prime ideals are maximal ([[quotient-rings]]). The polynomial ring $\mathbb{Z}[x]$ is not a principal ideal domain, and the Gaussian integers supply a prime ideal of it that is not maximal.

**Proposition.** Evaluation at $i$ is a homomorphism from $\mathbb{Z}[x]$ onto $\mathbb{Z}[i]$ with kernel $(x^2 + 1)$. So $\mathbb{Z}[x]/(x^2 + 1) \cong \mathbb{Z}[i]$, and $(x^2 + 1)$ is a prime ideal of $\mathbb{Z}[x]$ that is not maximal.

The idea: the remainder $c + dx$ on division by $x^2 + 1$ has value $c + di$ at $i$, so value 0 means remainder 0.

*Proof.* $\mathbb{Z}$ is a subring of the commutative ring $\mathbb{Z}[i]$, so evaluation at $i$ is a homomorphism ([[ring-homomorphisms|evaluation]]). It is onto, since $a + bx \mapsto a + bi$. Every multiple of $x^2 + 1$ goes to 0, since $i^2 + 1 = 0$. Conversely, let $f(i) = 0$. Dividing $f$ by the monic polynomial $x^2 + 1$ in $\mathbb{Z}[x]$ gives $f = (x^2 + 1)q + (c + dx)$ with integers $c$ and $d$, and then $0 = f(i) = c + di$, so $c = d = 0$ and $f \in (x^2 + 1)$. The theorem gives the isomorphism. The Gaussian integers are an integral domain but not a field (2 has no inverse, since $2(a + bi) = 1$ would need $2a = 1$), so the ideal is prime and not maximal. $\blacksquare$

For example, $f = x^4 + 3x^3 + x + 5$ has $f(i) = 1 - 3i + i + 5 = 6 - 2i$, and the script's division gives $f = (x^2 + 1)(x^2 + 3x - 1) + (6 - 2x)$: the remainder, read with $x = i$, is the value.

**Example (membership by evaluation).** The polynomial $x^3 + x^2 + x + 1$ lies in $(x^2 + 1)$, and no division is needed to see it: its value at $i$ is $-i - 1 + i + 1 = 0$. The script's division agrees: it is $(x^2 + 1)(x + 1)$.

The ideal $(x^2 + 1)$ lies inside a maximal ideal. Compose evaluation at $i$ with the map $\rho$ of the previous section for $n = 7$: $f \mapsto f(i)$ reduced modulo 7 is a homomorphism from $\mathbb{Z}[x]$ onto $\mathbb{Z}_7[i]$. Its kernel is $(7, x^2 + 1)$. Indeed, a combination $7g + (x^2 + 1)h$ goes to $7g(i)$, whose coordinates are multiples of 7. Conversely, suppose $f(i) = c + di$ has $7 \mid c$ and $7 \mid d$. Dividing as before, $f = (x^2 + 1)q + (c + dx)$, and $c + dx = 7(c/7 + (d/7)x)$, so $f \in (7, x^2 + 1)$. For instance $x^4 + 7x + 6 = (x^2 + 1)(x^2 - 1) + 7(x + 1)$, with value $7 + 7i$ at $i$. The inclusion $(x^2 + 1) \subseteq (7, x^2 + 1)$ is strict, because 7 has the value $7 \neq 0$ at $i$ and so is not in $(x^2 + 1)$. Since $\mathbb{Z}_7[i]$ is a field,

$$(x^2 + 1) \subsetneq (7, \, x^2 + 1) \subsetneq \mathbb{Z}[x],$$

with quotients $\mathbb{Z}[i]$, an integral domain, and $\mathbb{Z}_7[i]$, a field with 49 elements.

## The Chinese remainder theorem for rings

The [[chinese-remainder-theorem|Chinese remainder theorem]] was proved twice, for integers and for polynomials, with the same three ingredients:

- Bezout's identity $ms + nt = 1$;
- the idempotents $e_1 = nt$ and $e_2 = ms$;
- a counting or divisibility argument for one-to-one.

The first isomorphism theorem turns the two proofs into one, valid in any commutative ring, with the kernel in place of the third ingredient.

**Theorem.** Let $R$ be a commutative ring with identity and $A$, $B$ ideals of $R$ for which there are $a \in A$ and $b \in B$ with $a + b = 1$. Then

$$R/(A \cap B) \cong R/A \times R/B, \qquad r + (A \cap B) \mapsto (r + A, \; r + B).$$

The idea: send $r$ to its pair of cosets; the split $1 = a + b$ builds an element with any prescribed pair.

*Proof.* Let $h(r) = (r + A, r + B)$. Each coordinate is a natural homomorphism, so $h$ is a homomorphism into the [[subrings-and-direct-products|direct product]] (by the lemma on maps into a product in [[chinese-remainder-theorem]]). Its kernel consists of the $r$ with $r + A = A$ and $r + B = B$, that is, $r \in A$ and $r \in B$. So $\ker h = A \cap B$; in particular $A \cap B$ is an ideal, being a kernel. For onto, the element $b = 1 - a$ satisfies $b + A = 1 + A$, since $1 - b = a \in A$, and $b + B = 0 + B$, since $b \in B$. In the same way $a + A = 0 + A$, since $a \in A$, and $a + B = 1 + B$, since $1 - a = b \in B$. So $h(b) = (1 + A, \; 0 + B)$ and $h(a) = (0 + A, \; 1 + B)$. Let cosets $u + A$ and $v + B$ be given, and put $r = ub + va$. Since $h$ respects sums and products, $h(ub) = (u + A, \; u + B)(1 + A, \; 0 + B) = (u + A, \; 0 + B)$ and $h(va) = (v + A, \; v + B)(0 + A, \; 1 + B) = (0 + A, \; v + B)$. So

$$h(r) = (u + A, \; 0 + B) + (0 + A, \; v + B) = (u + A, \; v + B),$$

and $h$ is onto. The first isomorphism theorem gives the isomorphism. $\blacksquare$

The elements $b$ and $a$ play the roles of the idempotents $e_1$ and $e_2$, and the hypothesis $a + b = 1$ replaces Bezout's identity. For $R = \mathbb{Z}$, $A = (m)$ and $B = (n)$ with $ms + nt = 1$, take $a = ms$ and $b = nt$. The intersection $(m) \cap (n)$ consists of the common multiples of $m$ and $n$, which are the multiples of $mn$ when $\gcd(m, n) = 1$ ([[fermats-little-theorem|lemma on relatively prime moduli]]). The theorem becomes $\mathbb{Z}_{mn} \cong \mathbb{Z}_m \times \mathbb{Z}_n$. The course text treats this version in §14.3, and Judson (2026, §16.7, Exercise 39) poses it.

**An example in $\mathbb{Z}[x]$.** Take $A = (x^2 + 1)$ and $B = (x^2 + x + 1)$. The two quadratics differ by $x$, and $(x^2 + 1) - x \cdot x = 1$. Substituting $x = (x^2 + x + 1) - (x^2 + 1)$ gives

$$(1 + x)(x^2 + 1) - x(x^2 + x + 1) = 1.$$

So $a = (1 + x)(x^2 + 1) = x^3 + x^2 + x + 1$ lies in $A$, $b = -x(x^2 + x + 1) = -x^3 - x^2 - x$ lies in $B$, and $a + b = 1$. The intersection $A \cap B$ is the principal ideal generated by the product

$$p = (x^2 + 1)(x^2 + x + 1) = x^4 + x^3 + 2x^2 + x + 1.$$

Certainly $p$ lies in both ideals. Conversely, let $f$ lie in both, and write $f = fa + fb$. In $fa$, $f$ is a multiple of $x^2 + x + 1$ and $a$ is a multiple of $x^2 + 1$, so $fa$ is a multiple of $p$. In $fb$, $f$ is a multiple of $x^2 + 1$ and $b$ is a multiple of $x^2 + x + 1$, so $fb$ is a multiple of $p$ too. So $f \in (p)$. The theorem, together with the isomorphism $f + (x^2 + 1) \mapsto f(i)$ of the previous section applied to the first coordinate, gives

$$\mathbb{Z}[x]/(p) \cong \mathbb{Z}[i] \times \mathbb{Z}[x]/(x^2 + x + 1), \qquad f + (p) \mapsto \big(f(i), \; f + (x^2 + x + 1)\big).$$

Each class modulo $p$ is named by its remainder on division by the monic $p$, of degree less than 4. The pair records the value at $i$ and the remainder on division by $x^2 + x + 1$. For example $x^5$ leaves the remainder $-x^3 + x^2 + 1$ modulo $p$. Both have the value $i$ at $i$, and both leave the remainder $-x - 1$ modulo $x^2 + x + 1$, as the script finds. The class of $a$ corresponds to $(0, 1)$ and the class of $b$ to $(1, 0)$. They are idempotents, $a^2 \equiv a$, with product $ab \equiv 0$ and sum 1, the counterparts of 10 and 36 in $\mathbb{Z}_{45}$. The script checks that products of remainders with coefficients from $-1$ to 1 match the coordinatewise products in all 6,561 cases.

**Example (an element with a prescribed pair).** The polynomial of degree less than 4 that corresponds to the pair $(i, 0)$ is $x^2 + x + 1$. The proof's recipe $r = ub + va$ finds it. Take $u = x$, which has value $i$ at $i$, and $v = 0$. Then $r = xb = -x^4 - x^3 - x^2$, and adding $p$ leaves the remainder $x^2 + x + 1$. That is easy to confirm: $x^2 + x + 1$ is 0 modulo itself, and its value at $i$ is $-1 + i + 1 = i$.

## Every image is a quotient

The theorem says that the homomorphic images of a ring $R$, up to isomorphism, are exactly its quotients $R/I$. Every image is a quotient by the kernel, and every quotient is the image of the natural homomorphism. Knowing the ideals of $R$ therefore means knowing every ring that $R$ can be mapped onto.

- **Images of $\mathbb{Z}$.** The ideals of $\mathbb{Z}$ are the $(n)$ with $n \ge 0$. So the images of $\mathbb{Z}$ are $\mathbb{Z}$ itself (for $n = 0$), the zero ring (for $n = 1$) and the rings $\mathbb{Z}_n$ with $n \ge 2$. Applied to $n \mapsto n1_R$ in a ring $R$ with identity, the theorem says that the multiples of $1_R$ form a copy of $\mathbb{Z}$ (characteristic 0) or of $\mathbb{Z}_c$ (characteristic $c$). That is the dichotomy that [[ring-homomorphisms]] found by a direct argument. The script records the cases $\mathbb{Z}_{45}$ (kernel $(45)$), $\mathbb{Z}_7[i]$ (kernel $(7)$) and $\mathbb{Z} \times \mathbb{Z}$ (kernel $(0)$).
- **Images of $\mathbb{Z}_{45}$.** The six ideals give the six images $\mathbb{Z}_d$, $d \mid 45$, as in the [[ideals-and-principal-ideal-domains|figure of the first article]].

**Example (the multiples of 1 in the field with 25 elements).** In the field $\mathbb{Z}[x]/(5, x^2 - 3)$ of [[quotient-rings]], the multiples of 1 form a copy of $\mathbb{Z}_5$. The integer 5 lies in the ideal, so 5 is in the kernel, and 1 is not, since 0 and 1 are distinct representatives. The kernel is an ideal $(d)$ of $\mathbb{Z}$ with $d \ge 0$. It contains 5, so $d \mid 5$, and it does not contain 1, so $d \neq 1$. Hence $d = 5$, and the kernel of $n \mapsto n \cdot 1$ is $(5)$.

There are further isomorphism theorems, describing the quotient of a sum $(I + J)/J$ and quotients of quotients (Judson, 2026, Theorems 16.3.13 and 16.3.14). They follow from the first, and the course did not need them.

## The same theorem for groups

Groups have homomorphisms, kernels and quotients too, and the theorem holds there as well. The kernel of a group homomorphism is a [[normal-subgroups-and-quotient-groups|normal subgroup]], the subgroups one can work modulo. The [[first-isomorphism-theorem-for-groups|first isomorphism theorem for groups]] identifies the quotient by the kernel with the image. Judson proves the group version first and derives the ring version from it, by applying the group theorem to the additive groups and then checking products. The proof here is self-contained, since groups come later in this course.

## Worked problems

These problems are from the course's assignment on the first isomorphism theorem. Each is solved in full from the results of this unit. The assignment also asks for three items that the body above already gives. The kernel is defined, and proved to be an ideal, in the section "Kernels". The image of a homomorphism $F: R \to S$ is the set $F(R) = \{F(r) : r \in R\}$ of its values. The first isomorphism theorem is stated and proved in its own section, so the assignment's part (f), which asks for its statement, is omitted below, and its part (g) appears as (f).

**Problem 1.** Let $F: R \to S$ be a homomorphism of rings. Then the image $F(R)$ is a subring of $S$.

This is one of the [[ring-homomorphisms|first properties]] of a homomorphism. The proof is repeated here because the assignment asks for it beside the proof that the kernel is an ideal.

*Proof.* By the [[subrings-and-direct-products|subring test]], it suffices to show that $F(R)$ contains $0_S$ and is closed under subtraction and multiplication. First, $0_S = F(0_R)$ is a value of $F$. Next, take two elements of $F(R)$, say $F(a)$ and $F(b)$ with $a, b \in R$. Then $F(a) - F(b) = F(a - b)$ and $F(a)F(b) = F(ab)$, because $F$ respects subtraction and products, and both are values of $F$. $\blacksquare$

For example, $F(x) = 4x$ is a homomorphism from $\mathbb{Z}_{12}$ to itself. It respects sums, and it respects products because $4^2 = 16 = 4$ in $\mathbb{Z}_{12}$, so $4x \cdot 4y = 16xy = 4xy$. Its image is $\{0, 4, 8\}$, a subring of $\mathbb{Z}_{12}$ whose identity is 4, not 1. Its kernel is the ideal $\{0, 3, 6, 9\} = (3)$. The first isomorphism theorem then says that $\mathbb{Z}_{12}/(3)$, a copy of $\mathbb{Z}_3$, is isomorphic to $\{0, 4, 8\}$. The script confirms each statement.

**Problem 2.** Let $F: \mathbb{Z}[x] \to \mathbb{Z}$ be evaluation at 3, $F(g(x)) = g(3)$.

(a) Compute $F(x^2 - x - 6)$, $F(3x - 3)$ and $F(7)$.

(b) Find every monic polynomial of degree 1 in the kernel of $F$.

(c) For the polynomial $m(x)$ of part (b), prove that $(m(x)) \subseteq \ker F$.

(d) Prove that $\ker F \subseteq (m(x))$.

(e) Prove that $F$ is onto.

(f) Apply the first isomorphism theorem to $F$.

The map $F$ is a homomorphism, because evaluation at an element of a commutative ring is one ([[ring-homomorphisms|evaluation]]).

(a) $F(x^2 - x - 6) = 9 - 3 - 6 = 0$, $F(3x - 3) = 9 - 3 = 6$, and $F(7) = 7$, since a constant polynomial has the same value everywhere.

(b) The only one is $m(x) = x - 3$. A monic polynomial of degree 1 is $x + c$ with $c$ an integer, and $F(x + c) = 3 + c$ is 0 exactly when $c = -3$.

(c) An element of $(x - 3)$ is $(x - 3)h(x)$ with $h \in \mathbb{Z}[x]$. Since $F$ respects products, $F\big((x - 3)h\big) = F(x - 3)F(h) = 0 \cdot h(3) = 0$. So every element of $(x - 3)$ lies in $\ker F$.

(d) Let $g \in \ker F$, so $g(3) = 0$. The polynomial $x - 3$ is monic, so the division algorithm applies in $\mathbb{Z}[x]$ ([[polynomial-division-algorithm|the division algorithm needs only a unit leading coefficient]]): $g = (x - 3)q + r$ with $q, r \in \mathbb{Z}[x]$ and $r = 0$ or $\deg r < 1$. So $r$ is a constant, an integer. Applying $F$,

$$0 = g(3) = (3 - 3)q(3) + r = r.$$

So $g = (x - 3)q$ lies in $(x - 3)$. With part (c), $\ker F = (x - 3)$.

(e) Let $n$ be an integer. The constant polynomial $n$ has $F(n) = n$. So every integer is a value of $F$, $\mathbb{Z} \subseteq F(\mathbb{Z}[x])$, and $F$ is onto.

(f) $F$ is a homomorphism of $\mathbb{Z}[x]$ onto $\mathbb{Z}$ with kernel $(x - 3)$. By the first isomorphism theorem,

$$\mathbb{Z}[x]/(x - 3) \cong \mathbb{Z}, \qquad g + (x - 3) \mapsto g(3).$$

Three consequences follow. First, each coset of $(x - 3)$ contains exactly one constant, the value $g(3)$ of any of its elements: $g$ and the constant $g(3)$ have the same value at 3, so they share a coset, and different constants have different values. Second, the answers to part (a) sort the three polynomials into cosets. $x^2 - x - 6 = (x - 3)(x + 2)$ lies in the kernel, $3x - 3 = 3(x - 3) + 6$ lies in the coset of 6, and 7 lies in the coset of 7. Third, $\mathbb{Z}$ is an integral domain but not a field, so $(x - 3)$ is a [[quotient-rings|prime ideal]] of $\mathbb{Z}[x]$ that is not maximal.

A maximal ideal above $(x - 3)$ comes from one more step. Follow $F$ by reduction modulo 2, giving the homomorphism $g \mapsto [g(3)]$ from $\mathbb{Z}[x]$ onto $\mathbb{Z}_2$. It is onto because the constants 0 and 1 go to $[0]$ and $[1]$. Its kernel is $(2, x - 3)$. Indeed, a combination $2a(x) + (x - 3)b(x)$ has the even value $2a(3)$ at 3. Conversely, if $g(3) = 2k$, the division in part (d) gives $g = (x - 3)q + 2k$, a combination of $x - 3$ and 2. So $\mathbb{Z}[x]/(2, x - 3) \cong \mathbb{Z}_2$, a field, and $(2, x - 3)$ is maximal, hence proper. It contains $(x - 3)$ strictly, since $F(2) = 2 \neq 0$ puts 2 outside $\ker F = (x - 3)$. So $(x - 3) \subsetneq (2, x - 3) \subsetneq \mathbb{Z}[x]$.

## Where it leads

- [[group-homomorphisms|Group homomorphisms]] and [[normal-subgroups-and-quotient-groups|quotient groups]] repeat the theory of this unit with one operation instead of two.
- Fields of the form $F[x]/(p(x))$, now recognized as $F[c]$ for a root $c$, are the starting point of field theory and Galois theory, which study the automorphisms, such as the Frobenius map, of such fields.
- The Chinese remainder theorem for rings, with its applications, is developed further in the optional Chapter 14 of the course text.

## What we have learned

A kernel is an ideal, and two elements have the same image exactly when they share a coset of it. The first isomorphism theorem makes $R/\ker f$ isomorphic to the image. So $\mathbb{Z}[x]/(2, x^2 + x + 1)$ is the field with four elements, $\mathbb{Z}[x]/(x^2 + 1)$ is $\mathbb{Z}[i]$ and $\mathbb{R}[x]/(x^2 + 1)$ is $\mathbb{C}$, and the Chinese remainder theorem holds in every commutative ring.

Cosets were defined with addition alone, and multiplication entered only through absorption. The same constructions make sense in a structure with a single operation. The next unit, [[groups|Groups]], studies that structure from its first article, [[definition-of-a-group|Groups: Definition and First Examples]], and the course returns to cosets, quotients and this theorem in [[cosets-and-quotient-groups|Cosets, Normal Subgroups and Quotient Groups]].

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.). Brooks/Cole, Cengage Learning. The course text: §6.2, the kernel is an ideal (Theorem 6.10), a homomorphism is one-to-one exactly when its kernel is zero (Theorem 6.11), the natural homomorphism (Theorem 6.12), the first isomorphism theorem for onto homomorphisms (Theorem 6.13); §14.3, the Chinese remainder theorem for rings (cited from the section title only).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §16.3: kernels (Proposition 16.3.8), the first isomorphism theorem with the image and the uniqueness of the induced map (Theorem 16.3.12), the second and third isomorphism theorems (Theorems 16.3.13 and 16.3.14); §16.7, Exercise 39, the Chinese remainder theorem for rings.
