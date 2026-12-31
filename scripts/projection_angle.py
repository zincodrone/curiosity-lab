"""How the angle between two near-tied neighbours changes random-projection
flips. CC0. NumPy and SciPy; prints results; writes no files.
Query 0, candidates a (length 1) and b (length R = 1 + gap) at angle t.
Exact flip chance: P(F(k,k) < exp(-2 u)), sinh(u) = (R - 1/R) / (2 sin t).
"""
import math
import numpy as np
from scipy.stats import f, norm


def exact(k, gap, deg):
    s = math.sin(math.radians(deg)); R = 1 + gap
    if deg % 180 == 0: return 0.0
    u = math.asinh((R - 1 / R) / (2 * s))
    return float(f.cdf(math.exp(-2 * u), k, k))


def pairs(k, gap, rng, angles, trials):
    R = 1 + gap; out = {d: np.zeros(3) for d in angles}
    for _ in range(trials // 2000):
        g = rng.normal(size=(2, 2000, k)) / math.sqrt(k)
        aa, cc, ac = (g[0]**2).sum(1), (g[1]**2).sum(1), (g[0] * g[1]).sum(1)
        for d in angles:
            c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
            if d == 0: s = 0.0
            bb = R*R * (c*c*aa + 2*c*s*ac + s*s*cc)
            ab = R * (c*aa + s*ac)
            true = 1 + R*R - 2*R*c
            q = np.stack([aa, bb / R**2, (aa + bb - 2*ab) / true])
            good = np.all((q >= .81) & (q <= 1.21), axis=0)
            flip = bb < aa * (1 - 1e-12)
            out[d] += [flip.sum(), good.sum(), (flip & good).sum()]
    return out


def crowd(k, gap, deg, m, rng, trials):
    """m rivals at the same angle from a, in mutually orthogonal extra directions."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); lost = 0
    for _ in range(trials // 200):
        a = rng.normal(size=(200, 1, k)); e = rng.normal(size=(200, m, k))
        b = (1 + gap) * (c * a + s * e)
        lost += ((b**2).sum(2).min(1) < (a[:, 0]**2).sum(1)).sum()
    return lost / trials


if __name__ == '__main__':
    rng = np.random.default_rng(545); N = 200000; angles = (0, 5, 45, 90, 135, 180)
    for k in (32, 128):
        res = pairs(k, .01, rng, angles, N)
        for d in angles:
            p = exact(k, .01, d); fl, go, bo = res[d]
            se = math.sqrt(max(p * (1 - p), 1e-12) / N)
            s = math.sin(math.radians(d))
            print(f'k {k:3d} angle {d:3d} exact {p:.6f} sim {fl/N:.5f} z {(fl/N-p)/se if p else 0:5.2f}'
                  f'  normal approx {norm.cdf(-math.sqrt(k)*.01/s) if p else 0:.4f}'
                  f'  all three kept {go/N:.4f}  flips among those {bo/go:.4f}')
    print('k needed for a 5% flip chance at 1% gap:')
    for d in (1, 5, 45, 90):
        lo, hi = 1, 10**6
        while lo < hi:
            m = (lo + hi) // 2
            if exact(m, .01, d) <= .05: hi = m
            else: lo = m + 1
        print('  angle', d, 'k', lo, 'rule (1.645 sin/gap)^2', round((1.645*math.sin(math.radians(d))/.01)**2))
    for d in (5, 90):
        print('crowd k=128 angle', d, {m: crowd(128, .01, d, m, rng, 10000) for m in (1, 10, 100)})
