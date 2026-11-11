---
title: Basic Properties of Rings
summary: The first theorems about an arbitrary ring, each proved from the axioms alone. The zero, negatives and the identity are unique; a times 0 is 0; the rules of signs, including why (-1)(-1) = 1; multiples and powers, and why (a + b)^2 has four terms for matrices; units and the uniqueness of inverses, with the units of the Gaussian integers found from the norm; the group of units and the order of inverses in a product; and zero divisors among matrices and functions.
tags: abstract algebra, rings, units, zero divisors, Gaussian integers, proofs
topic: rings
---

Why is $(-1)(-1) = 1$? Explanations in school appeal to patterns or to debts, and they are persuasive without being proofs. In a ring the question has a definite answer: the product is forced by the axioms. The same short argument that settles it for integers settles it in $\mathbb{Z}_{21}$, where $-1$ is the class 20 and indeed $20 \cdot 20 = 400 = 21 \cdot 19 + 1$, and for $2 \times 2$ matrices, where $(-I)(-I) = I$, and for functions. None of those cases needs a separate check.

This article derives the first consequences of the [[definition-of-a-ring|ring axioms]]: the familiar rules for zero and for signs, which hold in every ring, and the rules about inverses, which hold for the elements that have them. Where a familiar rule needs commutativity, such as $(a + b)^2 = a^2 + 2ab + b^2$, the article shows a ring in which it fails. The last two sections carry the ideas of units and zero divisors, met for $\mathbb{Z}_n$ in [[units-and-zero-divisors-in-zn]], over to every ring.

This is the second article of [[rings|Rings]]. It covers §3.2 of the course text (Hungerford, 2014) up to the definitions of units and zero divisors. Throughout, $R$ is a ring, and $a$, $b$, $c$ are elements of $R$.

## Zero and negatives

The axioms say that a zero element exists and that each element has an additive inverse, but not that either is unique. Both are.

**Proposition.** A ring has exactly one zero element.

*Proof.* Suppose $z$ and $z'$ are both zero elements, so that $a + z = a$ and $a + z' = a$ for every $a$ in $R$. Taking $a = z$ in the second equation and $a = z'$ in the first, and using commutativity of addition,

$$z = z + z' = z' + z = z'. \qquad \blacksquare$$

**Proposition.** Each element $a$ of a ring has exactly one additive inverse.

*Proof.* Suppose $a + x = 0$ and $a + y = 0$. Then

$$x = x + 0 = x + (a + y) = (x + a) + y = (a + x) + y = 0 + y = y,$$

using the zero element, the second equation, associativity, commutativity, the first equation and the zero element again. $\blacksquare$

The unique additive inverse of $a$ is written $-a$, and **subtraction** is defined by $a - b = a + (-b)$. In $\mathbb{Z}_{21}$, $-5 = 16$, since $5 + 16 = 21 = 0$, and $3 - 5 = 3 + 16 = 19$.

**Proposition (additive cancellation).** If $a + b = a + c$, then $b = c$.

*Proof.* Add $-a$ on the left of both sides: $-a + (a + b) = -a + (a + c)$. By associativity this is $(-a + a) + b = (-a + a) + c$, that is, $0 + b = 0 + c$, so $b = c$. $\blacksquare$

Uniqueness gives a convenient way to identify a negative: to show that some element $y$ equals $-x$, it is enough to show $x + y = 0$. Two rules follow at once.

- $-(-a) = a$, because $-a + a = 0$, so $a$ is the additive inverse of $-a$.
- $-(a + b) = (-a) + (-b)$, because $(a + b) + ((-a) + (-b)) = (a + (-a)) + (b + (-b)) = 0$, after rearranging the four terms by associativity and commutativity of addition.

The uniqueness of negatives, additive cancellation and the two rules are Hungerford's Theorems 3.3 and 3.4 and parts of Theorem 3.5. All of these results use only the axioms for addition, so they hold in any system with an associative, commutative addition, a zero and negatives.

## Multiplying by zero

No axiom mentions the product of an element with 0. The connection has to come from the distributive laws, the only axioms that involve both operations.

**Proposition.** For every $a$ in $R$, $a \cdot 0 = 0$ and $0 \cdot a = 0$.

*Proof.* Since $0 + 0 = 0$, the distributive law gives

$$a \cdot 0 = a(0 + 0) = a \cdot 0 + a \cdot 0.$$

The left side equals $a \cdot 0 + 0$, so $a \cdot 0 + 0 = a \cdot 0 + a \cdot 0$, and additive cancellation leaves $0 = a \cdot 0$. The other distributive law gives $0 \cdot a = 0 \cdot a + 0 \cdot a$ in the same way, so $0 \cdot a = 0$. $\blacksquare$

