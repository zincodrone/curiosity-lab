"""Exact certificate: real six-sided dice sharing four moments can form a cycle.
CC0. Standard library only, rational arithmetic; writes no files.
Each die is the root set of D*p(x) + a*x + b with integer coefficients.
Roots are isolated by sign changes at rational points, never rounded.
"""
from fractions import Fraction as F

COMMON = [100, 0, -300, 83, 215]    # integer coefficients of x^6 ... x^2
LINES = [(-134, 20), (-112, 12), (-78, -21)]     # (x coefficient, constant) for A, B, C


def ev(c, x):
    s = F(0)
    for a in c: s = s * x + a
    return s


def isolate(c, step):
    """Six disjoint open intervals with a sign change each: all roots, each simple."""
    x, out = F(-3), []
    while x < 3:
        u, v = ev(c, x), ev(c, x + step)
        assert u and v
        if u * v < 0: out.append((x, x + step))
        x += step
    return out


def newton(c, powers):
    e = [F(a * (-1)**i, c[0]) for i, a in enumerate(c)]; p = [None]
    for k in range(1, powers + 1):
        p.append((-1)**(k - 1) * k * e[k] + sum((-1)**(i - 1) * e[i] * p[k - i] for i in range(1, k)))
    return p[1:]


def main():
    polys = [COMMON + list(l) for l in LINES]
    roots = [isolate(c, F(1, 1000)) for c in polys]
    assert all(len(r) == 6 for r in roots)
    spans = sorted((lo, hi, d) for d, r in enumerate(roots) for lo, hi in r)
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))      # all 18 roots separated
    sums = [newton(c, 5) for c in polys]
    assert sums[0][:4] == sums[1][:4] == sums[2][:4]
    wins = [sum(a[0] >= b[1] for a in roots[i] for b in roots[j]) for i, j in ((0, 1), (1, 2), (2, 0))]
    losses = [sum(b[0] >= a[1] for a in roots[i] for b in roots[j]) for i, j in ((0, 1), (1, 2), (2, 0))]
    assert all(w + l == 36 for w, l in zip(wins, losses))
    print('order', ''.join('ABC'[s[2]] for s in spans)); print('wins', wins, 'of 36')
    print('power sums', [str(x) for x in sums[0][:4]], 'fifth', [str(s[4]) for s in sums])
    for n, r in zip('ABC', roots): print(n, [f'{float(lo):.3f}..{float(hi):.3f}' for lo, hi in r])


def integer_dice():
    dice = [[4, 5, 20, 22, 51, 63], [0, 15, 16, 19, 53, 62], [5, 7, 11, 30, 48, 64]]
    sums = [[sum(x**p for x in d) for p in range(1, 6)] for d in dice]
    assert sums[0][:4] == sums[1][:4] == sums[2][:4]
    w = [(sum(x > y for x in dice[i] for y in dice[j]), sum(x == y for x in dice[i] for y in dice[j])) for i, j in ((0, 1), (1, 2), (2, 0))]
    assert all(a > 18 for a, _ in w); print('integer dice', dice, '(wins, ties)', w, sums)


if __name__ == '__main__': main(); integer_dice()
