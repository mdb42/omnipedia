---
title: Ring Homomorphisms and Isomorphisms
summary: Maps between rings that respect addition and multiplication. The definitions, with examples from reduction modulo n, evaluation of polynomials, a map from the Eisenstein integers onto Z_7 and the Frobenius map, and non-examples from determinants and transposes; the first properties of a homomorphism, proved in full, including what happens to the identity and to units; the homomorphisms out of Z and the characteristic of a ring; composites and inverses; the properties an isomorphism preserves, used to tell apart three rings with nine elements; and two rings with four elements and two with dual numbers shown to be the same ring under different names. A worked assignment problem shows the complex numbers to be a ring of real matrices.
tags: abstract algebra, rings, homomorphisms, isomorphisms, characteristic, Frobenius map, Eisenstein integers, Gaussian integers, proofs
parent: ring-homomorphisms-and-the-chinese-remainder-theorem
---

A ring homomorphism $f: R \to S$ satisfies $f(a + b) = f(a) + f(b)$ and $f(ab) = f(a)\,f(b)$; an isomorphism is a bijective one. Every homomorphism sends 0 to 0, $-a$ to $-f(a)$ and $na$ to $nf(a)$, and its image is a subring. It need not send 1 to 1 (the corner map $\mathbb{R} \to M_2(\mathbb{R})$ does not), but an onto one does. Every ring with identity has exactly one homomorphism from $\mathbb{Z}$ with $1 \mapsto 1_R$, which defines its characteristic. Isomorphisms preserve size, commutativity, units, zero divisors, being a field, the characteristic and solution counts of $x^2 = x$, $x^k = 0$ and $x^2 = 1$. These separate $\mathbb{Z}_9$, $\mathbb{Z}_3 \times \mathbb{Z}_3$ and $\mathbb{Z}_3[i]$, with 6, 4 and 8 units. Examples include $a + b\omega \mapsto [a + 2b]$ from the Eisenstein integers onto $\mathbb{Z}_7$ and the Frobenius map $a \mapsto a^p$ when $pa = 0$.

Here are two rings with four elements. The first is $\mathbb{Z}_2[x]/(x^2 + x + 1)$, the four-element field at the head of the table of small fields in [[finite-fields-and-field-extensions]]. It is computed with the congruence-class arithmetic of [[polynomial-quotient-rings]], modulo an irreducible quadratic. Its elements are $0$, $1$, $\alpha$ and $1 + \alpha$, where $\alpha$ is the class of $x$ and $\alpha^2 = \alpha + 1$. The second is a set of four matrices with entries in $\mathbb{Z}_2$,

$$0, \qquad I = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}, \qquad A = \begin{pmatrix} 0 & 1 \\ 1 & 1 \end{pmatrix}, \qquad I + A = \begin{pmatrix} 1 & 1 \\ 1 & 0 \end{pmatrix},$$

with the matrix operations reduced modulo 2. Squaring $A$ gives $I + A$, so $A^2 = A + I$, the same rule that $\alpha$ obeys. The script checks that the four matrices are closed under sums and products. It also checks that the multiplication table of the matrices is the multiplication table of $\mathbb{Z}_2[x]/(x^2 + x + 1)$ with $\alpha$ renamed $A$:

| $\times$ | $0$ | $1$ | $\alpha$ | $1 + \alpha$ |
|---|---|---|---|---|
| $0$ | $0$ | $0$ | $0$ | $0$ |
| $1$ | $0$ | $1$ | $\alpha$ | $1 + \alpha$ |
| $\alpha$ | $0$ | $\alpha$ | $1 + \alpha$ | $1$ |
| $1 + \alpha$ | $0$ | $1 + \alpha$ | $1$ | $\alpha$ |

The addition tables match as well. Each ring adds coefficient by coefficient modulo 2: $(a + b\alpha) + (c + d\alpha) = (a + c) + (b + d)\alpha$ and $(aI + bA) + (cI + dA) = (a + c)I + (b + d)A$. A polynomial class and a matrix are very different objects, yet the two rings cannot be told apart by computing in them. In what precise sense are they the same ring, and what does that sameness let us conclude?

The answer is an **isomorphism**: a renaming of elements that carries sums to sums and products to products. Anything proved about one ring from its tables, for example that it is a field, is then true of the other. Renamings are the special case of a broader idea, a **homomorphism**, which is a map between rings that respects both operations but may merge elements or miss some. Reducing an integer modulo $n$ is the first example, and the [[chinese-remainder-theorem|Chinese remainder theorem]] in the next article is the leading one.

First we state the definitions and try them on examples, including maps that respect one operation but not the other. Then we prove the first properties every homomorphism has, and find that it need not send 1 to 1. The homomorphisms out of $\mathbb{Z}$ lead to the characteristic of a ring. Finally we list what an isomorphism preserves, use the list to tell apart three rings with nine elements, and produce isomorphisms where they exist.

This article opens [[ring-homomorphisms-and-the-chinese-remainder-theorem|Homomorphisms and the Chinese Remainder Theorem]]. It covers §3.3 of the course text (Hungerford, 2014), with Judson (2026, §§16.2 and 16.3) as a free companion. It uses the rings of the [[rings|Rings]] unit, the [[polynomial-rings|evaluation of polynomials]], and the quotient rings $F[x]/(p(x))$ of [[polynomial-quotient-rings]].

## Definitions

**Definition.** Let $R$ and $S$ be rings. A function $f: R \to S$ is a **homomorphism** if

$$f(a + b) = f(a) + f(b) \qquad \text{and} \qquad f(ab) = f(a)\,f(b)$$

for all $a$ and $b$ in $R$. A homomorphism that is a bijection (one-to-one and onto) is an **isomorphism**. The rings $R$ and $S$ are **isomorphic**, written $R \cong S$, if there is an isomorphism from $R$ to $S$. An isomorphism from a ring to itself is an **automorphism**.

On the left of each equation the operation is that of $R$; on the right it is that of $S$. The definition asks that it makes no difference whether two elements are combined first and the result carried over to $S$, or carried over first and combined in $S$.

The course text and Judson both use this definition, which does not ask that $f(1_R) = 1_S$. Many other books, particularly those in which every ring has an identity, add that requirement to the definition. The difference matters for a few statements below, which say when they need $f(1) = 1$.

Back to the two rings of four elements. The map $a + b\alpha \mapsto aI + bA$, for $a$ and $b$ in $\mathbb{Z}_2$, is an isomorphism. It is a bijection, because it sends $0$, $1$, $\alpha$ and $1 + \alpha$ to the four different matrices $0$, $I$, $A$ and $I + A$. It respects sums, because both rings add coefficient by coefficient. It respects products, because both rings multiply by one rule. Expanding with $\alpha^2 = \alpha + 1$ gives

$$(a + b\alpha)(c + d\alpha) = ac + (ad + bc)\alpha + bd\,\alpha^2 = (ac + bd) + (ad + bc + bd)\alpha,$$

and, since $I$ is the identity matrix and $A^2 = A + I$,

$$(aI + bA)(cI + dA) = acI + (ad + bc)A + bd\,A^2 = acI + (ad + bc)A + bd(A + I) = (ac + bd)I + (ad + bc + bd)A.$$

