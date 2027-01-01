"""How far from even can two n-sided dice be when they share m moments?
CC0. Standard library only, exact arithmetic; writes no files.
Bound on strict wins W:  2W <= n^2 + (n-m)^2 - (1 if m is odd else 0).
Checks: the area identity W-L = -sum(D_t) on every word, the bound on every
pair of integer dice in a range, and a five-face cycle at the bound.
"""
from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement as cwr


FIVE = [100, 0, -250, 62]
FIVE_LINES = [[80, 9], [151, -63], [2, 0]]


def identity(n):
    """Words of n A's and n B's: W counts A-over-B, D = A's so far minus B's so far."""
    for pos in combinations(range(2 * n), n):
        d = area = wins = b = 0; s = set(pos)
        for t in range(2 * n):
            if t in s: d += 1; wins += b
            else: d -= 1; b += 1
            area += d
        assert 2 * wins - n * n == -area


def bound(n, m): return (n * n + (n - m)**2 - m % 2) // 2


def scan(n, m, top):
    g = defaultdict(list)
    for d in cwr(range(top + 1), n): g[tuple(sum(x**p for x in d) for p in range(1, m + 1))].append(d)
    best, pairs = (0, None), 0
    for v in g.values():
        for a, b in combinations(v, 2):
            pairs += 1
            for x, y in ((a, b), (b, a)):
                w = sum(i > j for i in x for j in y)
                assert w <= bound(n, m)
                if w > best[0]: best = w, (x, y)
    print('faces', n, 'moments', m, 'top', top, 'pairs', pairs, 'most wins', best, 'bound', bound(n, m), flush=True)


def certify(common, lines, step=F(1, 200), edge=F(2999, 1000)):
    """Isolate the roots of common + line exactly; return the order and the wins."""
    spans = []
    for name, line in zip('ABC', lines):
        c = common + list(line); val = lambda x: sum(a * x**(len(c) - 1 - i) for i, a in enumerate(c))
        x = F(-edge); k = 0
        while x < edge:
            u, v = val(x), val(x + step); assert u and v
            if u * v < 0: spans.append((x, x + step, name)); k += 1
            x += step
        assert k == len(c) - 1                        # every root real and simple
    spans.sort(); assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
    w = ''.join(s[2] for s in spans)
    return w, [sum(w[:i].count(b) for i, c in enumerate(w) if c == a) for a, b in ('AB', 'BC', 'CA')]


if __name__ == '__main__':
    for n in range(1, 8): identity(n)
    for job in ((3, 1, 12), (4, 1, 10), (4, 2, 24), (5, 1, 6), (5, 2, 12), (5, 3, 26), (6, 2, 9), (6, 3, 14), (6, 4, 26), (7, 4, 15), (7, 5, 15)): scan(*job)
    # Lines differ only in the last two coefficients, so three moments agree.
    print('five real faces', certify(FIVE, FIVE_LINES), 'bound', bound(5, 3))
