---
title: Groups: Definition and First Examples
summary: The definition of a group, a set with one associative operation, an identity and inverses, and the first catalog of examples. Every ring is a group under addition, and the units of a ring with identity form a group under multiplication, which gives the integers modulo n, the units U(n), the Gaussian units and the invertible matrices; the bijections of a set form a group under composition, which gives permutations and symmetries; roots of unity, a group built from a new operation on the reals, Cayley tables, direct products, the order of an element, and systems that fail to be groups.
tags: abstract algebra, groups, group axioms, abelian groups, groups of units, permutations, symmetry, Cayley tables, direct products, proofs
parent: groups
---

A group is a set with an operation that is closed and associative, with a two-sided identity and two-sided inverses; the identity and each inverse are unique. Every ring is an abelian group under addition. The units of a ring with identity form a group under multiplication, such as $U(n)$ of order $\varphi(n)$ and $GL_2(\mathbb{R})$, and the nonzero classes of $\mathbb{Z}_n$ form a group exactly when $n$ is prime. The bijections of a nonempty set form the group $\mathrm{Sym}(X)$, and every symmetry group lies inside one. The roots of unity, the velocity rule $x * y = (x + y)/(1 + xy)$ on $(-1, 1)$ and direct products are groups too. The article defines Cayley tables and the order of an element, and shows which axiom fails in five non-groups.

Three operations met earlier in the course can always be undone. Adding 5 to an integer is undone by adding $-5$. Multiplying by 2 in the [[units-and-zero-divisors-in-zn|units of $\mathbb{Z}_9$]] is undone by multiplying by 5, because $2 \cdot 5 = 10 = 1$ in $\mathbb{Z}_9$. Turning a square card through a quarter turn is undone by turning it a quarter turn back. Each case has the same four ingredients:

- a set: the integers, the units modulo 9, the motions of a card;
- a way of combining two of its elements into a third;
- a "do nothing" element: 0, 1, the motion that leaves the card alone;
- for every element, another that cancels it.

This article defines the systems with these ingredients, and the unit proves what holds in all of them, whatever their elements are.

The ring axioms described a set with two operations tied together by the distributive laws. Most of the examples above have only one operation worth speaking of, and the motions of a card have no addition at all. A **group** is the structure that remains when one operation is kept and required to be undoable. The definition is short, and its examples are far more varied than those of rings. Besides the additive and multiplicative groups found inside rings, every collection of reversible transformations that is closed under composition is a group. That brings in the symmetries of geometric figures, the permutations of a finite set, and the moves of a Rubik's cube.

First we state the definition and its notations. Then we find groups in rings and in the bijections of a set. Next we check the axioms for a new operation and look at systems that fail them. Finally we meet Cayley tables, direct products and the order of an element.

This is the first article of [[groups|Groups]]. It is the home of the definition of a group, of permutations and of the order of an element; later articles build on it. It covers the definition and examples of §7.1 of the course text (Hungerford, 2014), with Judson (2026, §§3.1 and 3.2) as a free companion. The dihedral, Rubik's cube and symmetric groups that §7.1 introduces each have an article of their own.

## The definition

An **operation** on a set $G$ is a rule that assigns to each ordered pair $(a, b)$ of elements of $G$ exactly one result, written here $a * b$. The order matters: $a * b$ and $b * a$ may differ.

**Definition.** A **group** is a set $G$ with an operation $*$ that satisfies the following axioms.

1. **Closure.** If $a$ and $b$ are in $G$, then $a * b$ is in $G$.
2. **Associativity.** $(a * b) * c = a * (b * c)$ for all $a$, $b$, $c$ in $G$.
3. **Identity.** There is an element $e$ in $G$ with $a * e = a = e * a$ for every $a$ in $G$.
4. **Inverses.** For each $a$ in $G$ there is an element $d$ in $G$ with $a * d = e = d * a$.

The element $e$ is the **identity** of $G$, and an element $d$ as in axiom 4 is an **inverse** of $a$. A group is **abelian** if in addition $a * b = b * a$ for all $a$ and $b$ in $G$, and **nonabelian** otherwise. The word honors the Norwegian mathematician Niels Henrik Abel (1802 to 1829).
Several features of the definition deserve comment.

- Closure is listed as an axiom, as in the course text, so that the axioms can be checked one at a time on a candidate set. Many books build it into the word "operation", which by definition has its results in $G$.
- Commutativity is not required. The most important groups in this unit are nonabelian, and the definition was written to include them.
- Axioms 3 and 4 ask for two-sided identities and inverses. In a nonabelian group $a * e = a$ does not by itself give $e * a = a$, so both equations are stated.
- Axiom 3 makes a group nonempty, since it contains $e$.

A group has only one identity. The idea is to combine two candidate identities with each other: each must leave the other unchanged. Suppose $e$ and $e'$ both satisfy axiom 3. Then $e = e * e'$ because $e'$ is an identity, and $e * e' = e'$ because $e$ is an identity, so $e = e'$.

Each element also has only one inverse. The argument is the one used for [[basic-properties-of-rings|units in a ring]], and it needs associativity. Suppose $d$ and $d'$ are both inverses of $a$. Then