The script checks all 16 sums and all 16 products as well.

The modulus $x^2 + x + 1$ is [[irreducible-polynomials|irreducible]] over $\mathbb{Z}_2$, since it has no roots there, so $\mathbb{Z}_2[x]/(x^2 + x + 1)$ is a field. Then so is the ring of four matrices: a field whose elements are matrices.

**Example (a power read off the table).** $A^3 = I$, and no matrices need to be multiplied to see it. In $\mathbb{Z}_2[x]/(x^2 + x + 1)$, $\alpha^3 = \alpha \cdot \alpha^2 = \alpha(1 + \alpha) = 1$, as the table shows. The isomorphism carries this equation to $A^3 = I$. Multiplying confirms it: $A^3 = A \cdot A^2 = A(I + A) = A + A^2 = A + A + I = I$, since $A + A = 0$ modulo 2. The script finds $A^3 = I$ as well. This is what "the same ring" buys: a fact found in one ring transfers to the other without new work.

## Examples

Which familiar maps respect both operations? The first examples come from the earlier units, where several of them were already in use.

**Reduction modulo $n$.** The map $\mathbb{Z} \to \mathbb{Z}_n$, $a \mapsto [a]$, is a homomorphism. The equations $[a + b] = [a] + [b]$ and $[ab] = [a][b]$ are the definitions of the operations of [[modular-arithmetic|$\mathbb{Z}_n$]] (Judson, 2026, Example 16.3.1). The map is onto and, since $[0] = [n]$, not one-to-one.

**Changing the modulus.** If $d$ divides $n$, then $[a]_n \mapsto [a]_d$ is a well-defined function from $\mathbb{Z}_n$ to $\mathbb{Z}_d$. Indeed, if $[a]_n = [b]_n$, then $n \mid a - b$, so $d \mid a - b$ and $[a]_d = [b]_d$. It respects both operations: the sum $[a]_n + [b]_n = [a + b]_n$ goes to $[a + b]_d = [a]_d + [b]_d$, and the product $[a]_n [b]_n = [ab]_n$ goes to $[ab]_d = [a]_d [b]_d$. The script confirms the rule and both operations for every $n$ up to 30 and every divisor $d \ge 2$ of $n$, 81 pairs in all. When $d$ does not divide $n$, the rule is not a function at all: [[modular-arithmetic|the article on $\mathbb{Z}_n$]] shows that $[a]_6 \mapsto [a]_4$ gives two values for the class $[0]_6 = [6]_6$.

**Evaluation.** For a commutative ring $R$ and an element $c$ of $R$, evaluation $f(x) \mapsto f(c)$ is a homomorphism from $R[x]$ to $R$. This is the theorem on [[polynomial-rings|evaluation]], whose proof needs commutativity. More generally, if $R$ is a subring of a commutative ring $E$ and $c \in E$, evaluation at $c$ is a homomorphism from $R[x]$ to $E$. A polynomial with coefficients in $R$ is also a polynomial with coefficients in $E$, and sums and products of polynomials are computed from the coefficients by the same formulas in $R[x]$ and in $E[x]$. The theorem, applied to $E$, says that evaluation at $c$ respects the sum and the product of any two polynomials in $E[x]$, and in particular of any two in $R[x]$.

- Evaluating rational polynomials at $\sqrt 2$ gives a homomorphism $\mathbb{Q}[x] \to \mathbb{R}$. Its values are the numbers $a + b\sqrt 2$ with $a, b$ rational, since $\sqrt 2^{\,2} = 2$ lets every higher power be rewritten.
- When $c$ is a root of a modulus $p(x)$, evaluation passes to the classes modulo $p(x)$: if $p(x)$ divides $f(x) - h(x)$, say $f - h = pk$, then $f(c) - h(c) = p(c)\,k(c) = 0$, so congruent polynomials have the same value at $c$. This is how [[polynomial-quotient-rings]] identified $\mathbb{R}[x]/(x^2 + 1)$ with $\mathbb{C}$ and $\mathbb{Q}[x]/(x^2 - 2)$ with $\mathbb{Q}(\sqrt 2)$.
- Evaluating functions at a point $c$ is a homomorphism, because the operations on functions are defined pointwise: $(f + g)(c) = f(c) + g(c)$ and $(fg)(c) = f(c)\,g(c)$ are the definitions of $f + g$ and $fg$ (Judson, 2026, Example 16.3.2).

**Inclusions, the identity map and the zero map.** If $S$ is a subring of $R$, the inclusion $s \mapsto s$ is a one-to-one homomorphism from $S$ to $R$, because $S$ uses the operations of $R$. The identity map of any ring is an automorphism. The map that sends every element of $R$ to $0_S$ is a homomorphism, since $0 + 0 = 0$ and $0 \cdot 0 = 0$.

### The Eisenstein integers onto $\mathbb{Z}_7$

The examples so far were familiar. Here is one that needs an idea. The [[subrings-and-direct-products|Eisenstein integers]] $\mathbb{Z}[\omega] = \{\, a + b\omega : a, b \in \mathbb{Z} \,\}$ are built from a complex cube root of 1, $\omega = -\tfrac12 + \tfrac{\sqrt 3}{2} i$, which satisfies $\omega^2 = -1 - \omega$, that is, $\omega^2 + \omega + 1 = 0$. In $\mathbb{Z}_7$, $2^2 + 2 + 1 = 7 = 0$: the number 2 plays the part of $\omega$. This suggests sending $\omega$ to 2. Define $g: \mathbb{Z}[\omega] \to \mathbb{Z}_7$ by

$$g(a + b\omega) = [a + 2b].$$

**Proposition.** $g$ is a homomorphism from $\mathbb{Z}[\omega]$ onto $\mathbb{Z}_7$.

Here is the idea. Sums are no trouble, because $g$ is linear in $a$ and $b$. In a product, the only place where $\omega$ does anything special is $\omega^2 = -1 - \omega$, and $2^2 = 4 = -1 - 2$ in $\mathbb{Z}_7$ too, so the two computations differ by a multiple of 7.

*Proof.* Each Eisenstein integer is $a + b\omega$ for exactly one pair of integers $a, b$. Indeed, if $a + b\omega = c + d\omega$ with $b \neq d$, then $\omega = (a - c)/(d - b)$ would be a real number, which it is not. So $b = d$, and then $a = c$. Hence $g$ is a function. For sums,

$$g\big((a + b\omega) + (c + d\omega)\big) = [(a + c) + 2(b + d)] = [a + 2b] + [c + 2d].$$

For products, $(a + b\omega)(c + d\omega) = (ac - bd) + (ad + bc - bd)\omega$ by the product formula of the subrings article, so

$$g\big((a + b\omega)(c + d\omega)\big) = [ac - bd + 2ad + 2bc - 2bd] = [ac + 2ad + 2bc - 3bd],$$

while

$$g(a + b\omega)\,g(c + d\omega) = [(a + 2b)(c + 2d)] = [ac + 2ad + 2bc + 4bd].$$

The two classes differ by $[7bd] = [0]$, so they are equal. The map is onto because $g(k) = [k]$ for each integer $k$. $\blacksquare$

