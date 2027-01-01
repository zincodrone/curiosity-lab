"""A population can show a perfectly constant failure rate while every member wears out.
CC0. NumPy and SciPy; fixed seed; writes no files.
Member hazard g * H'(t) with fixed g ~ Gamma(shape a, rate 1); population survival (1 + H(t))^(-a).
"""
import numpy as np
from scipy.stats import kendalltau, kstest


def main(a=2., b=.5, n=400000):
    rng = np.random.default_rng(91)
    draw = lambda g: np.log1p(rng.exponential(size=g.shape) / g) / b          # H = exp(bt) - 1
    g = rng.gamma(a, size=n); t = draw(g)
    print('exponential wear: KS distance from Exponential(rate ab)', round(kstest(t, 'expon', args=(0, 1 / (a * b))).statistic, 5), 'noise scale', round(1.36 / n**.5, 5))
    for age in (0, 1, 2, 4):
        s = t > age
        print(f'  age {age}: fail within 0.1: {np.mean(t[s] < age + .1):.4f} predicted {-np.expm1(-a*b*.1):.4f}; mean g {g[s].mean():.4f} predicted {a*np.exp(-b*age):.4f}; '
              f'mean current member hazard {np.mean(g[s]*b*np.exp(b*age)):.4f}')
    for k in (1.5, 2, 3):                                                       # H = t^k
        u = (rng.exponential(size=n) / g)**(1 / k); peak = (k - 1)**(1 / k); w = .1; row = []
        for c in (peak / 2, peak, 2 * peak, 4 * peak):
            lo, hi = c - w / 2, c + w / 2; m = np.sum(u > lo); q = np.sum((u > lo) & (u <= hi)); row.append((round(-np.log1p(-q / m) / w, 4), round(a * k * c**(k-1) / (1 + c**k), 4)))
        print(f'power wear k={k}: peak at {peak:.3f}; (measured, predicted) hazard at peak times 1/2, 1, 2, 4:', row)
    pair = lambda n, shared: (lambda g, h: (draw(g), draw(g if shared else h)))(rng.gamma(a, size=n), rng.gamma(a, size=n))
    print('pairs sharing g: Kendall tau', round(kendalltau(*pair(200000, True)).statistic, 4), 'predicted', 1 / (1 + 2 * a))
    for m in (50, 100, 200):
        p = [[kendalltau(*pair(m, s)).pvalue < .05 for _ in range(2000)] for s in (False, True)]
        print('pairs', m, 'flagged without sharing', np.mean(p[0]), 'with sharing', np.mean(p[1]))


if __name__ == '__main__': main()
