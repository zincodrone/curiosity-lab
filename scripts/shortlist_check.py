"""Independent check of projection shortlist sizes, and how rivals depend on
each other. CC0. NumPy and SciPy; prints results; writes no files.
Nearest a at 1, 100 rivals at 1.01, angle t from a, orthogonal side directions.
"""
import math
import numpy as np
from scipy.special import gammainc, gammaln, betainc
from scipy.stats import norm


def beat_chance(x, k, deg, R):
    """Chance one rival beats the nearest, given x = k * |projected a|^2.
    Poisson mixture of ordinary chi-square CDFs; no noncentral routine used."""
    s2 = math.sin(math.radians(deg))**2; c2 = 1 - s2
    half = x * c2 / s2 / 2; y = x / (R * R * s2) / 2; out = np.zeros_like(x)
    for i, (h, v) in enumerate(zip(half, y)):
        if h < 1e-9: out[i] = gammainc(k / 2, v); continue
        w = 12 * math.sqrt(h) + 30
        j = np.arange(max(0, int(h - w)), int(h + w) + 1)
        out[i] = np.exp(j * math.log(h) - h - gammaln(j + 1)) @ gammainc(k / 2 + j, v)
    return np.clip(out, 0, 1)


def grid(k, n):
    """Trapezoid rule in log x; weights include the chi-square density."""
    w = 14 / math.sqrt(k); u = np.linspace(-w - 20 / k, w, n); x = k * np.exp(u)
    d = np.exp(k / 2 * np.log(x / 2) - x / 2 - gammaln(k / 2)) * (u[1] - u[0])
    return x, d


def rank_cdf(k, deg, R=1.01, rivals=100, n=1201):
    x, d = grid(k, n); p = beat_chance(x, k, deg, R)
    m = np.arange(rivals)                       # P(Binomial <= m)
    tail = np.array([betainc(rivals - i, i + 1, 1 - p) @ d for i in m] + [d.sum()])
    q1, q2 = p @ d, p * p @ d
    return tail, (q2 - q1 * q1) / (q1 * (1 - q1)), d.sum()


def size(cdf): return int(np.flatnonzero(cdf >= .95)[0]) + 1


if __name__ == '__main__':
    for deg in (5, 90):
        for n in (601, 1201, 2401):
            cdf, corr, tot = rank_cdf(128, deg, n=n); m = size(cdf)
            print('angle', deg, 'points', n, 'size', m, 'one shorter %.9f at size %.9f' % (cdf[m-2], cdf[m-1]),
                  'correlation %.6f' % corr, 'total %.12f' % tot)
    print('direct projections, k 128, 90 degrees')
    rng = np.random.default_rng(94); N = 200000
    a = rng.chisquare(128, N); hit = 0
    for i in range(0, N, 10000):
        b = rng.chisquare(128, (10000, 100)) * 1.0201
        hit += ((b < a[i:i+10000, None]).sum(1) + 1 <= 94).sum()
    print('  recall at 94:', hit / N, '+/-', math.sqrt(.95 * .05 / N))
    print('correlation between two rivals, k 128, by angle; predicted zero near',
          round(math.degrees(math.asin(math.sqrt(.01))), 3))
    for deg in (2, 3, 4, 5, 5.5, 5.74, 6, 7, 10, 20, 45, 90):
        cdf, corr, _ = rank_cdf(128, deg); s2 = math.sin(math.radians(deg))**2
        p = rank_cdf(128, deg, rivals=1)[0]; p = 1 - p[0]
        pred = (s2 - .01)**2 / (2 * s2) * norm.pdf(norm.ppf(p))**2 / (p * (1 - p))
        print('  ', deg, '%.6f' % corr, 'predicted %.6f' % pred, 'size', size(cdf), 'first place %.4f' % cdf[0])
    print('shortlist size by k')
    for k in (32, 128, 512, 2048, 8192):
        print('  ', k, {deg: size(rank_cdf(k, deg)[0]) for deg in (5, 45, 90)})