$$d = d * e = d * (a * d') = (d * a) * d' = e * d' = d'.$$

[[basic-properties-of-groups]] states this as a theorem, with the other first consequences of the axioms. So it is safe to speak of *the* identity and *the* inverse of $a$, written $a^{-1}$.

The number of elements of a finite group $G$ is its **order**, written $\lvert G \rvert$. A group with infinitely many elements has infinite order.

### Notation

Writing $a * b$ every time is clumsy, and two shorter notations are standard.

| | Multiplicative notation | Additive notation |
|---|---|---|
| operation | $ab$ or $a \cdot b$ | $a + b$ |
| identity | $e$ or $1$ | $0$ |
| inverse of $a$ | $a^{-1}$ | $-a$ |
| $a$ combined with itself $n$ times | $a^n$ | $na$ |
| used for | any group | abelian groups only |

Multiplicative notation is the default for an abstract group, even when the operation is composition of functions or something else that is not multiplication of numbers. Additive notation is reserved for abelian groups, so a plus sign signals commutativity. In the groups that come from rings, the notation is the ring's own. A group of numbers under addition is written additively, and a group of units under multiplication is written multiplicatively.

## Groups inside rings

Where do groups come from? The first source is the rings already studied, because the first ring axioms were exactly axioms about addition, and they are the group axioms.

**Proposition.** Every ring $R$ is an abelian group under its addition, with identity $0_R$ and with $-a$ as the inverse of $a$.

The idea: the ring axioms already contain the group axioms for addition, stated on one side only, and commutativity of addition supplies the other side.

*Proof.* The [[definition-of-a-ring|ring axioms]] for addition say that $R$ is closed under addition, that addition is associative and commutative, that $a + 0_R = a$ for every $a$, and that every $a$ has an element $x$ with $a + x = 0_R$. Commutativity gives $0_R + a = a$ and $x + a = 0_R$ as well, so these are axioms 1 to 4 for the operation $+$, together with commutativity. $\blacksquare$

So $\mathbb{Z}$, $\mathbb{Q}$, $\mathbb{R}$, $\mathbb{C}$, the [[definition-of-a-ring|Gaussian integers]] $\mathbb{Z}[i]$, every polynomial ring and every ring of matrices is an abelian group under addition. So is $\mathbb{Z}_n$ for every $n$. The group $\mathbb{Z}_n$ under addition is the arithmetic of a clock with $n$ hours: in $\mathbb{Z}_8$, $5 + 6 = 3$ and the inverse of 3 is 5. When a ring is called a group with no operation named, the operation is addition.

Multiplication is different. A ring with identity in which $0_R \neq 1_R$ is never a group under multiplication. The reason is that $0_R \cdot x = 0_R$ for every $x$ ([[basic-properties-of-rings]]), so $0_R$ has no inverse. The one exception is the zero ring $\{0\}$, which is a group of order 1 under either operation. Removing zero is not always enough: the nonzero elements of $\mathbb{Z}_{12}$ are not closed under multiplication, since $3 \cdot 4 = 0$. What works is to keep exactly the invertible elements.

**Proposition.** Let $R$ be a ring with identity. Its units form a group $R^\times$ under multiplication, with identity $1_R$. If $R$ is commutative, $R^\times$ is abelian.

The idea: a product of units is a unit, so the units are closed, and the axioms other than closure are inherited from $R$. For $\mathbb{Z}_n$ this was shown in [[units-and-zero-divisors-in-zn|the group of units]]; the proof here works in any ring with identity.

*Proof.* The product of two units $a$ and $b$ is a unit with inverse $b^{-1}a^{-1}$ ([[basic-properties-of-rings]]), so $R^\times$ is closed under multiplication. Multiplication in $R$ is associative, so it is associative on the subset $R^\times$. The identity $1_R$ is a unit, being its own inverse, and $a \cdot 1_R = a = 1_R \cdot a$. If $a$ is a unit, its inverse $a^{-1}$ is a unit too: the equations $a^{-1}a = 1_R = aa^{-1}$ show that $a$ is an inverse of $a^{-1}$. So axiom 4 holds inside $R^\times$. Commutativity of $R^\times$ follows from commutativity of $R$. $\blacksquare$

The groups of units of the rings met so far:

| Ring | Group of units | Order |
|---|---|---|
| $\mathbb{Z}$ | $\{1, -1\}$ | 2 |
| $\mathbb{Z}[i]$ | $\{1, i, -1, -i\}$ | 4 |
| $\mathbb{Q}$, $\mathbb{R}$, $\mathbb{C}$ | the nonzero elements, $\mathbb{Q}^\times$, $\mathbb{R}^\times$, $\mathbb{C}^\times$ | infinite |
| a field $F$ | $F^\times = F \setminus \{0\}$ | $\lvert F \rvert - 1$ when $F$ is finite |
| $\mathbb{Z}_n$ | $U(n)$, the classes $[a]$ with $\gcd(a, n) = 1$ | $\varphi(n)$ |
| $M_2(\mathbb{R})$ | $GL_2(\mathbb{R})$, the matrices with nonzero determinant | infinite |

The units of $\mathbb{Z}[i]$ were found from the norm in [[basic-properties-of-rings]]. Their multiplication is the multiplication of the powers of $i$: $i^2 = -1$, $i^3 = -i$, $i^4 = 1$. The units of $\mathbb{Z}_n$ are the classes relatively prime to $n$ ([[units-and-zero-divisors-in-zn]]), and their number is Euler's $\varphi(n)$. The notation $U(n)$ follows Judson (2026, §3.2); the course text writes $U_n$, and $\mathbb{Z}_n^\times$ is also common.

**Example (the nonzero classes of $\mathbb{Z}_n$).** For $n \ge 2$, the nonzero elements of $\mathbb{Z}_n$ form a group under multiplication exactly when $n$ is prime. So $\mathbb{Z}_{12}$ is not a special case: every composite $n$ fails. (For $n = 1$ there are no nonzero classes, and the empty set is not a group, since a group contains an identity.) The proof has two steps.

- *The nonzero elements form a group exactly when every one of them is a unit.* If every nonzero element is a unit, the nonzero elements are the group $U(n)$. Conversely, suppose they form a group under multiplication, with identity $e$. The class 1 is nonzero because $n \ge 2$. Then $e \cdot 1 = 1$ because $e$ is the identity of the group, and $e \cdot 1 = e$ in the ring $\mathbb{Z}_n$, so $e = 1$. Each nonzero $a$ then has an inverse $d$ in the group with $ad = 1$, so $a$ is a unit.
- *Every nonzero element is a unit exactly when $n$ is prime.* A class $[a]$ is a unit exactly when $\gcd(a, n) = 1$ ([[units-and-zero-divisors-in-zn]]). If $n$ is prime and $1 \le a \le n - 1$, then $\gcd(a, n)$ is a positive divisor of $n$, so it is 1 or $n$. It is not $n$, because $n$ does not divide $a$. So every nonzero class is a unit. If $n$ is not prime, then $n = ab$ with $1 < a < n$, and $\gcd(a, n) = a > 1$. So the nonzero class $[a]$ is not a unit.

The **general linear group** $GL_2(\mathbb{R})$ is the group of units of the ring of $2 \times 2$ real matrices. A matrix $A$ is invertible exactly when its determinant $\det A$ is nonzero, and then

$$\begin{pmatrix} a & b \\ c & d \end{pmatrix}^{-1} = \frac{1}{ad - bc} \begin{pmatrix} d & -b \\ -c & a \end{pmatrix}.$$

Both directions are short. Write $A^* = \begin{pmatrix} d & -b \\ -c & a \end{pmatrix}$. Multiplying out,

$$A A^* = \begin{pmatrix} ad - bc & -ab + ba \\ cd - dc & -cb + da \end{pmatrix} = (\det A)\, I, \qquad A^* A = \begin{pmatrix} da - bc & db - bd \\ -ca + ac & -cb + ad \end{pmatrix} = (\det A)\, I.$$

If $\det A \neq 0$, dividing by $\det A$ shows that the matrix in the formula above is an inverse of $A$ on both sides. If $\det A = 0$, then $A$ has no inverse, not even on one side. In that case $A A^* = A^* A$ is the zero matrix. If $BA = I$ for some $B$, then $A^* = (BA)A^* = B(AA^*) = 0$, so $a = b = c = d = 0$ and $A = 0$; but then $BA = 0 \neq I$. If $AB = I$ for some $B$, then $A^* = A^*(AB) = (A^*A)B = 0$, so again $A = 0$, and $AB = 0 \neq I$. The argument does not use the rule $\det(XY) = \det X \det Y$.

The group $GL_2(\mathbb{R})$ is nonabelian, and in a strong sense: [[subgroups-and-cyclic-groups]] proves that the only matrices in $GL_2(\mathbb{R})$ that commute with every other are the nonzero scalar multiples of the identity matrix.

### A small group of units: $U(9)$

The integers from 1 to 8 that are relatively prime to 9 are 1, 2, 4, 5, 7 and 8, so $U(9)$ has order $\varphi(9) = 6$. Its multiplication, reduced modulo 9, is recorded in a table whose entry in row $a$ and column $b$ is $ab$:

| $\cdot$ | 1 | 2 | 4 | 5 | 7 | 8 |
|---|---|---|---|---|---|---|
| **1** | 1 | 2 | 4 | 5 | 7 | 8 |
| **2** | 2 | 4 | 8 | 1 | 5 | 7 |
| **4** | 4 | 8 | 7 | 2 | 1 | 5 |
| **5** | 5 | 1 | 2 | 7 | 8 | 4 |
| **7** | 7 | 5 | 1 | 8 | 4 | 2 |
| **8** | 8 | 7 | 5 | 4 | 2 | 1 |

The identity is 1, whose row and column repeat the headings. Each row contains 1 exactly once, and its position locates the inverses: $2^{-1} = 5$, $4^{-1} = 7$, and 1 and 8 are their own inverses ($8 = -1$ and $(-1)^2 = 1$). The table is symmetric about its main diagonal, as it must be for an abelian group. One more pattern stands out. The powers of 2 are

$$2^1 = 2, \quad 2^2 = 4, \quad 2^3 = 8, \quad 2^4 = 16 = 7, \quad 2^5 = 14 = 5, \quad 2^6 = 10 = 1,$$

so every element of $U(9)$ is a power of 2. Groups with this property are called cyclic, and they are the subject of [[subgroups-and-cyclic-groups]].

Every group so far has been built from numbers. The quarter turn of the card is not a number at all, and needs a second source of groups.

## Groups of transformations

The second great source of groups is composition of functions. If $f$ and $g$ are functions from a set $X$ to itself, their composite $f \circ g$ is the function $x \mapsto f(g(x))$: first $g$, then $f$. Composition is always associative, because both $(f \circ g) \circ h$ and $f \circ (g \circ h)$ send $x$ to $f(g(h(x)))$. The identity function $\iota(x) = x$ satisfies $f \circ \iota = f = \iota \circ f$. What can fail is axiom 4. A function has an inverse under composition exactly when it is a bijection (one-to-one and onto), and then its inverse is the inverse function, which undoes it. The proposition below shows that a bijection has an inverse. Conversely, suppose $f \circ g = \iota = g \circ f$. Then $f$ is onto, since $f(g(z)) = z$ for every $z$. It is one-to-one, since $f(x) = f(y)$ gives $x = g(f(x)) = g(f(y)) = y$.

**Proposition.** Let $X$ be a nonempty set. The bijections from $X$ to itself form a group $\mathrm{Sym}(X)$ under composition, with the identity function as identity and the inverse function as inverse.

The idea: one-to-one and onto both survive composition, and the inverse function of a bijection is again a bijection. The other axioms hold for all functions.

*Proof.* Closure: let $f$ and $g$ be bijections of $X$. If $f(g(x)) = f(g(y))$, then $g(x) = g(y)$ because $f$ is one-to-one, and then $x = y$ because $g$ is one-to-one; so $f \circ g$ is one-to-one. Given $z$ in $X$, there is $y$ with $f(y) = z$ because $f$ is onto, and $x$ with $g(x) = y$ because $g$ is onto; then $(f \circ g)(x) = z$, so $f \circ g$ is onto. Associativity and the identity were checked above, and $\iota$ is a bijection. Inverses: a bijection $f$ has an inverse function $f^{-1}$, defined by $f^{-1}(z) =$ the unique $x$ with $f(x) = z$. It satisfies $f \circ f^{-1} = \iota = f^{-1} \circ f$: by definition $f(f^{-1}(z)) = z$, and $f^{-1}(f(x))$ is the unique element that $f$ sends to $f(x)$, which is $x$. It is itself a bijection because $f$ is an inverse for it, by the converse shown before the proposition. $\blacksquare$

A bijection of $X$ to itself is called a **permutation** of $X$, and $\mathrm{Sym}(X)$ is the **symmetric group** on $X$. When $X = \{1, 2, \ldots, n\}$ it is written $S_n$. It has $n!$ elements and is nonabelian once $n \ge 3$, as [[symmetric-groups]] proves. That article also introduces the cycle notation that makes calculation in $S_n$ practical.

**Example (one-to-one is not enough).** The one-to-one functions from the positive integers to themselves do not form a group under composition. They are closed under composition and contain the identity function, but axiom 4 fails. The function $f(x) = x + 1$ is one-to-one. The function $g$ that sends 1 to 1 and every $x \ge 2$ to $x - 1$ satisfies $g(x + 1) = x$ for every $x$, so the composite "$f$, then $g$" is the identity. In the other order 1 goes to 1 and then to 2, so "$g$, then $f$" is not the identity. Axiom 4 asks for an inverse on both sides, and $f$ has none: if $f \circ h$ were the identity, then $f(h(1)) = 1$, but nothing is sent to 1 by $f$. This is why the proposition needs bijections, and why axioms 3 and 4 state both equations.

Inside a symmetric group, any collection of permutations that contains the identity and is closed under composition and inverses is a group in its own right, with associativity inherited. This is how symmetry enters algebra. A **symmetry** of a figure in the plane is a distance-preserving map of the plane onto itself that carries the figure onto itself. A symmetry is a permutation of the plane: it is onto by definition, and one-to-one because two different points are at a positive distance, which their images keep. The identity map is a symmetry. The composite of two symmetries preserves distances and carries the figure onto itself, because each of the two maps does. The inverse $f^{-1}$ of a symmetry $f$ preserves distances, since the distance between $f^{-1}(p)$ and $f^{-1}(q)$ equals the distance between their images $p$ and $q$ under $f$. It carries the figure onto itself, since $f$ does. So the symmetries of any figure contain the identity and are closed under composition and inverses, and they form a group.

- For a regular polygon with $n$ sides this is the dihedral group $D_n$ of order $2n$, studied in [[dihedral-groups]]. The four rotations of the square card in the opening paragraph are half of $D_4$.
- For a solid cube cut into movable layers, the reachable rearrangements of its stickers form the [[rubiks-cube-group|Rubik's cube group]].

In these groups the product $fg$ is a composite. Since $f \circ g$ and $g \circ f$ are usually different motions, the groups are nonabelian.

### Rotations as numbers: roots of unity

Rotations of the plane about the origin can also be multiplied as complex numbers. Let $n \ge 1$ and $\omega = e^{2\pi i/n} = \cos(2\pi/n) + i \sin(2\pi/n)$. Multiplying a complex number by $\omega$ rotates it about 0 through the angle $2\pi/n$. The **$n$th roots of unity** are the $n$ numbers

$$\mu_n = \{1, \omega, \omega^2, \ldots, \omega^{n-1}\},$$

the solutions of $z^n = 1$, which sit at the vertices of a regular $n$-gon on the unit circle. Each is a solution, since $(\omega^k)^n = (\omega^n)^k = 1$. They are $n$ different numbers, at the angles $2\pi k/n$ for $0 \le k < n$. There are no other solutions, because the polynomial $z^n - 1$ has at most $n$ roots in the field $\mathbb{C}$ ([[irreducible-polynomials]]). Under multiplication they form an abelian group of order $n$. By the rule for multiplying powers, $\omega^a \omega^b = \omega^{a + b}$, and since $\omega^n = 1$ the exponent can be reduced modulo $n$. So $\mu_n$ is closed and the identity is $\omega^0 = 1$. The inverse of $\omega^a$ is $\omega^{n - a}$, since $\omega^a \omega^{n - a} = \omega^n = 1$. It is also the complex conjugate of $\omega^a$, because $z \bar z = \lvert z \rvert^2$ and $\lvert \omega^a \rvert = 1$. Associativity is inherited from $\mathbb{C}$. For $n = 8$, $\omega = (1 + i)/\sqrt 2$, and the inverse of $\omega^3$ is $\omega^5$. The exponents add exactly as the elements of $\mathbb{Z}_8$ do, an observation made precise by the isomorphisms of [[group-homomorphisms]].

## Checking the axioms for a new operation

What does it take to show that a new operation makes a group? The axioms are checked one at a time, and closure is the one most often forgotten. Let $G = (-1, 1)$ be the open interval of real numbers strictly between $-1$ and $1$, and define

$$x * y = \frac{x + y}{1 + xy}.$$

This is the rule for adding velocities in special relativity, with speeds measured as fractions of the speed of light. Two speeds below light speed combine to a speed below light speed. For example $\tfrac12 * \tfrac13 = \tfrac{5/6}{7/6} = \tfrac57$ and $\tfrac12 * \tfrac12 = \tfrac45$.

The plan: closure is the hard axiom, settled by writing $1 - (x * y)^2$ as a product of positive factors, and the others are direct computations. The key identity is

$$1 - (x * y)^2 = \frac{(1 + xy)^2 - (x + y)^2}{(1 + xy)^2} = \frac{(1 - x^2)(1 - y^2)}{(1 + xy)^2},$$

which follows by expanding both numerators: each equals $1 + x^2y^2 - x^2 - y^2$.

- **Closure.** If $x, y \in G$, then $\lvert xy \rvert < 1$, so $1 + xy > 0$ and the fraction is defined. Both factors $1 - x^2$ and $1 - y^2$ are positive. So the key identity gives $1 - (x * y)^2 > 0$, that is, $\lvert x * y \rvert < 1$. (For $\tfrac12$ and $\tfrac13$: $1 - \tfrac{25}{49} = \tfrac{24}{49}$, and $\tfrac34 \cdot \tfrac89 \big/ \tfrac{49}{36} = \tfrac{24}{49}$.) On the closed interval $[-1, 1]$ the formula breaks down: $1 * (-1)$ has denominator 0.
- **Associativity.** Multiplying numerator and denominator by $1 + xy$, $(x * y) * z = \dfrac{(x + y) + z(1 + xy)}{(1 + xy) + (x + y)z} = \dfrac{x + y + z + xyz}{1 + xy + xz + yz}$. On the other side, multiplying numerator and denominator by $1 + yz$, $x * (y * z) = \dfrac{x(1 + yz) + (y + z)}{(1 + yz) + x(y + z)} = \dfrac{x + y + z + xyz}{1 + xy + xz + yz}$, the same expression.
- **Commutativity.** $x * y = y * x$, because $x + y = y + x$ and $xy = yx$.
- **Identity.** $0 * x = x/1 = x$ and $x * 0 = x$, so $0$ is the identity.
- **Inverses.** $x * (-x) = 0/(1 - x^2) = 0 = (-x) * x$, and $-x \in G$; so the inverse of $x$ is $-x$. The inverse of $\tfrac12$ is $-\tfrac12$.

So $(G, *)$ is an abelian group. The script for this article also checks associativity on a grid of rational triples. The formula is the addition rule for the hyperbolic tangent, $\tanh(a + b) = (\tanh a + \tanh b)/(1 + \tanh a \tanh b)$. So $\tanh$ turns ordinary addition of real numbers into $*$. The group $(G, *)$ is the additive group $\mathbb{R}$ with renamed elements, a fact that [[group-homomorphisms]] expresses as an isomorphism.

**Example (light speed has no inverse).** Enlarging $G$ to include 1 breaks axiom 4. Light speed is 1 in these units, and the enlarged set is $(-1, 1]$. For every $x$ in it, $1 + x > 0$, so the formula applies and gives $1 * x = (1 + x)/(1 + x) = 1$: light speed combined with any other speed is still light speed. So $1 * x$ is never the identity 0, and 1 has no inverse. This is one reason $G$ is the open interval.

## Systems that are not groups

Each failure below shows what one axiom contributes.

- **The even integers under multiplication** are closed and associative, but there is no identity: $2e = 2$ would require $e = 1$, which is odd.
- **The integers under multiplication** have the identity 1 but no inverses except for $\pm 1$: no integer $x$ satisfies $2x = 1$. The group of units $\{1, -1\}$ is what survives.
- **The positive integers under exponentiation**, $a * b = a^b$, are closed but not associative: $2^{(3^2)} = 2^9 = 512$, while $(2^3)^2 = 8^2 = 64$.
- **The nonzero elements of $\mathbb{Z}_{12}$ under multiplication** are not closed, since $3 \cdot 4 = 0$, as noted above.
- **The integers under $a * b = \max(a, b)$** form an associative and commutative system. But no integer $e$ satisfies $\max(a, e) = a$ for every integer $a$, since $a = e - 1$ fails.

A tempting misreading is that associativity can be taken for granted, since every familiar operation has it. Exponentiation shows it cannot, and the interval above needed a computation to establish it.

## Cayley tables

With the axioms settled, how can a whole finite group be seen at once? For a finite group the whole operation can be written as a table, called the **Cayley table** or operation table, after Arthur Cayley (Judson, 2026, §3.2). The table of $U(9)$ above is an example. Two features hold in every Cayley table.

- The row and column of the identity repeat the headings.
- Every element appears exactly once in each row and once in each column. The reason is that the equation $ax = b$ has exactly one solution $x = a^{-1}b$ in a group, a consequence of the cancellation laws proved in [[basic-properties-of-groups]].

A table with the second property is called a Latin square.

The arrangement of a table depends on the order in which the elements are listed, and a good order can reveal structure. Listing $U(9)$ as the powers $1, 2, 4, 8, 7, 5$ of 2 makes each row a shift of the one above. That is exactly the pattern of the addition table of $\mathbb{Z}_6$.

{{figure: cayley-tables.svg | Cayley tables of U(9) under multiplication modulo 9 and of Z_6 under addition, one color per element. Notice that every row and every column contains each element once. Listed in increasing order (left), U(9) shows no obvious pattern. Listed as the powers 1, 2, 4, 8, 7, 5 of 2 (middle), its table has the same diagonal stripes as the addition table of Z_6 (right), because multiplying powers of 2 adds their exponents modulo 6.}}

Two groups whose tables match after the elements are renamed are **isomorphic**: they are the same group with different names for its elements. $U(9)$ and $\mathbb{Z}_6$ are isomorphic, through the renaming $2^k \leftrightarrow k$. Isomorphisms of groups are defined and studied in [[group-homomorphisms]]. [[cayleys-theorem|Cayley's theorem]] uses the rows of the Cayley table to show that every group is isomorphic to a group of permutations.

## Direct products

Can two groups be combined into a larger one? Working in both at once does it, as with [[subrings-and-direct-products|direct products of rings]].

**Proposition.** Let $G$ and $H$ be groups. The set $G \times H$ of ordered pairs $(g, h)$ with $g \in G$ and $h \in H$ is a group under the componentwise operation

$$(g_1, h_1)(g_2, h_2) = (g_1 g_2, \; h_1 h_2),$$

in which the first coordinates are combined by the operation of $G$ and the second by that of $H$. Its identity is $(e_G, e_H)$ and the inverse of $(g, h)$ is $(g^{-1}, h^{-1})$. If $G$ and $H$ are abelian, so is $G \times H$, and if both are finite, $\lvert G \times H \rvert = \lvert G \rvert \, \lvert H \rvert$.

The idea: the two coordinates never interact, so each axiom for pairs is that axiom for $G$ in the first coordinate and for $H$ in the second.

*Proof.* Each axiom holds coordinate by coordinate. Closure: $g_1 g_2 \in G$ and $h_1 h_2 \in H$. Associativity: both $((g_1, h_1)(g_2, h_2))(g_3, h_3)$ and $(g_1, h_1)((g_2, h_2)(g_3, h_3))$ equal $(g_1 g_2 g_3, h_1 h_2 h_3)$, because each coordinate is computed in an associative group. Identity: $(g, h)(e_G, e_H) = (g e_G, h e_H) = (g, h)$ and $(e_G, e_H)(g, h) = (e_G g, e_H h) = (g, h)$. Inverses: $(g, h)(g^{-1}, h^{-1}) = (g g^{-1}, h h^{-1}) = (e_G, e_H)$ and $(g^{-1}, h^{-1})(g, h) = (g^{-1} g, h^{-1} h) = (e_G, e_H)$. If both groups are abelian, $(g_1, h_1)(g_2, h_2) = (g_1 g_2, h_1 h_2) = (g_2 g_1, h_2 h_1) = (g_2, h_2)(g_1, h_1)$. There are $\lvert G \rvert$ choices for the first coordinate and $\lvert H \rvert$ for the second. $\blacksquare$

The two factors need not use the same notation. In $\mathbb{Z}_5 \times U(9)$ the first coordinates are added modulo 5 and the second multiplied modulo 9:

$$(3, 2)(4, 4) = (3 + 4, \; 2 \cdot 4) = (2, 8).$$

**Example (the identity of a direct product).** The identity of $\mathbb{Z}_5 \times U(9)$ is $(0, 1)$. A natural guess is $(0, 0)$, or else $(1, 1)$, and neither is right. Each coordinate takes the identity of its own group, 0 for addition modulo 5 and 1 for multiplication modulo 9. The pair $(0, 0)$ is not even an element, since 0 is not a unit modulo 9, and $(1, 1)(3, 2) = (4, 2) \neq (3, 2)$. The inverse of $(3, 2)$ is $(2, 5)$, since $3 + 2 = 0$ in $\mathbb{Z}_5$ and $2 \cdot 5 = 1$ in $U(9)$. The group is abelian of order $5 \cdot 6 = 30$.

Direct products of many copies of a small group record several independent quantities at once. The [[rubiks-cube-group|Rubik's cube group]] uses $\mathbb{Z}_3 \times \cdots \times \mathbb{Z}_3$ (eight factors) to record how far each of the eight corner pieces is twisted.

## The order of an element

An element combined with itself again and again may or may not return to the identity, and its order records the first time it does. Powers in a group are defined as for units in a ring. For an element $g$ of a group with identity $e$, set $g^0 = e$, $g^n = g g \cdots g$ ($n$ factors) for $n \ge 1$, and $g^{-n} = (g^{-1})^n$. In additive notation $g^n$ becomes the multiple $ng$.

**Definition.** The **order** of an element $g$, written $\lvert g \rvert$, is the smallest positive integer $n$ with $g^n = e$, if there is one. If no positive power of $g$ equals $e$, then $g$ has **infinite order**.

This extends the [[fermats-little-theorem|order of a unit of $\mathbb{Z}_n$]] to every group. The word "order" thus has two meanings, the size of a group and the order of an element. They are connected by the fact that the order of $g$ is the size of the set of its powers, as [[subgroups-and-cyclic-groups]] shows. Some examples:

- In $U(9)$ the powers of 2 listed above reach 1 first at the sixth power, so $\lvert 2 \rvert = 6$. Also $\lvert 4 \rvert = 3$, because $4^2 = 7$ and $4^3 = 1$, and $\lvert 8 \rvert = 2$.
- In the additive group $\mathbb{Z}_8$ the order of 2 is the least $n$ with $2n \equiv 0 \pmod 8$, which is 4. The element 3 has order 8, since $3n$ is a multiple of 8 only when $n$ is: $8 \mid 3n$ and $\gcd(8, 3) = 1$ give $8 \mid n$ ([[divisibility-and-the-euclidean-algorithm]]).
- A rotation through 45 degrees has order 8, and a reflection has order 2.
- In $\mathbb{Q}^\times$, $2$ has infinite order because $2^n > 1$ for every $n \ge 1$.
- The identity is the only element of order 1.

**Example (the velocity group has no element of finite order but 0).** In the velocity group $(G, *)$ of the interval $(-1, 1)$, every element other than the identity 0 has infinite order. The powers of $\tfrac12$ begin $\tfrac12$, $\tfrac12 * \tfrac12 = \tfrac45$ and $\tfrac45 * \tfrac12 = \tfrac{13}{14}$, and they never return to 0.

The proof is a direct computation. For $x$ and $y$ in $G$,

$$x * y - y = \frac{x + y - y(1 + xy)}{1 + xy} = \frac{x(1 - y^2)}{1 + xy},$$

and $1 - y^2 > 0$ and $1 + xy > 0$. So if $x > 0$, then $x * y > y$ for every $y$ in $G$. Let $x > 0$ and write $x^{(n)}$ for its $n$th power under $*$. Then $x^{(1)} = x > 0$ and $x^{(n + 1)} = x * x^{(n)} > x^{(n)}$, so by induction every power of $x$ is positive, and none is 0. Now let $x < 0$. The formula gives $(-u) * (-v) = -(u * v)$, so by induction the $n$th power of $x$ is the negative of the $n$th power of $-x$, which is positive. So no power of $x$ is 0.

The hyperbolic tangent gives the same result in one line. The function $\tanh$ maps $\mathbb{R}$ one-to-one onto $(-1, 1)$, so each $x$ in $G$ is $\tanh a$ for exactly one real $a$. Since $\tanh$ turns addition into $*$, the $n$th power of $x$ under $*$ is $\tanh(na)$. If $x \neq 0$ then $a \neq 0$, so $na \neq 0$ and $\tanh(na) \neq 0$ for every $n \ge 1$, just as no nonzero real number has a positive multiple equal to 0.

The basic facts about orders are proved in [[basic-properties-of-groups]]. Among them, $g^k = e$ exactly when $\lvert g \rvert$ divides $k$, and every element of a finite group has finite order. Orders already give a quick way to tell groups apart. The dihedral group $D_8$ and the additive group $\mathbb{Z}_{16}$ both have order 16, but $\mathbb{Z}_{16}$ has an element of order 16 and, as [[dihedral-groups]] shows, $D_8$ does not.

## Where groups came from

Group theory began with permutations, not with an axiom list. Joseph-Louis Lagrange used permutations of the roots of polynomial equations in a memoir of 1770 to 1771. Évariste Galois (1811 to 1832) used groups of such permutations to decide which polynomial equations can be solved by formulas in their coefficients (Judson, 2026, §3.2.2). In 1872 Felix Klein proposed that geometries be classified by the groups of transformations that preserve them, which made symmetry groups central to geometry. A clear axiomatic definition of an abstract group came only in the late nineteenth century, by which time the examples were well established. This order of events explains why the most important examples, permutations and symmetries, are groups of transformations: the axioms were chosen to describe them.

## Worked problems

These problems are from the course's assignment introducing groups. Each is solved in full from the results of this unit. Orders are found from the definition, by computing powers (or multiples, in additive notation) until the identity first appears.

**Problem 1.** List all the elements of the group $GL_2(\mathbb{Z}_2)$, and find the order of each element.

$GL_2(\mathbb{Z}_2)$ is the group of units of the ring $M_2(\mathbb{Z}_2)$ of $2 \times 2$ matrices with entries in $\mathbb{Z}_2$ ([[definition-of-a-ring]]). It is a group by the proposition on units above. The ring has $2^4 = 16$ elements, and the first step is to decide which are units.

For $A = \begin{pmatrix} a & b \\ c & d \end{pmatrix}$ put $\det A = ad - bc$ and $A^* = \begin{pmatrix} d & -b \\ -c & a \end{pmatrix}$. Multiplying out,

$$A A^* = \begin{pmatrix} ad - bc & -ab + ba \\ cd - dc & -cb + da \end{pmatrix} = (\det A)\, I, \qquad A^* A = \begin{pmatrix} da - bc & db - bd \\ -ca + ac & -cb + ad \end{pmatrix} = (\det A)\, I.$$

In $\mathbb{Z}_2$ the determinant is 0 or 1.

- If $\det A = 1$, then $A A^* = I = A^* A$, so $A$ is a unit with inverse $A^*$.
- If $\det A = 0$, then $A A^* = 0$, the zero matrix. Suppose $A$ had an inverse $B$. Then $A^* = (BA)A^* = B(AA^*) = 0$, so $a = b = c = d = 0$ and $A = 0$. But $0 \cdot B = 0 \neq I$, a contradiction. So $A$ is not a unit.

So $GL_2(\mathbb{Z}_2)$ consists of the matrices with $ad - bc = 1$. In $\mathbb{Z}_2$ this says that exactly one of the products $ad$ and $bc$ is 1. If $ad = 1$, then $a = d = 1$, and $bc = 0$ leaves $(b, c) = (0, 0)$, $(1, 0)$ or $(0, 1)$. If $bc = 1$, then $b = c = 1$, and $ad = 0$ leaves $(a, d) = (0, 0)$, $(1, 0)$ or $(0, 1)$. The group has exactly six elements:

$$I = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}, \quad A = \begin{pmatrix} 1 & 1 \\ 0 & 1 \end{pmatrix}, \quad B = \begin{pmatrix} 1 & 0 \\ 1 & 1 \end{pmatrix}, \quad C = \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix}, \quad D = \begin{pmatrix} 1 & 1 \\ 1 & 0 \end{pmatrix}, \quad E = \begin{pmatrix} 0 & 1 \\ 1 & 1 \end{pmatrix}.$$

The orders follow from the powers, computed with $1 + 1 = 0$.

| Element | Powers | Order |
|---|---|---|
| $I$ | $I$ | 1 |
| $A$ | $A^2 = \begin{pmatrix} 1 & 1 + 1 \\ 0 & 1 \end{pmatrix} = I$ | 2 |
| $B$ | $B^2 = \begin{pmatrix} 1 & 0 \\ 1 + 1 & 1 \end{pmatrix} = I$ | 2 |
| $C$ | $C^2 = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix} = I$ | 2 |
| $D$ | $D^2 = \begin{pmatrix} 1 + 1 & 1 \\ 1 & 1 \end{pmatrix} = E$, $\; D^3 = DE = \begin{pmatrix} 1 & 1 + 1 \\ 0 & 1 \end{pmatrix} = I$ | 3 |
| $E$ | $E^2 = \begin{pmatrix} 1 & 1 \\ 1 & 1 + 1 \end{pmatrix} = D$, $\; E^3 = ED = \begin{pmatrix} 1 & 0 \\ 1 + 1 & 1 \end{pmatrix} = I$ | 3 |

None of $A$, $B$, $C$ is $I$, so each has order exactly 2. Neither $D$ nor $D^2 = E$ is $I$, so $D$ has order 3. Neither $E$ nor $E^2 = D$ is $I$, so $E$ has order 3. The group has one element of order 1, three of order 2 and two of order 3. It is nonabelian: $AB = \begin{pmatrix} 1 + 1 & 1 \\ 1 & 1 \end{pmatrix} = E$, while $BA = \begin{pmatrix} 1 & 1 \\ 1 & 1 + 1 \end{pmatrix} = D$.

**Problem 2.** List all the elements of the additive group $\mathbb{Z}_{10}$ and find the order of each element.

The elements are the ten classes $0, 1, 2, \ldots, 9$. The operation is addition modulo 10 and the identity is 0, so the order of $a$ is the least $n \ge 1$ with $na = 0$ in $\mathbb{Z}_{10}$. Each row lists the multiples $a, 2a, 3a, \ldots$ up to the first 0.

| $a$ | Multiples $a, 2a, 3a, \ldots$ | Order |
|---|---|---|
| 0 | 0 | 1 |
| 1 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 0 | 10 |
| 2 | 2, 4, 6, 8, 0 | 5 |
| 3 | 3, 6, 9, 2, 5, 8, 1, 4, 7, 0 | 10 |
| 4 | 4, 8, 2, 6, 0 | 5 |
| 5 | 5, 0 | 2 |
| 6 | 6, 2, 8, 4, 0 | 5 |
| 7 | 7, 4, 1, 8, 5, 2, 9, 6, 3, 0 | 10 |
| 8 | 8, 6, 4, 2, 0 | 5 |
| 9 | 9, 8, 7, 6, 5, 4, 3, 2, 1, 0 | 10 |

So $\mathbb{Z}_{10}$ has one element of order 1, one of order 2 (the class 5), four of order 5 (the classes 2, 4, 6, 8) and four of order 10 (the classes 1, 3, 7, 9). In every row the order is $10/\gcd(a, 10)$.

**Problem 3.** List all the elements of the multiplicative group $U_{10}$ and find the order of each element.

$U_{10}$ is the course text's name for $U(10)$, the group of units of $\mathbb{Z}_{10}$. Its elements are the classes $a$ with $\gcd(a, 10) = 1$. Of $1, \ldots, 9$, the even numbers and 5 share a factor with 10, so

$$U(10) = \{1, 3, 7, 9\},$$

a group of order $\varphi(10) = 4$. The identity is 1, and the powers are reduced modulo 10.

| $a$ | Powers $a, a^2, a^3, \ldots$ | Order |
|---|---|---|
| 1 | 1 | 1 |
| 3 | 3, $\;3^2 = 9$, $\;3^3 = 27 = 7$, $\;3^4 = 3 \cdot 7 = 21 = 1$ | 4 |
| 7 | 7, $\;7^2 = 49 = 9$, $\;7^3 = 7 \cdot 9 = 63 = 3$, $\;7^4 = 7 \cdot 3 = 21 = 1$ | 4 |
| 9 | 9, $\;9^2 = 81 = 1$ | 2 |

So 1 has order 1, 9 has order 2, and 3 and 7 have order 4. Every element is a power of 3, as every element of $U(9)$ is a power of 2.

## Where it leads

- The first consequences of the axioms are proved in [[basic-properties-of-groups]]: uniqueness of inverses, cancellation, the reversed order in $(ab)^{-1} = b^{-1}a^{-1}$ and the laws of exponents.
- Symmetry groups of polygons are the [[dihedral-groups]], and the moves of a Rubik's cube form the [[rubiks-cube-group]].
- Permutation groups, with cycle notation and the parity of a permutation, are the subject of [[symmetric-groups]].
- Groups inside groups, such as the powers of a single element, are studied in [[subgroups-and-cyclic-groups]].
- When two groups have the same Cayley table up to renaming, they are isomorphic. Maps that respect the operation are the subject of [[group-homomorphisms]].

## What we have learned

A group is a set with one associative operation, an identity and inverses. Rings supply groups under addition and groups of units such as $U(n)$ and $GL_2(\mathbb{R})$. The bijections of any set form a group under composition, and symmetry groups are of this kind. A new operation, like the velocity rule, must be checked axiom by axiom. Cayley tables, direct products and orders of elements are the first tools for comparing groups.

The next article, [[dihedral-groups|Dihedral Groups]], proves that a regular polygon with $n$ sides has exactly $2n$ symmetries, and gives the rule for multiplying them, by numbering the corners with $\mathbb{Z}_n$.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §7.1. Brooks/Cole, Cengage Learning. The course text: the definition of a group, with closure listed as an axiom; abelian groups; the order of a group; permutation groups and symmetry groups as first examples; every ring is an abelian group under addition, the nonzero elements of a field and the units of a ring with identity form groups under multiplication; the groups $U_n$ and $GL(2, \mathbb{R})$; direct products of groups.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §3.1 (the integers modulo $n$ and symmetries); §3.2 (definition of a group, Cayley tables, the groups $U(n)$ and $GL_2(\mathbb{R})$, finite and infinite order; Proposition 3.2.10, uniqueness of the identity); §3.2.2, historical note (Lagrange, Galois, Klein).
