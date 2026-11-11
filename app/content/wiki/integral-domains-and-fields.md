---
title: Integral Domains and Fields
summary: The commutative rings in which products of nonzero elements are nonzero (integral domains) and in which every nonzero element can be inverted (fields). Proofs that every field is an integral domain, that a ring is an integral domain exactly when nonzero factors can be cancelled, and that every finite integral domain is a field; the rings Z_n[i] of Gaussian integers modulo n as a running example, with a field of nine elements and the theorem that Z_p[i] is a field exactly when -1 has no square root modulo p, which for an odd prime p happens exactly when p leaves remainder 3 on division by 4.
tags: abstract algebra, rings, integral domains, fields, cancellation, zero divisors, finite fields, proofs
topic: rings
---

The equation $x^2 = 1$ is solved in school by factoring: $(x - 1)(x + 1) = 0$, so $x - 1 = 0$ or $x + 1 = 0$, and $x = \pm 1$. The second step, from a product equal to 0 to a factor equal to 0, is a property of the number system and not of algebra in general. Counting the solutions in four rings shows how much depends on it.

| Ring | Solutions of $x^2 = 1$ |
|---|---|
| $\mathbb{Z}_{13}$ | 2: $1, 12$ |
| $\mathbb{Z}_{24}$ | 8: $1, 5, 7, 11, 13, 17, 19, 23$ |
| $\mathbb{Z}_5[i]$ (defined below) | 4: $1, 4, 2i, 3i$ |
| functions $\mathbb{R} \to \mathbb{R}$ | infinitely many: every function whose values are all $\pm 1$ |

In the three rings with extra solutions, the factoring step fails because nonzero elements can multiply to zero, as [[modular-arithmetic|the integers modulo $n$]] showed for $\mathbb{Z}_{24}$. Commutative rings with identity in which this cannot happen are the **integral domains**, and the factoring argument works in every one of them. Those in which, beyond that, every nonzero element can be divided by are the **fields**. The two kinds are the rings in which the algebra of the integers, and of the rational numbers, can be carried out unchanged.

This is the third article of [[rings|Rings]]. It covers the definitions of integral domain and field in §3.1 of the course text and Theorems 3.7, 3.8 and 3.9 of §3.2 (Hungerford, 2014). It uses the units and zero divisors of an arbitrary ring from [[basic-properties-of-rings]].

## Definitions

**Definition.** An **integral domain** is a commutative ring $R$ with identity $1_R \neq 0_R$ in which, for all $a$ and $b$ in $R$,

$$ab = 0_R \quad \text{implies} \quad a = 0_R \text{ or } b = 0_R.$$

Equivalently, an integral domain is a commutative ring with identity $1_R \neq 0_R$ that has no zero divisors: the product of two nonzero elements is nonzero.

**Definition.** A **field** is a commutative ring $R$ with identity $1_R \neq 0_R$ in which every nonzero element is a unit.

The condition $1_R \neq 0_R$ excludes only the zero ring, by the [[basic-properties-of-rings|proposition on the identity]]; a field must have at least the two elements $0$ and $1$. In a field, division by a nonzero element $b$ is defined as multiplication by $b^{-1}$, and with that definition the rules for fractions of school algebra hold, because their proofs use only the field properties. The rings of the course so far sort as follows.

| Ring | Integral domain | Field |
|---|---|---|
| $\mathbb{Q}$, $\mathbb{R}$, $\mathbb{C}$ | yes | yes |
| $\mathbb{Z}_p$, $p$ prime | yes | yes |
| $\mathbb{Z}$ | yes | no: 2 is not a unit |
| Gaussian integers $\mathbb{Z}[i]$ | yes | no: $2 + i$ is not a unit |
| polynomials $\mathbb{Z}[x]$ | yes | no: $x$ is not a unit |
| $\mathbb{Z}_n$, $n$ composite | no | no |
| functions $\mathbb{R} \to \mathbb{R}$ | no: $\lvert x \rvert + x$ is a zero divisor | no |
| even integers $2\mathbb{Z}$ | no: no identity | no |
| $2 \times 2$ real matrices | no: not commutative | no |