The proof uses the fact that $0 + 0 = 0$ and nothing about what 0 "is". In $M_2(\mathbb{R})$ it says that any matrix times the zero matrix is the zero matrix, and in the ring of functions that $f \cdot 0$ is the zero function, both of which are obvious by computation; the point is that they did not need computing.

## Signs

**Proposition.** For all $a$ and $b$ in $R$:

1. $a(-b) = -(ab) = (-a)b$;
2. $(-a)(-b) = ab$;
3. $a(b - c) = ab - ac$ and $(a - b)c = ac - bc$.

If $R$ has an identity, then also

4. $(-1)a = -a = a(-1)$, and in particular $(-1)(-1) = 1$.

*Proof.* (1) By the distributive law and the previous proposition,

$$ab + a(-b) = a(b + (-b)) = a \cdot 0 = 0.$$

So $a(-b)$ is an additive inverse of $ab$, and by uniqueness $a(-b) = -(ab)$. Similarly $ab + (-a)b = (a + (-a))b = 0 \cdot b = 0$, so $(-a)b = -(ab)$.

(2) Apply (1) twice, the second time with $-a$ in place of $a$, and then the rule $-(-x) = x$:

$$(-a)(-b) = -((-a)b) = -(-(ab)) = ab.$$

(3) $a(b - c) = a(b + (-c)) = ab + a(-c) = ab + (-(ac)) = ab - ac$, by the distributive law and (1). The second identity is proved the same way.

(4) By (1) with $a = 1$, $(-1)b = -(1 \cdot b) = -b$, and $a(-1) = -(a \cdot 1) = -a$ in the same way. Taking $b = -1$ gives $(-1)(-1) = -(-1) = 1$. $\blacksquare$

This is the course text's Theorem 3.5 and Judson's Proposition 16.1.8. It answers the opening question: $(-1)(-1) = 1$ in every ring with identity, because $-1$ times anything is the negative of that thing, and the negative of $-1$ is $1$. No ring can be built in which $(-1)(-1) = -1$ unless $1 = -1$, as happens in $\mathbb{Z}_2$.

The script checks the rules numerically in $M_2(\mathbb{Z})$ with

$$A = \begin{pmatrix} 1 & 1 \\ 0 & 1 \end{pmatrix}, \quad B = \begin{pmatrix} 1 & 0 \\ 1 & 1 \end{pmatrix}, \quad AB = \begin{pmatrix} 2 & 1 \\ 1 & 1 \end{pmatrix}:$$

both $A(-B)$ and $(-A)B$ equal $\begin{pmatrix} -2 & -1 \\ -1 & -1 \end{pmatrix} = -(AB)$, and $(-A)(-B) = AB$. In $\mathbb{Z}_{21}$ it confirms $(-a)(-b) = ab$ for all 441 pairs.

## Multiples and powers

Repeated addition and repeated multiplication need notation. For a positive integer $n$ define

$$na = \underbrace{a + a + \cdots + a}_{n \text{ terms}}, \qquad 0a = 0, \qquad (-n)a = n(-a),$$

and for a positive integer $n$ define $a^n = a \cdot a \cdots a$ with $n$ factors. By associativity no parentheses are needed in either expression. Induction on the number of terms proves the expected rules for all integers $m$ and $n$ and all positive integers $k$ and $l$:

$$(m + n)a = ma + na, \qquad m(na) = (mn)a, \qquad n(a + b) = na + nb,$$

$$a^k a^l = a^{k + l}, \qquad (a^k)^l = a^{kl}.$$

The integer $n$ in $na$ is not an element of $R$, so $na$ is not a ring product. In a ring with identity, though, $na = (n1)a$, where $n1 = 1 + \cdots + 1$ is an element of $R$, by the distributive law. In $\mathbb{Z}_{21}$, $5 \cdot 4 = 20$ and $(-5) \cdot 4 = 1$, and the script checks the first three rules for all $a$ and $b$ in $\mathbb{Z}_{21}$ and $m$, $n$ from $-5$ to 5. If $R$ has an identity, $a^0$ is defined to be $1$.

### What needs commutativity

Two familiar rules need commutativity of multiplication: $(ab)^n = a^n b^n$, and the binomial expansion. Without commutativity, the distributive laws give only

$$(a + b)^2 = (a + b)a + (a + b)b = a^2 + ba + ab + b^2,$$

and the middle terms combine into $2ab$ exactly when $ab = ba$. With the matrices $A$ and $B$ above, where $AB \neq BA$,

