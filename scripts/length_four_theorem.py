"""Two labels, two hidden states each: length four decides reversibility. CC0.

P = [[A, B], [C, D]] in 2x2 blocks, labels 0 (states 0, 1) and 1 (states 2, 3).
Exact rational checks of the proof steps and of a tuned family with uneven
stationary probabilities. Standard library only. Writes no files.
"""
from fractions import Fraction as F
from itertools import product
import random


def stationary(p):
    n = len(p)
    rows = [[p[j][i] - (i == j) for j in range(n)] + [F(0)] for i in range(n - 1)]
    rows.append([F(1)] * n + [F(1)])
    for c in range(n):
        k = next(r for r in range(c, n) if rows[r][c] != 0)
        rows[c], rows[k] = rows[k], rows[c]
        rows[c] = [x / rows[c][c] for x in rows[c]]
        for r in range(n):
            if r != c and rows[r][c] != 0:
                f = rows[r][c]
                rows[r] = [x - f * y for x, y in zip(rows[r], rows[c])]
    return [r[-1] for r in rows]


def words(p, pi, length):
    live = {(y,): [pi[i] if i // 2 == y else F(0) for i in range(4)] for y in (0, 1)}
    for _ in range(length - 1):
        nxt = {}
        for w, v in live.items():
            u = [sum(v[i] * p[i][j] for i in range(4)) for j in range(4)]
            for y in (0, 1):
                nxt[w + (y,)] = [u[j] if j // 2 == y else F(0) for j in range(4)]
        live = nxt
    return {w: sum(v) for w, v in live.items()}


def symmetric(p, pi, length):
    q = words(p, pi, length)
    return all(x == q[w[::-1]] for w, x in q.items())


def gap(p, pi):
    q = words(p, pi, 4)
    return q[0, 0, 1, 1] - q[1, 1, 0, 0]


def random_chain(rng, equal_stay=False):
    p = [[F(rng.randint(1, 9)) for _ in range(4)] for _ in range(4)]
    p = [[x / sum(r) for x in r] for r in p]
    if equal_stay:  # make both label-0 states stay in label 0 with chance 1/2
        for i in (0, 1):
            s, t = p[i][0] + p[i][1], p[i][2] + p[i][3]
            p[i] = [p[i][0] / s / 2, p[i][1] / s / 2, p[i][2] / t / 2, p[i][3] / t / 2]
    return p


def intertwiner(p, pi):
    """S = diag(pi) + t*J in each block, J = [[1,-1],[-1,1]], with S_y P_yy symmetric."""
    s = [[pi[i] if i == j else F(0) for j in range(4)] for i in range(4)]
    for o in (0, 2):
        stay = [p[o + i][o] + p[o + i][o + 1] for i in (0, 1)]
        skew = pi[o] * p[o][o + 1] - pi[o + 1] * p[o + 1][o]
        t = -skew / (stay[0] - stay[1])
        for i in (0, 1):
            for j in (0, 1):
                s[o + i][o + j] += t if i == j else -t
    return s


rng = random.Random(311232)

# Step check: SP - (SP)^T vanishes except for one number delta in the 0->1 block,
# and P(0011) - P(1100) = delta * (a1 - a2) * (d1 - d2).
for _ in range(500):
    p = random_chain(rng)
    a = p[0][0] + p[0][1] - p[1][0] - p[1][1]
    d = p[2][2] + p[2][3] - p[3][2] - p[3][3]
    if a == 0 or d == 0:
        continue
    pi = stationary(p)
    s = intertwiner(p, pi)
    m = [[sum(s[i][k] * p[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
    e = [[m[i][j] - m[j][i] for j in range(4)] for i in range(4)]
    delta = e[0][2]
    assert e[0][1] == e[2][3] == 0 and e[0][3] == e[1][2] == -delta and e[1][3] == delta
    assert gap(p, pi) == delta * a * d
print("identity checked exactly on 500 random chains")


def tuned(rng, equal_stay):
    """Shift the 0->1 block, keeping row sums and pi, until length 4 is symmetric."""
    p = random_chain(rng, equal_stay)
    pi = stationary(p)
    move = lambda q, t: [[x + (t * (1 if i == j - 2 else -1) / pi[i] if i < 2 <= j else 0)
                          for j, x in enumerate(r)] for i, r in enumerate(q)]
    g0, g1 = gap(p, pi), gap(move(p, F(1)), pi)
    if g0 == g1:
        return None
    p = move(p, -g0 / (g1 - g0))
    if min(min(r) for r in p) <= 0:
        return None
    assert stationary(p) == pi and symmetric(p, pi, 4)
    return p, pi


for equal_stay in (False, True):
    kept = uneven = ok = reversible_hidden = 0
    for _ in range(400):
        got = tuned(rng, equal_stay)
        if not got:
            continue
        p, pi = got
        kept += 1
        uneven += len(set(pi)) == 4
        ok += symmetric(p, pi, 7)
        reversible_hidden += all(pi[i] * p[i][j] == pi[j] * p[j][i] for i in range(4) for j in range(4))
    print(f"equal stay chances={equal_stay}: {kept} tuned chains, {uneven} with four different pi, "
          f"{ok} symmetric through length 7, {reversible_hidden} with a reversible hidden chain")