The entries for $\mathbb{Z}_n$ are the theorem on [[units-and-zero-divisors-in-zn|prime moduli]]: $\mathbb{Z}_n$ has no zero divisors, and every nonzero element is a unit, exactly when $n$ is prime. The units of $\mathbb{Z}[i]$ and of the functions are found in [[basic-properties-of-rings]], and the absence of zero divisors in $\mathbb{Z}[i]$ is proved below. For $\mathbb{Z}[x]$: if $f$ and $g$ are nonzero with leading coefficients $a$ and $b$, then the leading coefficient of $fg$ is $ab \neq 0$, so $fg \neq 0$; and $x$ is not a unit because $xg$ has no constant term for any polynomial $g$, so it is never $1$.

Rings that satisfy every condition for a field except commutativity are called **division rings**; the quaternions are the standard example (Judson, 2026, Example 16.1.7). They do not appear in this course.

## Every field is an integral domain

**Theorem.** Every field is an integral domain.

*Proof.* A field $F$ is commutative with $1_F \neq 0_F$ by definition, so it remains to show that $F$ has no zero divisors. Every nonzero element of $F$ is a unit, and a unit is not a zero divisor, by the proposition in [[basic-properties-of-rings]]. So no nonzero element of $F$ is a zero divisor. $\blacksquare$

This is the course text's Theorem 3.8. The converse is false: $\mathbb{Z}$, $\mathbb{Z}[i]$ and $\mathbb{Z}[x]$ are integral domains that are not fields.

The theorem also gives an easy way to recognize integral domains. A subset of a field that contains 1 and is closed under subtraction and multiplication is a [[subrings-and-direct-products|subring]] of the field, and it inherits the absence of zero divisors.

**Proposition.** Let $F$ be a field and let $D$ be a subset of $F$ that contains $1_F$ and is a ring under the operations of $F$. Then $D$ is an integral domain.

*Proof.* Multiplication in $D$ is multiplication in $F$, so it is commutative; $1_F$ is an identity for $D$ and differs from $0_F$. If $a$ and $b$ are in $D$ and $ab = 0$, then $ab = 0$ in $F$, which is an integral domain by the theorem, so $a = 0$ or $b = 0$. $\blacksquare$

So $\mathbb{Z}$ and $\mathbb{Z}[i]$, which sit inside the field $\mathbb{C}$ and contain 1, are integral domains. The converse holds as well, in the sense that every integral domain sits inside some field: the integers inside the rationals, and in general an integral domain inside its **field of fractions**, built from pairs $(a, b)$ with $b \neq 0$ exactly as the rationals are built from pairs of integers in [[equivalence-relations-and-partitions]] (Judson, 2026, Theorem 18.1.4).

## Cancellation

In ordinary algebra a nonzero factor can be cancelled from both sides of an equation. In $\mathbb{Z}_{21}$ it cannot always: $14 \cdot 1 = 14$ and $14 \cdot 4 = 56 = 14$, but $1 \neq 4$. Cancellation is exactly the property that defines integral domains, phrased differently.

**Theorem.** Let $R$ be a commutative ring with identity $1_R \neq 0_R$. Then $R$ is an integral domain if and only if cancellation holds: whenever $a \neq 0$ and $ab = ac$, then $b = c$.

*Proof.* Suppose $R$ is an integral domain, $a \neq 0$ and $ab = ac$. Then

$$a(b - c) = ab - ac = 0$$

by the rules of signs. Since $a \neq 0$ and $R$ has no zero divisors, $b - c = 0$, that is, $b = c$.

Conversely, suppose cancellation holds, and let $ab = 0$. If $a = 0$ we are done. If $a \neq 0$, write the equation as $ab = a \cdot 0$, which is true because $a \cdot 0 = 0$. Cancelling $a$ gives $b = 0$. $\blacksquare$