$$(A + B)^2 = \begin{pmatrix} 2 & 1 \\ 1 & 2 \end{pmatrix}^2 = \begin{pmatrix} 5 & 4 \\ 4 & 5 \end{pmatrix}, \qquad A^2 + 2AB + B^2 = \begin{pmatrix} 6 & 4 \\ 4 & 4 \end{pmatrix},$$

while $A^2 + AB + BA + B^2 = \begin{pmatrix} 5 & 4 \\ 4 & 5 \end{pmatrix}$, as the four-term expansion requires. In a commutative ring the usual binomial theorem holds.

## The identity

**Proposition.** A ring has at most one identity.

*Proof.* Suppose $e$ and $e'$ both satisfy $ea = a = ae$ and $e'a = a = ae'$ for every $a$. Then $e = ee'$, because $e'$ is an identity, and $ee' = e'$, because $e$ is an identity. So $e = e'$. $\blacksquare$

The proof uses each identity on one side only, so it shows a little more: an element that is an identity on the left equals any element that is an identity on the right.

**Proposition.** In a ring with identity, if $1_R = 0_R$, then $R = \{0_R\}$.

*Proof.* For every $a$ in $R$, $a = a \cdot 1_R = a \cdot 0_R = 0_R$, by the proposition on multiplying by zero. $\blacksquare$

So the condition $1_R \neq 0_R$, which the definitions of [[integral-domains-and-fields|integral domains and fields]] impose, excludes exactly one ring, the zero ring.

## Units

**Definition.** Let $R$ be a ring with identity. An element $a$ of $R$ is a **unit** if there is an element $b$ of $R$ with

$$ab = 1_R = ba.$$

Such a $b$ is a (multiplicative) **inverse** of $a$.

In a noncommutative ring both equations are required. For $\mathbb{Z}_n$, where multiplication commutes, this is the definition in [[units-and-zero-divisors-in-zn]].

**Proposition.** A unit has exactly one inverse.

*Proof.* Suppose $b$ and $c$ are both inverses of $a$. Then $ab = 1 = ac$, so by the rules of signs

$$a(b - c) = ab - ac = 1 - 1 = 0.$$

Multiplying on the left by $b$ and using $ba = 1$,

$$b - c = 1(b - c) = (ba)(b - c) = b\big(a(b - c)\big) = b \cdot 0 = 0,$$

so $b = c$. $\blacksquare$

The same idea, multiplying by an inverse to undo a product, reappears below in the proof that a unit is not a zero divisor. Judson (2026, Propositions 3.2.10 and 3.2.11) proves the uniqueness of the identity and of inverses for groups, where the arguments are the same. The inverse of a unit $a$ is written $a^{-1}$, and $a^{-1}$ is itself a unit with inverse $a$, since the defining equations are symmetric in $a$ and $b$.

### Examples of units

- **Integers.** The units of $\mathbb{Z}$ are $1$ and $-1$: if $ab = 1$ in $\mathbb{Z}$, then $\lvert a \rvert \lvert b \rvert = 1$ with $\lvert a \rvert, \lvert b \rvert$ positive integers, so $\lvert a \rvert = 1$.
- **Number fields.** In $\mathbb{Q}$, $\mathbb{R}$ and $\mathbb{C}$ every nonzero element is a unit.
- **Integers modulo $n$.** The units of $\mathbb{Z}_n$ are the classes $[a]$ with $\gcd(a, n) = 1$, by the theorem in [[units-and-zero-divisors-in-zn]]; $\mathbb{Z}_{21}$ has twelve.
- **Matrices.** By linear algebra, a matrix in $M_2(\mathbb{R})$ is a unit (an invertible matrix) exactly when its determinant $ad - bc$ is nonzero, and then its inverse is $\frac{1}{ad - bc}\begin{pmatrix} d & -b \\ -c & a \end{pmatrix}$. For example $C = \begin{pmatrix} 3 & 1 \\ 4 & 2 \end{pmatrix}$ has determinant 2 and inverse $\begin{pmatrix} 1 & -1/2 \\ -2 & 3/2 \end{pmatrix}$; the script confirms that both products are $I$.
- **Functions.** A function $f$ in $F(\mathbb{R})$ is a unit exactly when $f(x) \neq 0$ for every $x$. If so, the function $g(x) = 1/f(x)$ satisfies $fg = 1 = gf$, the constant function 1; and if $f(c) = 0$ for some $c$, then $(fg)(c) = 0 \neq 1$ for every $g$. So $x^2 + 1$ is a unit, with inverse $1/(x^2 + 1)$, while $x$ is not. The inverse in the ring is the reciprocal, not the inverse function: for $h(x) = 2x + 1$, the ring inverse takes the value $1/7$ at $x = 3$, while the inverse function $(x - 1)/2$ takes the value 1 there.