For example, $(2 + 3\omega)(1 - \omega) = 5 + 4\omega$, and $g(5 + 4\omega) = [13] = [6]$, while $g(2 + 3\omega)\, g(1 - \omega) = [8][-1] = [1][6] = [6]$. The unit $\omega$ of $\mathbb{Z}[\omega]$ has inverse $\omega^2 = -1 - \omega$, since $\omega^3 = 1$. It goes to $[2]$, and its inverse goes to $g(-1 - \omega) = [-3] = [4]$, the inverse of 2, as $2 \cdot 4 = 8 = 1$ in $\mathbb{Z}_7$. Since $4^2 + 4 + 1 = 21 = 0$ in $\mathbb{Z}_7$ as well, sending $\omega$ to 4 instead gives a second homomorphism onto $\mathbb{Z}_7$. The next example proves this for every modulus and every such choice.

**Example (other moduli, other images of $\omega$).** Let $n \ge 2$ and let $r$ be an integer. The map $g_r(a + b\omega) = [a + rb]$ is a homomorphism from $\mathbb{Z}[\omega]$ to $\mathbb{Z}_n$ exactly when $r^2 + r + 1 = 0$ in $\mathbb{Z}_n$, and then it is onto. So no map of this form is a homomorphism to $\mathbb{Z}_5$, and exactly two are homomorphisms to $\mathbb{Z}_{13}$, those with $r = 3$ and $r = 9$ (only the class of $r$ modulo $n$ matters).

To see this, rerun the proof with $r$ in place of 2. For every $r$ the map is a function, and it respects sums, since $[(a + c) + r(b + d)] = [a + rb] + [c + rd]$. For products, the product formula gives

$$g_r\big((a + b\omega)(c + d\omega)\big) = [ac - bd + r(ad + bc - bd)], \qquad g_r(a + b\omega)\,g_r(c + d\omega) = [ac + r(ad + bc) + r^2 bd].$$

The second class minus the first is $[(r^2 + r + 1)\,bd]$. If $r^2 + r + 1 = 0$ in $\mathbb{Z}_n$, the difference is 0 for all $b$ and $d$, and the map respects products. If not, the product $\omega \cdot \omega$ (the case $a = c = 0$, $b = d = 1$) is one that the map does not respect. When the map is a homomorphism it is onto, since $g_r(k) = [k]$ for each integer $k$.

In $\mathbb{Z}_5$, $r^2 + r + 1$ takes the values $1, 3, 2, 3, 1$ for $r = 0, \ldots, 4$, never 0, so no $r$ works. In $\mathbb{Z}_{13}$, $3^2 + 3 + 1 = 13 = 0$ and $9^2 + 9 + 1 = 91 = 7 \cdot 13 = 0$, so $r = 3$ and $r = 9$ both work. No other class does, because a polynomial of degree 2 over the field $\mathbb{Z}_{13}$ has at most two roots ([[irreducible-polynomials]]). The script confirms both answers. The two roots add to $12 = -1$ in $\mathbb{Z}_{13}$, as 2 and 4 add to $6 = -1$ in $\mathbb{Z}_7$, mirroring $\omega + \omega^2 = -1$.

{{figure: eisenstein-mod-7.svg | The Eisenstein integers a + bω near 0, drawn in the complex plane and each labeled with its image a + 2b in Z_7. Notice that the points sent to 0 (orange) form a triangular grid spanned by 2 - ω and 1 + 3ω = ω(2 - ω), and that each other value fills a shifted copy of that grid. Moving one step right (adding 1) adds 1 to the label; moving by ω, up and to the left, adds 2.}}

The figure shows which Eisenstein integers $g$ sends to 0. They are exactly the multiples of $2 - \omega$ in $\mathbb{Z}[\omega]$.

- A multiple $(2 - \omega)(c + d\omega) = (2c + d) + (3d - c)\omega$ goes to $[2c + d + 6d - 2c] = [7d] = [0]$.
- Conversely, if $a + 2b = 7d$ for an integer $d$, put $c = 3d - b$. Then $2c + d = 7d - 2b = a$ and $3d - c = b$, so $a + b\omega = (2 - \omega)(c + d\omega)$.

The multiples of $2 - \omega$ include $\omega(2 - \omega) = 2\omega - \omega^2 = 1 + 3\omega$. Every multiple $(2 - \omega)(c + d\omega) = c(2 - \omega) + d(1 + 3\omega)$ is an integer combination of these two, which is the grid of the figure. The set of elements a homomorphism sends to 0 is its **kernel**. Kernels are taken up in the unit on [[ideals-and-quotient-rings|Ideals and Quotient Rings]], and the [[first-isomorphism-theorem-for-rings|first isomorphism theorem]] turns the map $g$ into an isomorphism between $\mathbb{Z}_7$ and the Eisenstein integers modulo $2 - \omega$.

### Maps that respect one operation but not the other

Both conditions in the definition are needed, and natural maps often satisfy only one.

**Determinant.** On $2 \times 2$ real matrices, $\det(XY) = \det X \det Y$, so the determinant respects multiplication. It does not respect addition: $\det(I + I) = \det(2I) = 4$, while $\det I + \det I = 2$.

**Transpose.** The transpose respects addition, $(X + Y)^{\mathsf T} = X^{\mathsf T} + Y^{\mathsf T}$, but reverses products: $(XY)^{\mathsf T} = Y^{\mathsf T} X^{\mathsf T}$. With $X = \begin{pmatrix} 1 & 1 \\ 0 & 1 \end{pmatrix}$ and $Y = \begin{pmatrix} 1 & 0 \\ 1 & 1 \end{pmatrix}$, the script finds $(XY)^{\mathsf T} = \begin{pmatrix} 2 & 1 \\ 1 & 1 \end{pmatrix}$ and $X^{\mathsf T} Y^{\mathsf T} = \begin{pmatrix} 1 & 1 \\ 1 & 2 \end{pmatrix}$. So the transpose is not a homomorphism from $M_2(\mathbb{R})$ to itself, although it is a bijection that preserves a great deal.

**Adding a constant.** On $\mathbb{Z}$, $h(a) = a + 1$ fails both conditions: $h(0 + 0) = 1$ but $h(0) + h(0) = 2$, and $h(1 \cdot 1) = 2$ but $h(1)\,h(1) = 4$. Every homomorphism sends 0 to 0, as proved below, so a map that moves 0 is ruled out at once.

### The Frobenius map

Squaring is a natural candidate of the same kind. It respects multiplication in any commutative ring, since $(ab)^2 = a^2 b^2$, but in general not addition, since $(a + b)^2 = a^2 + 2ab + b^2$. In a commutative ring in which $2a = 0$ for every $a$, such as $\mathbb{Z}_2 \times \mathbb{Z}_2 \times \mathbb{Z}_2$, the middle term vanishes and squaring is a homomorphism. The proposition below proves the corresponding fact for $p$-th powers, for any prime $p$.

**Proposition.** Let $p$ be a prime and $R$ a commutative ring in which $pa = 0$ for every $a$. Then $\Phi(a) = a^p$ is a homomorphism from $R$ to $R$.