The first half is the course text's Theorem 3.7, and the equivalence is Judson's Proposition 16.2.4.

The factoring argument for $x^2 = 1$ now works in any integral domain $R$. If $x^2 = 1$, then $(x - 1)(x + 1) = x^2 + x - x - 1 = x^2 - 1 = 0$, so $x - 1 = 0$ or $x + 1 = 0$, and $x = 1$ or $x = -1$. There are at most two solutions, and exactly one when $1 = -1$. Each extra solution in the table at the top of this article is evidence of zero divisors.

## The Gaussian integers modulo $n$

The finite rings so far have all been rings $\mathbb{Z}_n$, in which the integral domains and the fields turned out to be the same, those with $n$ prime. A second family of finite rings shows more. For a positive integer $n$ let

$$\mathbb{Z}_n[i] = \{\, a + bi : a, b \in \mathbb{Z}_n \,\},$$

with $i$ a symbol, $a + bi = c + di$ exactly when $a = c$ and $b = d$ in $\mathbb{Z}_n$, and operations copied from the Gaussian integers:

$$(a + bi) + (c + di) = (a + c) + (b + d)i, \qquad (a + bi)(c + di) = (ac - bd) + (ad + bc)i,$$

with the arithmetic in the coordinates done in $\mathbb{Z}_n$. This is the rule $i^2 = -1$, applied with the coordinates taken modulo $n$. The ring has $n^2$ elements; $\mathbb{Z}_3[i]$ has the nine elements $0, 1, 2, i, 1 + i, 2 + i, 2i, 1 + 2i, 2 + 2i$.

**Proposition.** $\mathbb{Z}_n[i]$ is a commutative ring with identity $1 = 1 + 0i$.

*Proof.* Addition is coordinatewise, so its laws are those of $\mathbb{Z}_n$: the zero is $0 + 0i$, and the negative of $a + bi$ is $(-a) + (-b)i$. Multiplication is commutative because the formula is symmetric under exchanging $(a, b)$ with $(c, d)$, and $(1 + 0i)(c + di) = c + di$. For associativity, expanding either $((a + bi)(c + di))(e + fi)$ or $(a + bi)((c + di)(e + fi))$ with the formula gives

$$(ace - adf - bcf - bde) + (acf + ade + bce - bdf)i,$$

and the two expansions use only the commutative, associative and distributive laws of $\mathbb{Z}_n$, so they agree. Distributivity is checked the same way: both $(a + bi)((c + di) + (e + fi))$ and $(a + bi)(c + di) + (a + bi)(e + fi)$ equal $(ac + ae - bd - bf) + (ad + af + bc + be)i$. $\blacksquare$

The script also verifies every ring law by brute force for $n = 2, 3, 4, 5$. The same proof, with $\mathbb{Z}_n$ replaced by any commutative ring $R$, shows that $R[i]$ is a ring; with $R = \mathbb{Z}$ it is the Gaussian integers.

The norm $N(a + bi) = a^2 + b^2$, now an element of $\mathbb{Z}_n$, is still multiplicative, $N(zw) = N(z)N(w)$, by the same expansion as in [[basic-properties-of-rings|the proof for $\mathbb{Z}[i]$]], which used only the laws of a commutative ring. It is also still $z$ times its conjugate: $(a + bi)(a - bi) = a^2 + b^2$.

### Two examples

**$\mathbb{Z}_3[i]$ has no zero divisors.** The squares in $\mathbb{Z}_3$ are $0^2 = 0$, $1^2 = 1$ and $2^2 = 1$, so a sum of two squares $a^2 + b^2$ is $0$ only when $a = b = 0$: the norm of a nonzero element is nonzero. Now suppose $zw = 0$ in $\mathbb{Z}_3[i]$. Then $N(z)N(w) = N(0) = 0$ in $\mathbb{Z}_3$, and $\mathbb{Z}_3$ is an integral domain, so $N(z) = 0$ or $N(w) = 0$, and therefore $z = 0$ or $w = 0$. So $\mathbb{Z}_3[i]$ is an integral domain.