### The units of the Gaussian integers

In $\mathbb{C}$, every nonzero Gaussian integer has an inverse, but usually not one in $\mathbb{Z}[i]$: $1/(2 + i) = (2 - i)/5 = 0.4 - 0.2i$. A size function finds the units exactly.

**Definition.** The **norm** of a Gaussian integer $z = a + bi$ is $N(z) = a^2 + b^2$, the square of its distance from 0 in the plane.

**Lemma.** For all Gaussian integers $z$ and $w$, $N(zw) = N(z)N(w)$.

*Proof.* Let $z = a + bi$ and $w = c + di$, so that $zw = (ac - bd) + (ad + bc)i$. Expanding,

$$(ac - bd)^2 + (ad + bc)^2 = a^2c^2 - 2abcd + b^2d^2 + a^2d^2 + 2abcd + b^2c^2 = (a^2 + b^2)(c^2 + d^2). \qquad \blacksquare$$

**Proposition.** The units of $\mathbb{Z}[i]$ are $1$, $-1$, $i$ and $-i$.

*Proof.* Each of the four is a unit: $1 \cdot 1 = 1$, $(-1)(-1) = 1$ and $i(-i) = -i^2 = 1$. Conversely, suppose $zw = 1$ in $\mathbb{Z}[i]$. By the lemma, $N(z)N(w) = N(1) = 1$. Norms of Gaussian integers are nonnegative integers, so $N(z) = 1$, that is, $a^2 + b^2 = 1$ with $a$ and $b$ integers. The only solutions are $(a, b) = (\pm 1, 0)$ and $(0, \pm 1)$, which give $z = \pm 1$ and $z = \pm i$. $\blacksquare$

This is the argument of Judson (2026, Example 16.2.1). The script confirms it by searching all products of Gaussian integers with parts between $-20$ and $20$. The norm also shows at a glance that $2 + i$ is not a unit: its norm is 5, and no Gaussian integer has norm $1/5$.

{{figure: gaussian-units.svg | The Gaussian integers with real and imaginary parts from -3 to 3, as points of the plane. The four units 1, i, -1 and -i (blue) are the only ones on the circle of norm 1. The product of 2 + i (norm 5, green) and 1 - i (norm 2, yellow) is 3 - i, which lies on the circle of norm 10 (orange): norms multiply, so an element with norm greater than 1 cannot multiply to 1.}}

### Products of units

**Proposition.** Let $R$ be a ring with identity. If $a$ and $b$ are units, then $ab$ is a unit, and

$$(ab)^{-1} = b^{-1}a^{-1}.$$

*Proof.* By associativity,

$$(ab)(b^{-1}a^{-1}) = a(bb^{-1})a^{-1} = a \, 1 \, a^{-1} = aa^{-1} = 1,$$

and similarly $(b^{-1}a^{-1})(ab) = b^{-1}(a^{-1}a)b = b^{-1}b = 1$. $\blacksquare$

The order of the factors is reversed, as with undoing two actions: to undo putting on socks and then shoes, take off the shoes first. In a commutative ring the order does not matter; among matrices, where $a^{-1}$ and $b^{-1}$ need not commute, it does. The same statement for groups is Judson's Proposition 3.2.12.

The proposition, together with the facts that $1$ is a unit and that the inverse of a unit is a unit, says that the units of $R$ form a closed system under multiplication. This set is the **group of units** of $R$, written $R^\times$:

$$\mathbb{Z}^\times = \{1, -1\}, \qquad \mathbb{Z}[i]^\times = \{1, -1, i, -i\}, \qquad \mathbb{Q}^\times = \mathbb{Q} \setminus \{0\},$$

and $\mathbb{Z}_{21}^\times$ is the set of twelve units listed in [[units-and-zero-divisors-in-zn]], also written $U(21)$. Groups are defined in [[definition-of-a-group]], and $R^\times$ is one of the main sources of examples.

## Zero divisors

**Definition.** A nonzero element $a$ of a ring $R$ is a **zero divisor** if there is a nonzero element $c$ of $R$ with $ac = 0$ or $ca = 0$.

In a commutative ring the two conditions coincide. In $\mathbb{Z}_{21}$, $14 \cdot 3 = 0$, so 14 and 3 are zero divisors. In $M_2(\mathbb{R})$,

