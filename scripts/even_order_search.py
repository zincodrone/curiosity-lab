"""Are the worst switching orders always evenly spread?  Pair U = [[1, h], [0, 1]], t U^T (0 < t < 1).
The unequal-decay shears reduce to it: t = b/a, h = g / sqrt(t).  CC0. NumPy only; writes no files.
All words up to length 16 are compared through exact products, batched by length.
"""
import numpy as np


def lyndon(n):
    w = [-1]
    while w:
        w[-1] += 1; yield tuple(w); m = len(w)
        while len(w) < n: w.append(w[-m])
        while w and w[-1] == 1: w.pop()


def even(w):
    n = len(w); s = np.r_[0, np.cumsum(w + w)]
    return all(np.ptp(s[L:L+n] - s[:n]) <= 1 for L in range(1, n))


N = 16; BY = {}
for w in lyndon(N): BY.setdefault(len(w), []).append(w)
W = {n: np.array(v) for n, v in BY.items()}; EVEN = {n: np.array([even(w) for w in v]) for n, v in BY.items()}; ONES = {n: W[n].sum(1) for n in W}


def logs(h):
    """log of the spectral radius of every word at t = 1 (t only adds ones * log t)."""
    out = {}
    for n, w in W.items():
        a = np.ones(len(w)); b = np.zeros(len(w)); c = b.copy(); d = a.copy()
        for j in range(n):
            k = w[:, j] == 1; a, b, c, d = np.where(k, a, a + h*c), np.where(k, b, b + h*d), np.where(k, c + h*a, c), np.where(k, d + h*b, d)
        x = a + d - 2; out[n] = np.log1p((x + np.sqrt(x * (x + 4))) / 2)
    return out


if __name__ == '__main__':
    print('words', sum(map(len, W.values())), 'evenly spread', sum(int(e.sum()) for e in EVEN.values()))
    rng = np.random.default_rng(1); worst = np.inf; tests = wins = 0; frac = set()
    for h in np.r_[.02, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1, 1.5, 2, 4, 10]:
        L = logs(h); low = np.inf
        # same-count comparison: best even word against best uneven word with equal length and equal number of B
        for n in range(4, N + 1):
            for m in range(1, n):
                k = ONES[n] == m; e = k & EVEN[n]; u = k & ~EVEN[n]
                if e.any() and u.any(): low = min(low, L[n][e].max() / L[n][u].max() - 1)
        pts = {}
        for s in np.r_[np.linspace(0, 1, 401)[1:], np.geomspace(1e-6, .01, 60)]:
            lt = -s * np.log(1 + 3*h)
            best = max(((L[n] + ONES[n]*lt) / n).max() for n in W); ev = max(((L[n][EVEN[n]] + ONES[n][EVEN[n]]*lt) / n).max() for n in W)
            tests += 1; wins += ev >= best - 1e-13
        print('h', h, 'smallest lead of even over uneven at equal counts (relative) %.2e' % low)
    print('parameter points', tests, 'where an even word is best', wins)
    t = .749326546330367557943962; L = logs(1.); r = sorted(((L[n][i] + ONES[n][i]*np.log(t)) / n, n, int(ONES[n][i]), ''.join('AB'[k] for k in W[n][i])) for n in W for i in np.argsort(L[n] + ONES[n]*np.log(t))[-2:])[::-1]
    print('h = 1, t = 0.749327:', [(x[1], x[2], x[3], round(float(np.exp(x[0])), 10)) for x in r[:5]])
