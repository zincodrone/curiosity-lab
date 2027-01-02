"""Upper confidence bound for an endpoint when the tail exponent a is unknown.  Pure family: P(X > x) = (1 - x)^a, endpoint 1.
CC0. NumPy only; writes no files.  Compares on the same samples
 oracle  smaller-resample bound with the true a, m = floor(sqrt n)
 plug-in the same with a estimated from spacings at ranks k, 2k, 4k (failures counted, not clipped)
 free    for a trial endpoint, log(gap_K / gap_j), j < K, are K - 1 independent exponentials with unknown scale, so
         (largest) / (sum) has a known law whatever a is.  Accept trial endpoints whose ratio is not in the low 5% tail.
"""
import math
import numpy as np

RNG = np.random.default_rng(20270101); ALPHA = .05


def low_ratio(N, draws=400000):
    """5% point of max/sum of N exponentials, by simulation."""
    out = []
    for _ in range(max(1, draws * N // 20000000)):
        e = RNG.exponential(size=(min(draws, 20000000 // N), N)); out.append(e.max(1) / e.sum(1))
    return np.quantile(np.concatenate(out), ALPHA)


def ratio(D, delta):
    """D: distances below the sample maximum, ranks 1..K; delta: trial endpoint minus the maximum."""
    g = D + delta[:, None]; L = np.log(g[:, -1:] / g[:, :-1]); return L.max(1) / L.sum(1)


def upper(D, c):
    """Largest accepted delta; inf when even an endless tail is accepted."""
    far = (D[:, -1:] - D[:, :-1]); inf = far.max(1) / far.sum(1) >= c; lo = np.full(len(D), -40.); hi = np.full(len(D), 15.); s = D[:, -1]
    for _ in range(45): mid = (lo + hi) / 2; ok = ratio(D, s * np.exp(mid)) >= c; lo = np.where(ok, mid, lo); hi = np.where(ok, hi, mid)
    return np.where(inf, np.inf, s * np.exp(lo))


def run(n, a, reps, cuts):
    m = math.isqrt(n); top = n - min(n, math.floor(n * ALPHA ** (1 / m)) + 1) + 1; ks = [int(n ** p + 1e-9) for p in (.4, .5, .6)]; ks = [k for k in ks if 4 * k <= n]
    J = max([top] + [4 * k for k in ks]); rec = {}; done = 0
    add = lambda key, v: rec.setdefault(key, []).append(v)
    while done < reps:
        r = min(reps - done, max(1, 8000000 // J)); done += r; S = np.cumsum(RNG.exponential(size=(r, J)), 1); tot = S[:, -1] + (RNG.gamma(n + 1 - J, size=r)); g = (S / tot[:, None]) ** (1 / a); M = 1 - g[:, 0]
        bound = lambda b: (m / n) ** (1 / b) * (g[:, top-1] - g[:, 0]) / M
        u = bound(a); add('oracle', np.c_[g[:, 0] <= u, u, np.zeros(r)])
        for p, k in zip((.4, .5, .6), ks):
            with np.errstate(all='ignore'): gam = np.log((g[:, 2*k-1] - g[:, k-1]) / (g[:, 4*k-1] - g[:, 2*k-1])) / math.log(2)
            bad = ~(gam < 0); b = np.where(bad, 1., -1 / gam); u = bound(b); add('plug-in n^%g' % p, np.c_[(g[:, 0] <= u) & ~bad, u, bad])
        for K in cuts: D = g[:, :K] - g[:, :1]; u = upper(D, CUT[K]); add('free K=%d' % K, np.c_[ratio(D, g[:, 0]) >= CUT[K], u, np.isinf(u)])
    for key, v in rec.items():
        v = np.concatenate(v); bad = v[:, 2] > 0; med = np.median(np.where(bad, np.inf, v[:, 1])) if 'plug' not in key else np.median(v[~bad, 1]); cov = v[:, 0].mean()
        print('  %-14s covered %.3f%s  failed/endless %.3f  median reach above max %.2e' % (key, cov, ' (%.3f of usable)' % v[~bad, 0].mean() if 'plug' in key else '', bad.mean(), med))


if __name__ == '__main__':
    plan = {100: [20, 50], 10000: [50, 400], 1000000: [400, 4000]}; CUT = {K: low_ratio(K - 1) for K in sorted({k for v in plan.values() for k in v})}; print('cut-offs', CUT)
    import sys
    for n, cuts in plan.items() if len(sys.argv) < 2 else ():
        for a in (.5, 1., 2., 4.): print('n', n, 'a', a, 'typical gap %.2e' % n ** (-1 / a)); run(n, a, 20000 if n < 1e5 else 3000, [K for K in cuts if K <= n])
    print('accepting the truth and truth <= bound agree; and a tail that is a power only near the endpoint, density x^2 (1 - x)^(a - 1)')
    for n, cuts in ((1000, (20, 50, 400)), (10000, (50, 400, 4000))):
        for a in (1., 2.):
            G = np.concatenate([np.sort(np.partition(RNG.gamma(a, size=(q := 100, n)) / (RNG.gamma(3., size=(q, n)) + 1e-300), max(cuts) - 1, 1)[:, :max(cuts)], 1) for _ in range(40)]); g = G / (1 + G)
            for K in cuts: D = g[:, :K] - g[:, :1]; acc = ratio(D, g[:, 0]) >= CUT[K]; u = upper(D, CUT[K]); print('  n', n, 'a', a, 'K', K, 'covered %.3f' % acc.mean(), 'same by bound', bool((acc == (g[:, 0] <= u)).all()), 'endless %.3f' % np.isinf(u).mean())