$$D = \begin{pmatrix} 1 & 2 \\ 2 & 4 \end{pmatrix}, \quad E = \begin{pmatrix} 2 & -2 \\ -1 & 1 \end{pmatrix}, \quad DE = \begin{pmatrix} 0 & 0 \\ 0 & 0 \end{pmatrix},$$

so $D$ and $E$ are zero divisors. Both have determinant 0. Every nonzero matrix with determinant 0 is a zero divisor: by linear algebra it sends some nonzero column vector $v$ to zero, and then it sends to zero the nonzero matrix whose two columns are both $v$. No matrix with nonzero determinant is a zero divisor, by the next proposition.

**Proposition.** In a ring with identity, a unit is not a zero divisor.

*Proof.* Let $a$ be a unit. If $ac = 0$, then $c = 1c = (a^{-1}a)c = a^{-1}(ac) = a^{-1}0 = 0$. If $ca = 0$, then $c = c1 = c(aa^{-1}) = (ca)a^{-1} = 0a^{-1} = 0$. Either way $c = 0$, so no nonzero $c$ has $ac = 0$ or $ca = 0$. $\blacksquare$

### Functions

The ring of functions $F(\mathbb{R})$ has many zero divisors. Let

$$f(x) = \lvert x \rvert + x, \qquad g(x) = \lvert x \rvert - x.$$

For $x \ge 0$, $g(x) = 0$, and for $x < 0$, $f(x) = 0$, so the product $fg$ is the zero function, although neither $f$ nor $g$ is: $f(3) = 6$ and $g(-3) = 6$.

{{figure: function-zero-divisors.svg | Two nonzero functions whose product is the zero function. f(x) = |x| + x is zero to the left of 0 and g(x) = |x| - x is zero to the right of 0, so at every x one of the factors is 0, and the pointwise product (right) is identically 0. Both functions are continuous, so they are zero divisors in the ring of continuous functions too.}}

The example generalizes. If $f$ is not the zero function but $f(c) = 0$ for some $c$, let $g$ be the function that equals 1 at $c$ and 0 everywhere else. Then $fg$ is the zero function: at $c$ the factor $f(c)$ is 0, and elsewhere the factor $g(x)$ is 0. So every nonzero function with a zero is a zero divisor, and every function without a zero is a unit. In $F(\mathbb{R})$, as in $\mathbb{Z}_n$, every nonzero element is a unit or a zero divisor.

That dichotomy is not a law of rings. In $\mathbb{Z}$, the integer 2 is neither a unit nor a zero divisor. In the ring of continuous functions, the function $x$ has a zero at 0 and so is not a unit there either; but it is not a zero divisor, because if $xg(x) = 0$ for every $x$ with $g$ continuous, then $g(x) = 0$ for every $x \neq 0$, and continuity forces $g(0) = 0$ too. The partner $g$ that worked in $F(\mathbb{R})$ is not continuous, and no continuous partner exists.

Rings without zero divisors, where products of nonzero elements are nonzero as they are in $\mathbb{Z}$, are the subject of [[integral-domains-and-fields]].

## Where it leads

- Commutative rings with identity and without zero divisors are [[integral-domains-and-fields|integral domains]], and the ones in which every nonzero element is a unit are fields.
- The group of units $R^\times$ is a first example of a [[definition-of-a-group|group]]; for $R = \mathbb{Z}_n$ its size is Euler's $\varphi(n)$, and it supplies the exponents in the [[rsa-cryptosystem|RSA cryptosystem]].
- The norm argument for $\mathbb{Z}[i]$ is used again in [[integral-domains-and-fields]] for the finite rings $\mathbb{Z}_n[i]$.
- The rules proved here are used without comment from now on, in polynomial rings ([[polynomial-rings]]) and in quotient rings ([[quotient-rings]]).

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §3.2. Brooks/Cole, Cengage Learning. The course text: the equation $a + x = 0_R$ has a unique solution (Theorem 3.3); additive cancellation (Theorem 3.4); $a \cdot 0_R = 0_R$ and the rules of signs (Theorem 3.5); multiples and powers; the definitions of unit and zero divisor in a ring.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. Proposition 16.1.8 ($a0 = 0a = 0$, $a(-b) = (-a)b = -ab$, $(-a)(-b) = ab$); Example 16.2.1 (the units of the Gaussian integers are $\pm 1$ and $\pm i$, by the norm argument); §3.2 (the group of units $U(n)$; Propositions 3.2.10 to 3.2.12, uniqueness of the identity and of inverses and $(ab)^{-1} = b^{-1}a^{-1}$ in a group).
