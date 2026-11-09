"""p-norm (extended Boolean) scores for the boolean-search-in-practice article.

Salton, Fox, and Wu (1983): for weights w_i in [0, 1],
  OR  = (sum w_i^p / n)^(1/p)
  AND = 1 - (sum (1 - w_i)^p / n)^(1/p)
Run: python pnorm.py
"""
import math


def p_or(w, p):
    if math.isinf(p):
        return max(w)
    return (sum(x ** p for x in w) / len(w)) ** (1 / p)


def p_and(w, p):
    if math.isinf(p):
        return min(w)
    return 1 - (sum((1 - x) ** p for x in w) / len(w)) ** (1 / p)


DOCS = {'A': (1.0, 1.0), 'B': (0.8, 0.6), 'C': (1.0, 0.0), 'D': (0.5, 0.5), 'E': (0.3, 0.2)}

if __name__ == '__main__':
    print('== one term fully present, one absent: w = (1, 0)')
    for p in (1, 2, 5, 50, math.inf):
        print(f'  p={p}: AND {p_and((1, 0), p):.3f}  OR {p_or((1, 0), p):.3f}')
    print('== five documents, query t1 AND t2')
    ps = (1, 2, 5, math.inf)
    print('  doc  w1   w2   strict  ' + '  '.join(f'p={p}' for p in ps))
    for d, w in DOCS.items():
        strict = 'yes' if all(x > 0 for x in w) else 'no'
        print(f'  {d}   {w[0]:.1f}  {w[1]:.1f}  {strict:6s}  ' + '  '.join(f'{p_and(w, p):.3f}' for p in ps))
    for p in ps:
        order = sorted(DOCS, key=lambda d: (-round(p_and(DOCS[d], p), 9), d))
        print(f'  ranking at p={p}: {" > ".join(order)}')
    print('== same documents, query t1 OR t2')
    for d, w in DOCS.items():
        print(f'  {d}  ' + '  '.join(f'{p_or(w, p):.3f}' for p in ps))
    for p in ps:
        order = sorted(DOCS, key=lambda d: (-round(p_or(DOCS[d], p), 9), d))
        print(f'  ranking at p={p}: {" > ".join(order)}')
