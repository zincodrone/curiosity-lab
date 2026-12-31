"""When does a two-label view of a Markov chain hide the arrow of time? CC0.

Exact rational checks. Labels: 0 or 1 per hidden state. Standard library only.
Prints results; writes no files.
"""
from fractions import Fraction as F
from itertools import product
import random


def stationary(p):
    """Solve pi P = pi, sum pi = 1 by exact elimination (one recurrent class)."""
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


def word_probs(p, label, length):
    n, pi = len(p), stationary(p)
    out = {}
    for w in product((0, 1), repeat=length):
        v = [pi[i] if label[i] == w[0] else F(0) for i in range(n)]
        for y in w[1:]:
            v = [sum(v[i] * p[i][j] for i in range(n)) if label[j] == y else F(0) for j in range(n)]
        out[w] = sum(v)
    assert sum(out.values()) == 1
    return out


def asymmetric(p, label, length):
    q = word_probs(p, label, length)
    return {w: (x, q[w[::-1]]) for w, x in q.items() if x > q[w[::-1]]}


def random_chain(rng, n, top=6, zeros=0.25):
    p = []
    for i in range(n):
        row = [0 if rng.random() < zeros else rng.randint(1, top) for _ in range(n)]
        row[(i + 1) % n] = row[(i + 1) % n] or 1  # keeps the chain irreducible
        p.append([F(x, sum(row)) for x in row])
    return p


rng = random.Random(311231)
for n in (3, 4, 5, 6):
    bad = sum(bool(asymmetric(random_chain(rng, n), [0] + [1] * (n - 1), 8)) for _ in range(40))
    print(f"singleton label, {n} states: {bad} of 40 random chains asymmetric at length 8")

short = {3: 0, 4: 0}
for _ in range(200):
    p = random_chain(rng, 4)
    for k in short:
        short[k] += bool(asymmetric(p, [0, 0, 1, 1], k))
print("two states per label, 200 random chains, asymmetric count by word length:", short)

# A small explicit example: states a, b (label 0) and c, d (label 1).
best = None
for picks in product(range(1, 16), repeat=4):  # each row uniform on a nonempty set
    p = [[F(m >> j & 1, bin(m).count("1")) for j in range(4)] for m in picks]
    if any(p[i][i] == 1 for i in range(4)):
        continue
    try:
        found = asymmetric(p, [0, 0, 1, 1], 4)
    except StopIteration:  # more than one recurrent class
        continue
    if found:
        size = sum(bin(m).count("1") for m in picks)
        if best is None or size < best[0]:
            best = (size, p, found)
size, p, found = best
print("fewest-arrow example:", [[str(x) for x in r] for r in p], "pi", [str(x) for x in stationary(p)])
for w, (x, y) in found.items():
    print("  word", "".join(map(str, w)), x, "reversed", y)

# Two states per label again: at which word length does asymmetry first show?
rng, first = random.Random(5), {}
for _ in range(1500):
    p = random_chain(rng, 4, top=1, zeros=0.5)
    k = next((k for k in (4, 5, 6, 7) if asymmetric(p, [0, 0, 1, 1], k)), None)
    first[k] = first.get(k, 0) + 1
print("1500 sparse chains, first asymmetric word length (None = none up to 7):", first)
