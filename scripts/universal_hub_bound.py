"""How much can one leaf edge cut the time to a universal hub? CC0.

NumPy and standard library. Prints results; writes no files.
Vertex 0 is the hub, joined to every other vertex; it is the target.
D = largest non-hub degree before the edge is added.
Claim: drop < (3 - 2 sqrt 2) D, from any start.
"""
from fractions import Fraction as F
from itertools import combinations
import math
import random
import numpy as np

BOUND = 3 - 2 * math.sqrt(2)


def killed(n, leaf_edges):
    a = np.eye(n)                       # hub edge of each non-hub vertex
    for u, v in leaf_edges:
        a[u, u] += 1; a[v, v] += 1; a[u, v] -= 1; a[v, u] -= 1
    return a


def family(m, j, r):
    """Clique 0..m-1; u joined to j clique vertices; v joined to r extra leaves."""
    e = list(combinations(range(m), 2)) + [(m, i) for i in range(j)]
    e += [(m + 1, m + 2 + i) for i in range(r)]
    return m + 2 + r, e, m, m + 1


def drop(n, e, u, v):
    a = killed(n, e); b = killed(n, e + [(u, v)])
    h = np.linalg.solve(a, a.diagonal()); k = np.linalg.solve(b, b.diagonal())
    return h - k, a.diagonal().max()


def exact_mean(n, e, s):
    a = [[F(int(i == j)) for j in range(n)] for i in range(n)]
    for u, v in e:
        a[u][u] += 1; a[v][v] += 1; a[u][v] -= 1; a[v][u] -= 1
    m = [a[i] + [a[i][i]] for i in range(n)]
    for k in range(n):                  # diagonally dominant: no pivoting needed
        for i in range(n):
            if i != k and m[i][k]:
                f = m[i][k] / m[k][k]
                m[i] = [x - f * y for x, y in zip(m[i], m[k])]
    return m[s][n] / m[s][s]


def check():
    rng = random.Random(8); worst = 0; tests = 0; id_err = 0
    for _ in range(3000):
        n = rng.randint(4, 24)
        p = [rng.choice([.03, .2, .95]) for _ in range(n)]
        e = [q for q in combinations(range(n), 2) if rng.random() < math.sqrt(p[q[0]] * p[q[1]])]
        have = set(e); free = [q for q in combinations(range(n), 2) if q not in have]
        if not free: continue
        d, D = drop(n, e, *rng.choice(free))
        worst = max(worst, d.max() / D); tests += 1
        a = killed(n, e); g = np.linalg.inv(a)
        id_err = max(id_err, abs(g.sum(1) - 1).max(),
                     abs(g @ a.diagonal() - np.linalg.solve(a, a.diagonal())).max())
    print('random graphs', tests, 'largest drop/D', round(worst, 4), 'bound', round(BOUND, 4),
          'visit-weight identity error', id_err)


if __name__ == '__main__':
    check()
    for m in (32, 128, 512):
        for j in (1, 2):
            r = int(2 * math.sqrt(m))
            for rr in (0, r):
                n, e, u, v = family(m, j, rr); d, D = drop(n, e, u, v)
                print('m', m, 'j', j, 'r', rr, 'D', int(D), 'drop', round(d[u], 4),
                      'drop/D', round(d[u] / D, 4), 'best start is u', bool(d.argmax() == u))
    best = []
    for m in range(8, 31):
        for j in range(1, 4):
            for r in range(0, 9):
                n, e, u, v = family(m, j, r)
                if n <= 30:
                    d, D = drop(n, e, u, v)
                    if d[u] > 2 + 1e-9: best.append((n + 1, m, j, r, d[u]))
    best.sort(); print('smallest clusters (with hub) that beat a one-edge tail:', best[:4])
    _, m, j, r, _ = best[0]
    n, e, u, v = family(m, j, r)
    x = exact_mean(n, e, u); y = exact_mean(n, e + [(u, v)], u)
    print('exact before', x, 'after', y, 'drop', x - y, float(x - y))
    print('smallest D allowed by the bound for tail 1:', math.ceil(2 / BOUND))
