"""When do two extra voters make a majority vote more accurate?
CC0. Standard library only; writes no files.  Odd committees, two options, simple majority, independent voters unless stated.
"""
import random
from fractions import Fraction as Fr
from itertools import product
from math import comb, sqrt


def dist(ps):
    d = [1]
    for p in ps: d = [(d[i] * (1 - p) if i < len(d) else 0) + (d[i - 1] * p if i else 0) for i in range(len(d) + 1)]
    return d


def right(ps): d = dist(ps); return sum(d[len(ps) // 2 + 1:])
def brute(ps):
    t = 0
    for v in product((0, 1), repeat=len(ps)):
        if 2 * sum(v) > len(ps):
            w = 1
            for a, p in zip(v, ps): w *= p if a else 1 - p
            t += w
    return t


def need(ps):
    """Two newcomers with odds a, b help exactly when a*b exceeds this: P(one vote ahead) / P(one vote behind)."""
    d = dist(ps); k = len(ps) // 2; return d[k + 1] / d[k]


if __name__ == '__main__':
    rng = random.Random(4); odds = lambda p: p / (1 - p); bad = ties = 0
    for _ in range(3000):
        n = rng.choice((1, 3, 5, 7)); ps = [Fr(rng.randint(30, 99), 100) for _ in range(n)]; a, b = (Fr(rng.randint(30, 99), 100) for _ in range(2)); g = right(ps + [a, b]) - right(ps); s = odds(a) * odds(b) - need(ps); ties += g == 0; bad += (g > 0) != (s > 0) or (g == 0) != (s == 0)
    ps = [Fr(rng.randint(30, 99), 100) for _ in range(7)]; print('rule against exact accuracy, 3000 random committees: mismatches', bad, 'ties', ties, '; brute force agrees', brute(ps) == right(ps))
    print('equal members of skill c: newcomers need skill above sqrt(odds) -> probability')
    for c in (Fr(6, 10), Fr(7, 10), Fr(8, 10), Fr(9, 10), Fr(99, 100)):
        assert all(need([c] * n) == odds(c) for n in (1, 3, 5, 9)); r = sqrt(odds(c)); print('  c', float(c), 'break-even newcomer', round(r / (1 + r), 4))
    print('one expert and many equal novices, majority of all: accuracy by number of novices')
    for e, p in ((.9, .6), (.9, .7), (.99, .6)):
        v = [right([e] + [p] * m) for m in range(0, 401, 2)]; low = min(range(len(v)), key=v.__getitem__); back = next((2 * i for i in range(1, len(v)) if v[i] > e), None); print('  expert', e, 'novices', p, [round(v[i], 4) for i in (0, 1, 2, 3, 5, 10)], 'lowest', round(v[low], 4), 'at', 2 * low, 'novices; first better than the expert alone at', back)
    print('shared conditions: every voter has skill t, and t itself is random; change from n=2k+1 to n+2 is comb(n,k) E[(t(1-t))^(k+1) (2t-1)]')
    for name, mix in (('.95 w.p. .8, .45 w.p. .2', ((Fr(95, 100), Fr(4, 5)), (Fr(45, 100), Fr(1, 5)))), ('.8 w.p. .9, .3 w.p. .1', ((Fr(8, 10), Fr(9, 10)), (Fr(3, 10), Fr(1, 10)))), ('.7 w.p. .9, .2 w.p. .1', ((Fr(7, 10), Fr(9, 10)), (Fr(2, 10), Fr(1, 10)))), ('.99 w.p. .7, .48 w.p. .3', ((Fr(99, 100), Fr(7, 10)), (Fr(48, 100), Fr(3, 10))))):
        acc = [sum(w * right([t] * n) for t, w in mix) for n in range(1, 62, 2)]
        for i in range(12): k = i; n = 2 * i + 1; assert acc[i + 1] - acc[i] == comb(n, k) * sum(w * (t * (1 - t)) ** (k + 1) * (2 * t - 1) for t, w in mix)
        b = max(range(len(acc)), key=acc.__getitem__); print('  t =', name, 'average skill', float(acc[0]), 'best size', 2 * b + 1, 'accuracy', round(float(acc[b]), 4), 'size 61', round(float(acc[-1]), 4), 'limit', float(sum(w for t, w in mix if t > Fr(1, 2))))