Here is the idea. Expand $(a + b)^p$ by the binomial theorem. Every term except the first and last carries a binomial coefficient divisible by $p$, and $p$ times anything is 0 in $R$.

*Proof.* Products: $(ab)^p = a^p b^p$ by commutativity. Sums: by the binomial theorem, which holds in every commutative ring ([[basic-properties-of-rings|what needs commutativity]]),

$$(a + b)^p = a^p + \sum_{k=1}^{p-1} \binom{p}{k} a^k b^{p-k} + b^p.$$

For $0 < k < p$, the integer $\binom{p}{k}$ is divisible by $p$; the binomial proof of $a^p \equiv a$ in [[fermats-little-theorem|Fermat's little theorem]] proves this. Writing $\binom{p}{k} = p\,m$, the term is $m \cdot p\,(a^k b^{p-k}) = 0$. So $(a + b)^p = a^p + b^p$. $\blacksquare$

$\Phi$ is the **Frobenius map**. On $\mathbb{Z}_p$ it is the identity, which is [[fermats-little-theorem|Fermat's little theorem]] in the form $a^p = a$. On the field $\mathbb{Z}_3[i]$ with nine elements from [[integral-domains-and-fields]], it is not: since $i^3 = -i$,

$$(a + bi)^3 = a^3 + b^3 i^3 = a - bi,$$

using $a^3 = a$ and $b^3 = b$ in $\mathbb{Z}_3$. So the Frobenius map of $\mathbb{Z}_3[i]$ is conjugation, $a + bi \mapsto a - bi$. It is a bijection, since applying it twice returns $a + bi$, and so it is an automorphism; for example $(1 + i)^3 = 1 + 2i = 1 - i$. The script confirms the formula for all nine elements and both operations for all 81 pairs.

## First properties

The examples suggest some rules: every homomorphism so far sent 0 to 0 and negatives to negatives. Do all of them? They do. Here is the idea of the proofs that follow. A homomorphism carries every equation that holds in $R$ to an equation in $S$. Applied to $0 + 0 = 0$ and $a + (-a) = 0$, the cancellation laws of $S$ then force the values of $f(0)$ and $f(-a)$.

**Theorem.** Let $f: R \to S$ be a homomorphism. Then for all $a, b \in R$:

1. $f(0_R) = 0_S$;
2. $f(-a) = -f(a)$ and $f(a - b) = f(a) - f(b)$;
3. $f(na) = n f(a)$ for every integer $n$, and $f(a^k) = f(a)^k$ for every positive integer $k$;
4. the image $f(R) = \{f(r) : r \in R\}$ is a subring of $S$, and it is commutative if $R$ is.

*Proof.* (1) $f(0_R) = f(0_R + 0_R) = f(0_R) + f(0_R)$. Adding $-f(0_R)$ to both sides in $S$ gives $0_S = f(0_R)$.

(2) $f(a) + f(-a) = f(a + (-a)) = f(0_R) = 0_S$ by (1). So $f(-a)$ is an additive inverse of $f(a)$, and additive inverses are unique ([[basic-properties-of-rings]]), so $f(-a) = -f(a)$. Then $f(a - b) = f(a + (-b)) = f(a) + f(-b) = f(a) - f(b)$.

(3) For $n = 0$ both sides are $0_S$ by (1). For positive $n$ use induction: $f(1a) = f(a)$, and if $f(na) = nf(a)$, then $f((n + 1)a) = f(na + a) = f(na) + f(a) = nf(a) + f(a) = (n + 1)f(a)$. For a negative integer $n = -m$, the definition of multiples gives $na = m(-a)$. By the positive case applied to $-a$, and then by (2), $f(na) = f(m(-a)) = mf(-a) = m(-f(a)) = nf(a)$. For powers, use induction on $k$: $f(a^1) = f(a)$, and if $f(a^k) = f(a)^k$, then $f(a^{k+1}) = f(a^k a) = f(a^k)\,f(a) = f(a)^k f(a) = f(a)^{k+1}$.

(4) The image contains $0_S = f(0_R)$. If $f(a)$ and $f(b)$ are in the image, so are $f(a) - f(b) = f(a - b)$ and $f(a) f(b) = f(ab)$. By the [[subrings-and-direct-products|subring test]], $f(R)$ is a subring. If $R$ is commutative, then $f(a)f(b) = f(ab) = f(ba) = f(b)f(a)$. $\blacksquare$

Parts (1), (2) and (4) are the course text's Theorem 3.10 and Corollary 3.11, and Judson lists (1) and the commutativity statement in Proposition 16.3.3. For the map $g$ above, part (1) is $g(0) = [0]$, and part (2) is $g(-\omega) = [-2] = -g(\omega)$.

### The identity

If homomorphisms send 0 to 0, surely they send 1 to 1? That is a natural guess, and it is wrong. The zero map is one counterexample. A less trivial one places a real number in the top left corner of a $2 \times 2$ matrix:

$$f: \mathbb{R} \to M_2(\mathbb{R}), \qquad f(a) = \begin{pmatrix} a & 0 \\ 0 & 0 \end{pmatrix}.$$

- It respects both operations, because matrices of this shape add and multiply in the corner alone: $f(a) + f(b) = \begin{pmatrix} a + b & 0 \\ 0 & 0 \end{pmatrix} = f(a + b)$ and $f(a)f(b) = \begin{pmatrix} ab & 0 \\ 0 & 0 \end{pmatrix} = f(ab)$. It is one-to-one, since $a$ can be read off the corner of $f(a)$. The script checks both operations on sample values.
- It sends 1 to $E = \begin{pmatrix} 1 & 0 \\ 0 & 0 \end{pmatrix}$, not to the identity matrix $I$. And $E$ is not even a unit of $M_2(\mathbb{R})$, since its determinant is 0, although 1 is a unit of $\mathbb{R}$.
- Its image, the matrices with only a corner entry, is a subring whose own identity is $E$: $E f(a) = f(a) E = f(a)$ for every $a$. Notice that $E^2 = E$.

The [[chinese-remainder-theorem|Chinese remainder theorem]] finds elements that behave like $E$ inside $\mathbb{Z}_{45}$.

What can be said is that a homomorphism onto $S$ carries an identity along. The idea is that $1_R$ fixes everything in $R$ under multiplication, so its image fixes everything that is an image, and when $f$ is onto, that is all of $S$.

**Proposition.** Let $R$ be a ring with identity and $f: R \to S$ a homomorphism.

1. If $f$ is onto, then $f(1_R)$ is an identity of $S$.
2. If $S$ has an identity and $f(1_R) = 1_S$, then for every unit $u$ of $R$, $f(u)$ is a unit of $S$ and $f(u^{-1}) = f(u)^{-1}$.

*Proof.* (1) Let $s \in S$. Since $f$ is onto, $s = f(r)$ for some $r$. Then $f(1_R)\,s = f(1_R)f(r) = f(1_R r) = f(r) = s$ and $s\,f(1_R) = f(r)f(1_R) = f(r 1_R) = f(r) = s$.

(2) $f(u) f(u^{-1}) = f(uu^{-1}) = f(1_R) = 1_S$ and $f(u^{-1}) f(u) = f(u^{-1}u) = f(1_R) = 1_S$. So $f(u)$ is a unit with inverse $f(u^{-1})$. $\blacksquare$

Part (1) applies to the map $g$ from the Eisenstein integers onto $\mathbb{Z}_7$, which sends 1 to $[1]$, and part (2) is the calculation $g(\omega^2) = g(\omega)^{-1}$ above. The course text states (2) for onto homomorphisms, where (1) supplies $f(1_R) = 1_S$. The corner map above shows that (2) needs its hypothesis: it sends the unit 1 to $E$, which is not a unit.

### Homomorphisms out of the integers

Part (3) of the theorem says that a homomorphism out of $\mathbb{Z}$ is decided by where it sends 1. So the integers have a homomorphism into every ring with identity, and only one that sends 1 to 1.

**Proposition.** Let $R$ be a ring with identity. The map $\chi: \mathbb{Z} \to R$, $\chi(n) = n1_R$, is a homomorphism with $\chi(1) = 1_R$, and it is the only homomorphism from $\mathbb{Z}$ to $R$ with that property.

*Proof.* Sums: $(m + n)1_R = m1_R + n1_R$ is the first rule for multiples in [[basic-properties-of-rings]]. Products: we first show that $(ma)b = m(ab)$ for every integer $m$ and all elements $a$ and $b$ of $R$. For $m = 0$ both sides are 0, since $0 \cdot b = 0$. If the equation holds for some $m \ge 0$, then by the distributive law $((m + 1)a)b = (ma + a)b = (ma)b + ab = m(ab) + ab = (m + 1)(ab)$. So it holds for every $m \ge 0$ by induction. For a negative integer $-m$, the definition of multiples and the rule of signs $(-a)b = -(ab)$ give $((-m)a)b = (m(-a))b = m((-a)b) = m(-(ab)) = (-m)(ab)$. Now take $a = 1_R$ and $b = n1_R$, and then use the rule $m(na) = (mn)a$ for multiples:

$$(m1_R)(n1_R) = m\big(1_R \cdot n1_R\big) = m(n1_R) = (mn)1_R.$$

For uniqueness, let $h: \mathbb{Z} \to R$ be a homomorphism with $h(1) = 1_R$. By part (3) of the theorem, $h(n) = h(n \cdot 1) = n\,h(1) = n1_R$ for every integer $n$. $\blacksquare$

The image of $\chi$ is the set of multiples of $1_R$, the smallest subring of $R$ that contains $1_R$. It is a subring by part (4) of the theorem, and every subring that contains $1_R$ contains each $n1_R$, being closed under addition and negatives. Two cases arise.

- If $n1_R \neq 0$ for every positive $n$, then $\chi$ is one-to-one. Indeed, if $\chi(a) = \chi(b)$ with $a > b$, then $(a - b)1_R = \chi(a - b) = \chi(a) - \chi(b) = 0$ with $a - b$ positive, against the assumption. So $R$ contains a copy of $\mathbb{Z}$, the image of $\chi$.
- Otherwise let $c$ be the least positive integer with $c1_R = 0$. Then $a1_R = b1_R$ exactly when $c \mid a - b$. To see this, write $a - b = qc + r$ with $0 \le r < c$ by the [[division-algorithm|division algorithm]]. Then $(a - b)1_R = q(c1_R) + r1_R = r1_R$, which is 0 exactly when $r = 0$, by the choice of $c$. So $[a]_c \mapsto a1_R$ is a well-defined, one-to-one function from $\mathbb{Z}_c$ into $R$. It is a homomorphism because $\chi$ is: $[a]_c + [b]_c = [a + b]_c$ goes to $(a + b)1_R = a1_R + b1_R$, and $[a]_c [b]_c = [ab]_c$ goes to $(ab)1_R = (a1_R)(b1_R)$. So $R$ contains a copy of $\mathbb{Z}_c$. In this case $\chi$ is not one-to-one, since $\chi(c) = 0 = \chi(0)$; so $\chi$ is one-to-one exactly in the first case. The case $c = 1$ means $1_R = 0$, which happens only in the zero ring ([[basic-properties-of-rings]]).

The number $c$, or 0 in the first case, is the **characteristic** of $R$. Judson (2026, §16.2) defines it as the least positive $n$ with $na = 0$ for every $a$. He proves that it is the least $n$ with $n1_R = 0$ (Lemma 16.2.7), and that the characteristic of an integral domain is 0 or a prime (Theorem 16.2.8). The script finds that the least positive $n$ with $n \cdot 1 = 0$ is 2 in the field of four matrices and 3 in the field $\mathbb{Z}_3[i]$, both primes, as Judson's theorem requires. In $\mathbb{Z}[i]$, $n \cdot 1 = n$ is never 0 for positive $n$, so its characteristic is 0. The Frobenius proposition applies to every commutative ring with identity of prime characteristic $p$, since there $pa = (p1_R)a = 0$ for every $a$.

### Composites and inverses

Before using isomorphisms to compare rings, we need to know that "is isomorphic to" behaves like a sameness relation. Two facts suffice.

**Proposition.** Let $f: R \to S$ and $h: S \to T$ be homomorphisms.

1. The composite $h \circ f: R \to T$ is a homomorphism, and if $f$ and $h$ are isomorphisms, so is $h \circ f$.
2. If $f$ is an isomorphism, its inverse function $f^{-1}: S \to R$ is an isomorphism.

*Proof.* (1) Using first that $f$ is a homomorphism and then that $h$ is, $h(f(a + b)) = h(f(a) + f(b)) = h(f(a)) + h(f(b))$ and $h(f(ab)) = h(f(a)\,f(b)) = h(f(a))\,h(f(b))$. A composite of bijections is a bijection.

(2) $f^{-1}$ is a bijection. Let $s, t \in S$ and put $a = f^{-1}(s)$, $b = f^{-1}(t)$, so $f(a) = s$ and $f(b) = t$. Then $f(a + b) = s + t$, so $f^{-1}(s + t) = a + b = f^{-1}(s) + f^{-1}(t)$. And $f(ab) = st$, so $f^{-1}(st) = ab = f^{-1}(s) f^{-1}(t)$. $\blacksquare$

With the identity map, this shows that "is isomorphic to" is reflexive, symmetric and transitive: an [[equivalence-relations-and-partitions|equivalence relation]] on rings. The classes are the "abstract rings", and counting the rings with nine elements means counting classes.

## What an isomorphism preserves

An isomorphism matches the elements of two rings one for one and carries every sum and product to the corresponding sum and product. Any property defined only in terms of the elements, the two operations, and counting therefore holds in one ring exactly when it holds in the other. The theorem lists the properties this course uses.

**Theorem.** Let $f: R \to S$ be an isomorphism. Then:

1. $R$ and $S$ have the same number of elements;
2. $R$ is commutative if and only if $S$ is;
3. $R$ has an identity if and only if $S$ does, and then $f(1_R) = 1_S$;
4. $u$ is a unit of $R$ if and only if $f(u)$ is a unit of $S$, so $R$ and $S$ have the same number of units;
5. $a$ is a zero divisor of $R$ if and only if $f(a)$ is a zero divisor of $S$;
6. $R$ is an integral domain, or a field, if and only if $S$ is;
7. if $R$ has an identity, $R$ and $S$ have the same characteristic; and for each positive integer $k$, the equation $x^2 = x$, or $x^k = 0$, or (with identities) $x^2 = 1$ has as many solutions in $R$ as in $S$.

*Proof.* Each statement about $S$ can be pulled back to $R$ with the isomorphism $f^{-1}$, which is an isomorphism by the previous proposition. So it suffices to prove each "only if".

(1) $f$ is a bijection. (2) If $R$ is commutative, so is $f(R) = S$, by part (4) of the first theorem. (3) $f$ is onto, so $f(1_R)$ is an identity of $S$ by part (1) of the proposition on the identity. A ring has only one identity ([[basic-properties-of-rings]]), so $f(1_R) = 1_S$. (4) By (3), $f(1_R) = 1_S$, and part (2) of the same proposition applies.

(5) If $a \neq 0$ and $ab = 0$ for some $b \neq 0$, then $f(a)f(b) = f(0) = 0$. Both $f(a)$ and $f(b)$ are nonzero, because $f$ is one-to-one and $f(0) = 0$. So $f(a)$ is a zero divisor. If instead $ba = 0$, then $f(b)f(a) = f(ba) = 0$, and again $f(a)$ is a zero divisor.

(6) An integral domain is a commutative ring with identity $1 \neq 0$ and no zero divisors. A field is a commutative ring with identity $1 \neq 0$ in which every nonzero element is a unit ([[integral-domains-and-fields]]). Commutativity and the identity transfer by (2) and (3), and $1_S = f(1_R) \neq f(0_R) = 0_S$ because $f$ is one-to-one. Suppose $R$ has no zero divisors. Every element of $S$ is $f(a)$ for some $a$, and if $f(a)$ were a zero divisor, then $a$ would be one, by (5). So $S$ has none. Suppose every nonzero element of $R$ is a unit, and let $s = f(r)$ be a nonzero element of $S$. Then $r \neq 0$, so $r$ is a unit, and $s$ is a unit by (4).

(7) $f(n1_R) = nf(1_R) = n1_S$ by part (3) of the first theorem, and $n1_R = 0$ exactly when $f(n1_R) = 0$, since $f$ is one-to-one and $f(0) = 0$. So the positive integers $n$ with $n1_R = 0$ are those with $n1_S = 0$, and the characteristics agree. For the equations, $f$ carries each side at $x$ to the same side at $f(x)$: $f(x^2) = f(x)^2$ and $f(x^k) = f(x)^k$ on the left, and $f(0_R) = 0_S$ and $f(1_R) = 1_S$ on the right. So if $x$ solves one of the equations in $R$, then $f(x)$ solves it in $S$. Conversely, if $f(x)$ solves it in $S$, then the two sides at $x$ have the same image under $f$, and they are equal because $f$ is one-to-one. Every element of $S$ is $f(x)$ for exactly one $x$. So $f$ restricts to a bijection from the solutions in $R$ onto the solutions in $S$. $\blacksquare$

These properties are the tools for proving that two rings are *not* isomorphic: find one that differs. They never prove the opposite: two rings can agree on every property in the list and still not be isomorphic. The rings $\mathbb{Z}$ and $\mathbb{Z}[x]$ are an example. Both are integral domains of characteristic 0 and not fields, and the units of each are $1$ and $-1$ ([[polynomial-rings]]). In any integral domain, $y^2 = y$ has only the solutions 0 and 1, and $y^2 = 1$ only $1$ and $-1$, because $y(y - 1) = 0$ or $(y - 1)(y + 1) = 0$ forces a factor to be 0. And $y^k = 0$ has only the solution 0: a product of nonzero elements is nonzero, so by induction on $k$ every power of a nonzero $y$ is nonzero. The two rings also have the same number of elements in the sense of (1), a bijection between them. Each can be listed as an infinite sequence without repetition. List $\mathbb{Z}$ as $0, 1, -1, 2, -2, \ldots$. List $\mathbb{Z}[x]$ as $0$ followed by, for $h = 1, 2, 3, \ldots$ in turn, the nonzero polynomials $a_0 + a_1 x + \cdots + a_d x^d$ with $a_d \neq 0$ and $d + \lvert a_0 \rvert + \cdots + \lvert a_d \rvert = h$, in any fixed order. For each $h$ there are only finitely many, since $d \le h$ and every $\lvert a_i \rvert \le h$, and each nonzero polynomial appears for exactly one $h$. Matching the two lists term by term is a bijection. But a homomorphism from $\mathbb{Z}$ onto $\mathbb{Z}[x]$ would send 1 to 1, by the proposition on the identity, and so $n$ to $n$, by the proposition on homomorphisms out of $\mathbb{Z}$. Its image would be the constant polynomials, not all of $\mathbb{Z}[x]$. To show that two rings *are* isomorphic, an isomorphism has to be produced.

### Three rings with nine elements

The rings $\mathbb{Z}_9$, $\mathbb{Z}_3 \times \mathbb{Z}_3$ and $\mathbb{Z}_3[i]$ each have nine elements, and each is commutative with identity. No two are isomorphic:

| | $\mathbb{Z}_9$ | $\mathbb{Z}_3 \times \mathbb{Z}_3$ | $\mathbb{Z}_3[i]$ |
|---|---|---|---|
| units | 6 | 4 | 8 |
| field? | no | no | yes |
| characteristic | 9 | 3 | 3 |
| nonzero $x$ with $x^2 = 0$ | $3, 6$ | none | none |
| solutions of $x^2 = 1$ | 2 | 4 | 2 |

The counts are the script's, and each can be read off.

- Units. The units of $\mathbb{Z}_9$ are the six classes relatively prime to 9, namely $1, 2, 4, 5, 7, 8$ ([[units-and-zero-divisors-in-zn]]). The units of the product are the $2 \cdot 2$ pairs of units ([[subrings-and-direct-products]]). In a field every nonzero element is a unit.
- Characteristic. In $\mathbb{Z}_9$ the least positive $n$ with $n \cdot 1 = 0$ is 9. In the other two rings $1 \cdot 1$ and $2 \cdot 1$ are not 0, and $3 \cdot 1 = 0$.
- Squares. The squares of $0, 1, \ldots, 8$ in $\mathbb{Z}_9$ are $0, 1, 4, 0, 7, 7, 0, 4, 1$, so $x^2 = 0$ for $x = 0, 3, 6$ and $x^2 = 1$ for $x = 1, 8$. In $\mathbb{Z}_3$ only 0 has square 0, and 1 and 2 have square 1. So in the product only $(0, 0)$ has square $(0, 0)$, and the four pairs with coordinates 1 or 2 have square $(1, 1)$. In the field $\mathbb{Z}_3[i]$, $x^2 = 0$ forces $x = 0$, and $x^2 = 1$ means $(x - 1)(x + 1) = 0$, so $x = 1$ or $x = -1$.

$\mathbb{Z}_3[i]$ is a field ([[integral-domains-and-fields]]) and the other two are not, since $3 \cdot 3 = 0$ in $\mathbb{Z}_9$ and $(1, 0)(0, 1) = (0, 0)$ in the product. And $\mathbb{Z}_9 \not\cong \mathbb{Z}_3 \times \mathbb{Z}_3$ for any one of three reasons:

- they have different numbers of units;
- they have different characteristics;
- 3 is a nonzero element of $\mathbb{Z}_9$ with square 0, and the product has none.

Notice that $\mathbb{Z}_3 \times \mathbb{Z}_3$ and $\mathbb{Z}_3[i]$ agree on characteristic and on the absence of nonzero square-zero elements; the units are what separate them.

So there are at least three rings with nine elements up to isomorphism. There are more. For instance, keep the addition of $\mathbb{Z}_9$ and define every product to be 0. The axioms for addition hold as before. Multiplication is associative, since $(ab)c = 0 = a(bc)$, and distributive, since $a(b + c) = 0 = ab + ac$ and $(a + b)c = 0 = ac + bc$. This ring has no identity, because $e \cdot 1 = 0 \neq 1$ for every $e$. By part (3) of the theorem it is isomorphic to none of the three. The comparison of $\mathbb{Z}_9$ with $\mathbb{Z}_3 \times \mathbb{Z}_3$ is a case in which the [[chinese-remainder-theorem|Chinese remainder theorem]] does not apply, since 3 and 3 are not relatively prime.

The same tools settle an infinite case. There is no isomorphism from $\mathbb{Z}$ to $\mathbb{Q}$, although both are commutative rings with identity of the same infinite size. An isomorphism would send 1 to 1 and so, by the uniqueness proposition, $n$ to $n$; its image would be the integers inside $\mathbb{Q}$, not all of $\mathbb{Q}$. More briefly, $\mathbb{Q}$ is a field and $\mathbb{Z}$ is not; the course text makes the same comparison by counting units (Hungerford, 2014, §3.3).

### Producing an isomorphism

How, then, is an isomorphism found? Write down a candidate map and check it. The properties above constrain the candidate. A map onto $S$ must send $1_R$ to $1_S$, and a homomorphism is determined by its values on elements from which the rest are built by the operations. In $\mathbb{Z}_2[x]/(x^2 + x + 1)$ everything is built from 1 and $\alpha$. So a homomorphism to the matrices with $1 \mapsto I$ has no choice but to send $\alpha$ to a matrix satisfying the same equation $M^2 = M + I$. The search reduces to solving that equation.

**Example (the two isomorphisms onto the four matrices).** Exactly two of the four matrices $0$, $I$, $A$, $I + A$ satisfy $M^2 = M + I$, namely $A$ and $I + A$. So there are exactly two isomorphisms from $\mathbb{Z}_2[x]/(x^2 + x + 1)$ onto the ring of four matrices.

The matrix $A$ satisfies the equation, as in the opening, and so does $I + A$, since $(I + A)^2 = I + A^2 = I + A + I = A = (I + A) + I$. The matrices $0$ and $I$ fail: $0^2 = 0$ but $0 + I = I$, and $I^2 = I$ but $I + I = 0$. An isomorphism $f$ sends 1 to $I$, and $f(\alpha)^2 = f(\alpha^2) = f(\alpha + 1) = f(\alpha) + I$. So $f(\alpha)$ is $A$ or $I + A$, and then $f(a + b\alpha) = aI + bf(\alpha)$ because $f$ respects sums. Both maps are isomorphisms. The proof in the Definitions section used only the equation $A^2 = A + I$ and the fact that the four values are different, and with $M = I + A$ in place of $A$ the values $0$, $I$, $I + A$ and $I + (I + A) = A$ are again the four matrices. The script checks that the second map respects both operations. The two isomorphisms differ by the Frobenius map of the field, which sends $\alpha$ to $\alpha^2 = 1 + \alpha$.

**Dual numbers.** The [[subrings-and-direct-products|subrings article]] found a commutative ring $T$ of real matrices $M(a, b) = \begin{pmatrix} a & b \\ 0 & a \end{pmatrix}$, in which $\varepsilon = M(0, 1)$ satisfies $\varepsilon^2 = 0$ and $M(a, b) = aI + b\varepsilon$. The ring $\mathbb{R}[x]/(x^2)$ consists of the classes $[a + bx]$, one for each pair of reals $a$, $b$ (the [[congruence-modulo-a-polynomial|remainders]] of degree less than 2), and its class $[x]$ also squares to 0. Following the recipe, send $[x]$ to $\varepsilon$:

$$\psi\big([a + bx]\big) = M(a, b).$$

**Proposition.** $\psi$ is an isomorphism from $\mathbb{R}[x]/(x^2)$ onto $T$.

The idea is that both rings multiply pairs $(a, b)$ by the same rule, because in both the second basis element squares to 0.

*Proof.* Each class has exactly one representative $a + bx$, so $\psi$ is a function. It is a bijection because each $M(a, b)$ comes from exactly one pair $(a, b)$. Sums: $[a + bx] + [c + dx] = [(a + c) + (b + d)x]$ goes to $M(a + c, b + d) = M(a, b) + M(c, d)$. Products: $(a + bx)(c + dx) = ac + (ad + bc)x + bd\,x^2$, and $bd\,x^2$ is a multiple of the modulus, so

$$[a + bx][c + dx] = [ac + (ad + bc)x] \longmapsto M(ac, \, ad + bc) = M(a, b)\,M(c, d),$$

by the product formula for $T$. $\blacksquare$

For instance $(3 + 2x)(5 - x) = 15 + 7x - 2x^2$, whose class is $[15 + 7x]$, and $M(3, 2)M(5, -1) = M(15, 7)$. This ring is the ring of **dual numbers**. In it, evaluating a real polynomial $f$ at $a + \varepsilon$ gives $f(a) + f'(a)\varepsilon$. By the binomial theorem $(a + \varepsilon)^k = a^k + k a^{k-1} \varepsilon$, since every higher power of $\varepsilon$ is 0, and adding these with the coefficients of $f$ gives $f(a)$ plus the derivative at $a$ times $\varepsilon$. For $f(x) = x^3$ at $a = 2$ this predicts $(2 + \varepsilon)^3 = 8 + 12\varepsilon$, and the script's matrix product $M(2, 1)^3 = M(8, 12)$ agrees. Forward-mode automatic differentiation can be viewed as computing with dual numbers in this way (Baydin et al., 2018, §3.1.1).

The fields $K = \mathbb{Z}_3[x]/(x^2 - 2)$ and $L = \mathbb{Z}_3[x]/(x^2 + x + 2)$ of [[finite-fields-and-field-extensions]] were matched the same way, by sending a square root of 2 in $K$ to a square root of 2 in $L$, and the script there checked all 81 pairs. The ring $\mathbb{Z}_3[i]$ is a third copy of that field. Over $\mathbb{Z}_3$, $x^2 - 2 = x^2 + 1$, so $K = \mathbb{Z}_3[x]/(x^2 + 1)$, and $[a + bx] \mapsto a + bi$ is an isomorphism from $K$ onto $\mathbb{Z}_3[i]$. Each class has exactly one representative $a + bx$ with $a, b \in \mathbb{Z}_3$, and each element of $\mathbb{Z}_3[i]$ is $a + bi$ for exactly one such pair, so the map is a bijection. Sums are taken coefficient by coefficient on both sides. For products, $(a + bx)(c + dx) = ac + (ad + bc)x + bd\,x^2$ and $x^2 = (x^2 + 1) - 1$, so $[a + bx][c + dx] = [(ac - bd) + (ad + bc)x]$, which goes to $(ac - bd) + (ad + bc)i = (a + bi)(c + di)$.

## Worked problems

This problem is from the course's assignment on §3.3 and §6.1. It is solved in full from the results of this unit. The same assignment asks for a proof that a composite of homomorphisms is a homomorphism, which is part (1) of the proposition on composites and inverses above.

**Problem 1.** For real numbers $a$ and $b$ write $N(a, b) = \begin{pmatrix} a & b \\ -b & a \end{pmatrix}$, and let $S = \{\, N(a, b) : a, b \in \mathbb{R} \,\}$. Then $S$ is a subring of $M_2(\mathbb{R})$, and the map $f: \mathbb{C} \to S$ defined by $f(a + bi) = N(a, b)$ is an isomorphism of rings.

The assignment asks for the proof that $f$ is a homomorphism and takes the other two statements as evident. All three are proved here.

*Proof.* *Subring.* The zero matrix is $N(0, 0)$, and $N(a, b) - N(c, d) = N(a - c, b - d)$. For products,

$$N(a, b)\,N(c, d) = \begin{pmatrix} a & b \\ -b & a \end{pmatrix} \begin{pmatrix} c & d \\ -d & c \end{pmatrix} = \begin{pmatrix} ac - bd & ad + bc \\ -(ad + bc) & ac - bd \end{pmatrix} = N(ac - bd, \, ad + bc).$$

So $S$ contains 0 and is closed under subtraction and multiplication, and it is a subring by the [[subrings-and-direct-products|subring test]].

*Homomorphism.* Each complex number is $a + bi$ for exactly one pair of real numbers $a$ and $b$, so $f$ is a function. For sums,

$$f\big((a + bi) + (c + di)\big) = f\big((a + c) + (b + d)i\big) = N(a + c, b + d) = N(a, b) + N(c, d) = f(a + bi) + f(c + di).$$

For products, $(a + bi)(c + di) = (ac - bd) + (ad + bc)i$, so by the product formula above

$$f\big((a + bi)(c + di)\big) = N(ac - bd, \, ad + bc) = N(a, b)\,N(c, d) = f(a + bi)\,f(c + di).$$

*Bijection.* Every element of $S$ is $N(a, b) = f(a + bi)$ for some real $a$ and $b$, so $f$ is onto. If $f(a + bi) = f(c + di)$, the top rows of the two matrices give $a = c$ and $b = d$, so $f$ is one-to-one. $\blacksquare$

The definition on this page does not require a homomorphism to send 1 to 1. Here it does: $f(1) = N(1, 0) = I$, as the proposition on the identity requires of every onto homomorphism. So $f$ is also an isomorphism under the stricter convention.

For example, $(1 + 2i)(3 - i) = 5 + 5i$, and $N(1, 2)\,N(3, -1) = N(1 \cdot 3 - 2 \cdot (-1), \, 1 \cdot (-1) + 2 \cdot 3) = N(5, 5)$. The matrix $J = f(i) = N(0, 1)$ satisfies $J^2 = N(-1, 0) = -I$, as $i^2 = -1$.

By the theorem on what an isomorphism preserves, $S$ is a field, a commutative one inside the noncommutative ring $M_2(\mathbb{R})$. Inverses transfer too. For $a + bi \neq 0$, $(a + bi)^{-1} = \dfrac{a - bi}{a^2 + b^2}$, so $N(a, b)^{-1} = N\Big(\dfrac{a}{a^2 + b^2}, \dfrac{-b}{a^2 + b^2}\Big)$, where $a^2 + b^2 = \det N(a, b)$. For instance $N(1, 2)^{-1} = N(1/5, -2/5)$, and indeed $N(1, 2)\,N(1/5, -2/5) = N(1/5 + 4/5, \, -2/5 + 2/5) = N(1, 0)$.

## Where it leads

- The [[chinese-remainder-theorem|Chinese remainder theorem]] is an isomorphism $\mathbb{Z}_{mn} \cong \mathbb{Z}_m \times \mathbb{Z}_n$ for relatively prime $m$ and $n$, built from the reduction maps of this article; it finds elements like the matrix $E$, equal to their own squares, inside $\mathbb{Z}_{45}$.
- The kernel of a homomorphism, the set of elements sent to 0, is an ideal. [[ideals-and-principal-ideal-domains]] and [[quotient-rings]] develop ideals and the rings $R/I$. The [[first-isomorphism-theorem-for-rings|first isomorphism theorem]] shows that the image of any homomorphism is isomorphic to a quotient of its domain, which accounts for the identifications of [[polynomial-quotient-rings]] at one stroke.
- Groups have homomorphisms too, maps that respect the single group operation ([[group-homomorphisms]]); that article proves the counterparts of the first properties proved here.

## What we have learned

A homomorphism respects both operations, and an isomorphism, a bijective homomorphism, shows two rings to be one ring under different names. Every homomorphism sends 0 to 0 and negatives to negatives, and its image is a subring; it need not send 1 to 1. Isomorphisms preserve every property defined by the operations, which told apart three rings with nine elements. Proving that two rings are isomorphic needs an explicit map.

One example points further. The matrix $E$ is its own square, and it acts as an identity on part of the matrix ring but not on all of it. A ring as plain as $\mathbb{Z}_{45}$ contains elements like that. The next article, [[chinese-remainder-theorem|The Chinese Remainder Theorem]], finds two, 36 and 10, and shows that $\mathbb{Z}_{45}$ is $\mathbb{Z}_5 \times \mathbb{Z}_9$ under another name.

## References

- Baydin, A. G., Pearlmutter, B. A., Radul, A. A., and Siskind, J. M. (2018). Automatic differentiation in machine learning: a survey. *Journal of Machine Learning Research*, 18, 1–43. §3.1.1: forward-mode automatic differentiation viewed as evaluating a function on dual numbers $v + \dot v \varepsilon$ with $\varepsilon^2 = 0$.
- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §3.3. Brooks/Cole, Cengage Learning. The course text: the definitions of isomorphism and homomorphism; $f(0_R) = 0_S$, $f(-a) = -f(a)$ and $f(a - b) = f(a) - f(b)$, and for onto homomorphisms from a ring with identity, $f(1_R)$ is the identity of $S$ and units go to units (Theorem 3.10); the image of a homomorphism is a subring (Corollary 3.11).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §16.2: the characteristic of a ring, Lemma 16.2.7 (it is the additive order of 1) and Theorem 16.2.8 (an integral domain has characteristic 0 or a prime); §16.3: ring homomorphisms and isomorphisms, reduction $\mathbb{Z} \to \mathbb{Z}_n$ (Example 16.3.1), evaluation homomorphisms (Example 16.3.2), and first properties (Proposition 16.3.3).