**$\mathbb{Z}_5[i]$ has zero divisors.** In $\mathbb{Z}_5$, $2^2 = 4 = -1$, so $-1$ has a square root, and

$$(2 + i)(2 - i) = 4 - i^2 = 4 + 1 = 5 = 0.$$

The script finds 8 zero divisors and 16 units among the 24 nonzero elements of $\mathbb{Z}_5[i]$; every nonzero element is one or the other. Cancellation fails accordingly: $(2 + i) \cdot 1 = 2 + i$ and $(2 + i)(3 + 4i) = 2 + 11i = 2 + i$, but $1 \neq 3 + 4i$. The difference of the two cancelled factors, $(3 + 4i) - 1 = 2 + 4i = 2 - i$, is the partner that $2 + i$ sends to zero.

{{figure: z3i-z5i.svg | Left: the multiplication table of Z_3[i], the Gaussian integers modulo 3. Only row 0 and column 0 contain zeros, and every other row contains exactly one 1 (blue), so every nonzero element has an inverse: Z_3[i] is a field with 9 elements. Right: the 25 x 25 multiplication table of Z_5[i], marking only products equal to 0 (orange) and 1 (blue). The rows with orange cells away from the edge, such as the row of 2 + i, belong to the 8 zero divisors; they contain no 1.}}

## Finite integral domains are fields

The table of $\mathbb{Z}_3[i]$ shows more than the absence of zero divisors: every nonzero element has an inverse. That is not a coincidence.

**Theorem.** Every finite integral domain is a field.

*Proof.* Let $R$ be a finite integral domain and let $a$ be a nonzero element. It must be shown that $a$ is a unit. List the elements of $R$ as $r_1, r_2, \ldots, r_m$, all different, and consider the products

$$ar_1, \; ar_2, \; \ldots, \; ar_m.$$

These are all different: if $ar_j = ar_k$, then $r_j = r_k$ by cancellation, which holds in an integral domain, so $j = k$. Thus the list contains $m$ different elements of $R$, and $R$ has only $m$ elements, so every element of $R$ appears in the list. In particular $1_R$ does: $ar_j = 1_R$ for some $j$. Since $R$ is commutative, also $r_j a = 1_R$, so $a$ is a unit. $\blacksquare$

