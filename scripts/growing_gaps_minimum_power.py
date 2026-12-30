# Finds the shortest eight-block schedule giving 95% power for every drift time constant tau on a
# grid from 1,000 to 100,000, when each gap is a fixed multiple (ratio) of the one before.
# Statistic: spread of block means, chi-square(7) 5% cutoff. Power uses exact block covariance and
# Imhof's formula (no simulation). Mean elapsed time, stopping once the final cutoff is passed,
# is simulated. Synthetic Gaussian model only, fixed seed, NumPy only.
import numpy as np

K, M, VW, VD = 8, 128, 0.9, 0.1
CUT = 14.067140449340169  # chi-square(7) 95% point
GRID = np.geomspace(1000, 100000, 21)
U = (np.arange(40000) + 0.5) * 0.01
Q = np.eye(K)
Q[:, 0] = 1.0
Q = np.linalg.qr(Q)[0][:, 1:].T


def starts(ratio, span):
    w = ratio ** np.arange(K - 1)
    gaps = w / w.sum() * (span - (K * M - 1))
    return np.r_[0, np.cumsum(M + gaps)]


def cov(st, tau):
    """Exact drift covariance of block means."""
    d = np.arange(-(M - 1), M)
    n = M - np.abs(d)
    s = np.abs(st[:, None] - st)
    return VD / M**2 * (n * np.exp(-np.abs(s[..., None] + d) / tau)).sum(-1)


def power(st, tau):
    w = 1 + np.linalg.eigvalsh(Q @ cov(st, tau) @ Q.T) / (VW / M)
    x = CUT / w.max()
    wu = (w / w.max())[:, None] * U
    theta = 0.5 * np.arctan(wu).sum(0) - 0.5 * x * U
    return 0.5 + (np.sin(theta) * np.exp(-0.25 * np.log1p(wu**2).sum(0)) / U).sum() * 0.01 / np.pi


def elapsed(st, tau, z):
    x = z @ np.linalg.cholesky(cov(st, tau) + np.eye(K) * VW / M).T
    s = np.cumsum(x, 1)
    t = (np.cumsum(x * x, 1) - s * s / np.arange(1, K + 1)) / (VW / M)
    hit = t > CUT
    stop = np.where(hit.any(1), hit.argmax(1), K - 1)
    e = (st + M - 1)[stop]
    return hit.any(1).mean(), e.mean(), e.std() / np.sqrt(len(e))


print("Part 1: exact power at span 80,000, tau = 1,000 / 10,000 / 100,000")
for r in (0.5, 1.0, 1.5, 2.0):
    print(r, [round(power(starts(r, 80000), tau), 4) for tau in (1000, 10000, 100000)])

print("Part 2: smallest span (steps of 100) with power >= 95% at every tau on the grid")
z = np.random.default_rng(291239).standard_normal((300000, K))
for r in (1.0, 1.1, 1.25, 1.5, 2.0):
    lo, hi = 100, 20000  # hundreds of intervals
    while hi - lo > 1:
        mid = (lo + hi) // 2
        ok = power(starts(r, mid * 100), GRID[-1]) >= 0.95
        lo, hi = (lo, mid) if ok else (mid, hi)
    st = starts(r, hi * 100)
    p = [power(st, tau) for tau in GRID]
    print(f"ratio {r}: span {hi * 100}, first gap {st[1] - M:.0f}, min power {min(p):.4f} at tau {GRID[np.argmin(p)]:.0f}")
    for tau in (1000, 10000, 100000):
        a, b, c = elapsed(st, tau, z)
        print(f"   tau {tau}: simulated power {a:.4f}, mean elapsed {b:.0f} (SE {c:.0f})")
