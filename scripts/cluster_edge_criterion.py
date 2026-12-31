"""When does one extra edge slow a random walk? Exact checks. CC0.

Standard library only. Prints results; writes no files.
Unweighted connected graphs, uniform neighbour choice, absorbing target t.
h[x]    = mean steps from x to t.
g(s,x)  = expected visits to x before t, starting at s, divided by degree(x).
Claim: adding edge uv (neither equal to t) changes the mean from s by
       gu + gv - (gu - gv)(hu - hv),
with g taken in the NEW graph and h in the OLD graph.
"""
from fractions import Fraction as F
from itertools import combinations
import random


def inverse(a):
    n = len(a)
    m = [[F(v) for v in r] + [F(int(i == j)) for j in range(n)] for i, r in enumerate(a)]
    for k in range(n):
        p = next(i for i in range(k, n) if m[i][k])
        m[k], m[p] = m[p], m[k]
        q = m[k][k]
        m[k] = [v / q for v in m[k]]
        for i in range(n):
            if i != k and m[i][k]:
                f = m[i][k]
                m[i] = [v - f * w for v, w in zip(m[i], m[k])]
    return [r[n:] for r in m]


def solve(n, edges, t=0):
    """Grounded Laplacian inverse is g; h = g times degree."""
    lap = [[0] * n for _ in range(n)]
    for u, v in edges:
        lap[u][u] += 1; lap[v][v] += 1
        lap[u][v] -= 1; lap[v][u] -= 1
    deg = [lap[i][i] for i in range(n)]
    keep = [i for i in range(n) if i != t]
    inv = inverse([[lap[i][j] for j in keep] for i in keep])
    g = [[F(0)] * n for _ in range(n)]
    for a, i in enumerate(keep):
        for b, j in enumerate(keep):
            g[i][j] = inv[a][b]
    return g, [sum(g[i][j] * deg[j] for j in range(n)) for i in range(n)]


def check_formula(trials=200):
    rng = random.Random(4)
    faster = small_gap = 0
    for _ in range(trials):
        n = rng.randint(4, 9)
        e = {(rng.randrange(v), v) for v in range(1, n)}
        e |= {p for p in combinations(range(n), 2) if rng.random() < .15}
        free = [p for p in combinations(range(1, n), 2) if p not in e]
        if not free:
            continue
        u, v = rng.choice(free)
        _, h = solve(n, e)
        g, new = solve(n, e | {(u, v)})
        for s in range(1, n):
            d = g[s][u] + g[s][v] - (g[s][u] - g[s][v]) * (h[u] - h[v])
            assert new[s] - h[s] == d
            faster += d < 0
            if abs(h[u] - h[v]) <= 1:
                small_gap += 1
                assert d >= 0
    print('formula exact on random graphs; start points sped up:', faster,
          '; cases with gap at most 1 (none sped up):', small_gap)


def check_bridge_formula():
    """Mean = l^2 + 2 l m + (mean from s to hub inside the cluster)."""
    rng = random.Random(5)
    for _ in range(40):
        k, l = rng.randint(2, 6), rng.randint(1, 5)
        c = {(rng.randrange(v), v) for v in range(1, k)}
        c |= {p for p in combinations(range(k), 2) if rng.random() < .4}
        _, inside = solve(k, c)
        tail = {(0, k)} | {(k + i, k + i + 1) for i in range(l - 1)}
        _, h = solve(k + l, c | tail, t=k + l - 1)
        for s in range(k):
            assert h[s] == l * l + 2 * l * len(c) + inside[s]
    print('bridge formula exact on 40 random clusters')


def every_order(leaves):
    """Hub 0 joined to all leaves; every leaf graph; every missing leaf edge."""
    pairs = list(combinations(range(1, leaves + 1), 2))
    hub = [(0, i) for i in range(1, leaves + 1)]
    h = [solve(leaves + 1, hub + [p for i, p in enumerate(pairs) if b >> i & 1])[1][1]
         for b in range(1 << len(pairs))]
    ch = [(h[b | 1 << i] - h[b], b, i) for b in range(len(h)) for i in range(len(pairs))
          if not b >> i & 1]
    lo = min(ch)
    print(leaves, 'leaves:', len(ch), 'additions; largest drop in time to hub',
          -lo[0], float(-lo[0]), 'edges', [p for i, p in enumerate(pairs) if lo[1] >> i & 1],
          'adding', pairs[lo[2]])


def drop_in_big_clique(c):
    """Start in clique of c leaves (all joined to hub); link start to a lone leaf."""
    n = c + 2
    e = set(combinations(range(c + 1), 2)) | {(0, n - 1)}
    a = solve(n, e)[1][1]
    b = solve(n, e | {(1, n - 1)})[1][1]
    print('clique of', c, 'leaves plus one lone leaf: drop', float(a - b))


if __name__ == '__main__':
    check_formula()
    check_bridge_formula()
    for k, l in [(2, 1), (8, 5), (32, 32)]:
        print(k, l, 'star', l*l + 2*l*(k-1) + 1, 'clique', l*l + l*k*(k-1) + k-1)
    for m in (3, 4, 5):
        every_order(m)
    for c in (5, 10, 20):
        drop_in_big_clique(c)