This is the course text's Theorem 3.9 and Judson's Theorem 16.2.5. The argument is the one used for $\mathbb{Z}_n$ in [[units-and-zero-divisors-in-zn]], where multiplying by a fixed unit rearranged the elements; here the hypothesis is only that $a$ is not a zero divisor, and finiteness supplies the rest. It gives a second proof that $\mathbb{Z}_p$ is a field for $p$ prime: $\mathbb{Z}_p$ is finite, and it is an integral domain because $p \mid ab$ implies $p \mid a$ or $p \mid b$ by [[fundamental-theorem-of-arithmetic|Euclid's lemma]].

Finiteness is necessary. In $\mathbb{Z}$, multiplying by 2 sends the integers to the even integers, all different, but the list never reaches 1, which is possible only because the list is infinite.

In $\mathbb{Z}_3[i]$, multiplying the eight nonzero elements $1, 2, i, 1 + i, 2 + i, 2i, 1 + 2i, 2 + 2i$ by $1 + i$ gives

$$1 + i, \; 2 + 2i, \; 2 + i, \; 2i, \; 1, \; 1 + 2i, \; 2, \; i,$$

the same eight elements in a new order. The fifth entry is 1, so $(1 + i)(2 + i) = 1$: indeed $(1 + i)(2 + i) = 2 + i + 2i + i^2 = 1 + 3i = 1$ in $\mathbb{Z}_3[i]$. The theorem guarantees that the inverse exists without saying how to find it. The norm finds it directly: from $z \bar{z} = N(z)$, where $\bar z = a - bi$,

$$z^{-1} = N(z)^{-1} \, \bar{z}$$

whenever $N(z)$ is a unit of $\mathbb{Z}_n$. For $z = 1 + i$, $N(z) = 2$, whose inverse in $\mathbb{Z}_3$ is 2, so $z^{-1} = 2(1 - i) = 2 - 2i = 2 + i$.

So $\mathbb{Z}_3[i]$ is a field with nine elements, the first field in the course whose number of elements is not prime. The unit on [[finite-fields-and-field-extensions|building fields from irreducible polynomials]] constructs it again, as a quotient of the polynomial ring $\mathbb{Z}_3[x]$, along with fields of every prime power size.

## When is $\mathbb{Z}_p[i]$ a field?

The two examples differ in one respect: $-1$ has a square root in $\mathbb{Z}_5$ but not in $\mathbb{Z}_3$. That is the whole story.

**Theorem.** Let $p$ be a prime. Then $\mathbb{Z}_p[i]$ is a field if and only if there is no $x$ in $\mathbb{Z}_p$ with $x^2 = -1$.

*Proof.* Suppose $x^2 = -1$ for some $x$ in $\mathbb{Z}_p$. Then

$$(x + i)(x - i) = x^2 - xi + xi - i^2 = x^2 + 1 = 0,$$

and $x + i$ and $x - i$ are nonzero, because their coefficients of $i$ are $1$ and $-1$, which are nonzero in $\mathbb{Z}_p$. So $\mathbb{Z}_p[i]$ has zero divisors and is not a field.

Conversely, suppose $-1$ has no square root in $\mathbb{Z}_p$, and let $z = a + bi$ be nonzero. If $N(z) = a^2 + b^2$ were 0, then $b \neq 0$, since $b = 0$ would give $a^2 = 0$ and hence $a = 0$ in the integral domain $\mathbb{Z}_p$. Then $b$ is a unit of the field $\mathbb{Z}_p$, and dividing $a^2 + b^2 = 0$ by $b^2$ gives $(ab^{-1})^2 = -1$, contrary to the assumption. So $N(z) \neq 0$, which makes $N(z)$ a unit of $\mathbb{Z}_p$, and

$$z \cdot N(z)^{-1}(a - bi) = N(z)^{-1}(a^2 + b^2) = 1.$$

So every nonzero element of $\mathbb{Z}_p[i]$ is a unit, and since $\mathbb{Z}_p[i]$ is commutative with $1 \neq 0$, it is a field. $\blacksquare$

The proof of the converse did not use the theorem on finite integral domains; it produced the inverse directly. For $p = 2$, $-1 = 1 = 1^2$, so $\mathbb{Z}_2[i]$ is not a field, and indeed $(1 + i)^2 = 1 + 2i + i^2 = 0$ there.

Running the test over the primes below 100, the script finds that $\mathbb{Z}_p[i]$ is a field for

$$p = 3, 7, 11, 19, 23, 31, 43, 47, 59, 67, 71, 79, 83,$$

and not for $p = 2, 5, 13, 17, 29, 37, 41, 53, 61, 73, 89, 97$. Every prime in the first list leaves remainder 3 on division by 4, and every odd prime in the second leaves remainder 1. The pattern holds for every prime.

**Theorem.** Let $p$ be an odd prime. Then $x^2 = -1$ has a solution in $\mathbb{Z}_p$ if and only if $p \equiv 1 \pmod 4$. Consequently $\mathbb{Z}_p[i]$ is a field if and only if $p \equiv 3 \pmod 4$.

*Proof.* Suppose $p \equiv 1 \pmod 4$. By [[units-and-zero-divisors-in-zn|Wilson's theorem]], $(p - 1)! \equiv -1 \pmod p$. Pairing each factor $k$ with $p - k \equiv -k$, for $k = 1, \ldots, (p - 1)/2$, rewrites the factorial as

$$(p - 1)! \equiv \prod_{k=1}^{(p-1)/2} k \cdot (-k) = (-1)^{(p-1)/2} \left( \left(\tfrac{p - 1}{2}\right)! \right)^2 \pmod p,$$

and $(p - 1)/2$ is even, so $x = \left(\frac{p - 1}{2}\right)!$ satisfies $x^2 \equiv -1 \pmod p$.

Conversely, suppose $x^2 = -1$ in $\mathbb{Z}_p$. Then $x \neq 1$ and $x \neq -1$, since either would give $x^2 = 1$, and $1 \neq -1$ because $p$ is odd. For each nonzero $a$ in $\mathbb{Z}_p$ consider the set

$$Q_a = \{a, \; xa, \; -a, \; -xa\}.$$

Its four elements are different: two of them being equal would mean, after cancelling the nonzero factor $a$ in the field $\mathbb{Z}_p$, that $1 = x$, $1 = -1$, $1 = -x$ or $x = -x$, and each of these is impossible ($x = -x$ would give $2x = 0$, so $x = 0$, but $0^2 \neq -1$). Each $Q_a$ consists of nonzero elements, and multiplying its elements by $x$ or by $-1$ gives elements of $Q_a$ again, because $x \cdot xa = -a$ and $x \cdot (-xa) = a$. So if $b$ lies in $Q_a$, then $xb$, $-b$ and $-xb$ lie in $Q_a$ too, and $Q_b = Q_a$, since both sets have four elements: for example $b = xa$ gives $Q_b = \{xa, -a, -xa, a\}$. Hence two of these sets are either equal or disjoint, and they split the $p - 1$ nonzero elements of $\mathbb{Z}_p$ into disjoint blocks of four, as in [[equivalence-relations-and-partitions|a partition]]. Therefore $4 \mid p - 1$, that is, $p \equiv 1 \pmod 4$.

The last sentence of the theorem follows from the previous theorem, since an odd prime leaves remainder 1 or 3 on division by 4. $\blacksquare$

For $p = 13$, $x = 6! = 720 \equiv 5$, and $5^2 = 25 \equiv -1 \pmod{13}$, so $(5 + i)(5 - i) = 0$ in $\mathbb{Z}_{13}[i]$; there the twelve nonzero elements split into the blocks $\{1, 5, 12, 8\}$, $\{2, 10, 11, 3\}$ and $\{4, 7, 9, 6\}$. The script confirms the factorial formula for every prime $p \equiv 1 \pmod 4$ below 100. A second proof of the converse, with powers instead of blocks, comes from [[fermats-little-theorem|Fermat's little theorem]] in the next unit: if $x^2 = -1$, then $x^{p - 1} = (-1)^{(p-1)/2}$, which must equal 1.

## Where it leads

- Fields are the natural coefficients for polynomials: over a field, polynomials have a [[polynomial-division-algorithm|division algorithm]] and unique factorization, in parallel with the integers.
- The field $\mathbb{Z}_3[i]$ with nine elements is the first of the finite fields that the unit on [[finite-fields-and-field-extensions]] constructs from irreducible polynomials.
- Whether a quotient ring is an integral domain or a field is decided by the ideal it comes from, in [[quotient-rings]].
- Building larger rings from smaller ones, and finding rings inside rings, is the subject of [[subrings-and-direct-products]], which shows that a product of two fields is never a field.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §3.1 and §3.2. Brooks/Cole, Cengage Learning. The course text: the definitions of integral domain and field, both with $1_R \neq 0_R$ (§3.1); cancellation in an integral domain (Theorem 3.7); every field is an integral domain (Theorem 3.8); every finite integral domain is a field (Theorem 3.9).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §16.2 (integral domains, division rings and fields); Proposition 16.2.4 (a commutative ring with identity is an integral domain if and only if cancellation holds); Theorem 16.2.5 (every finite integral domain is a field); Example 16.1.7 (the quaternions, a noncommutative division ring); Theorem 18.1.4 (every integral domain embeds in a field, its field of fractions).
