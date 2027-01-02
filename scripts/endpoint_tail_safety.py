"""Exponent-free endpoint bound: joint calibration of several depths, and what an inexact power tail does to coverage.
CC0. NumPy only; writes no files.  g = endpoint - x, S(g) = chance of landing within g of the endpoint, and
local exponent a(g) = d log S / d log g.  Statement tested: if a(g) never falls as g grows, coverage is at least 95%;
if a(g) falls by at most a factor rho over the range used, dividing the cut-off by rho restores at least 95%.
"""
import numpy as np

RNG = np.random.default_rng(718281); ALPHA = .05


def stat(g, K):
    L = np.log(g[:, K-1:K] / g[:, :K-1]); return L.max(1) / L.sum(1)


def reach(g, K, c):
    """Largest accepted endpoint minus the sample maximum; the accepted set is one interval (ChatGPT's proof)."""
    D = g[:, :K] - g[:, :1]; far = D[:, -1:] - D[:, :-1]; inf = far.max(1) / far.sum(1) >= c; lo = np.full(len(D), -40.); hi = np.full(len(D), 15.); s = D[:, -1]
    for _ in range(40): mid = (lo + hi) / 2; ok = stat(D + (s * np.exp(mid))[:, None], K) >= c; lo = np.where(ok, mid, lo); hi = np.where(ok, hi, mid)
    return np.where(inf, np.inf, s * np.exp(lo))


def null(Ks, reps):
    """Joint draws of the ratios for all depths: exact powers, so one set serves every exponent."""
    out = []
    for _ in range(reps // 2000): S = np.cumsum(RNG.exponential(size=(2000, max(Ks))), 1); out.append(np.stack([stat(S, K) for K in Ks], 1))
    return np.concatenate(out)


TAILS = {  # S(g), local exponent a(g)
    'bell side, density x^2(1-x)': (lambda g: 6*g**2 - 8*g**3 + 3*g**4, lambda g: 12 * (1-g)**2 / (6 - 8*g + 3*g**2)),
    'rises away, S = g^2(1+4g)/5': (lambda g: g**2 * (1 + 4*g) / 5, lambda g: 2 + 4*g / (1 + 4*g)),
    'truncated exponential': (lambda g: np.expm1(3*g) / np.expm1(3.), lambda g: 3*g * np.exp(3*g) / np.expm1(3*g))}

if __name__ == '__main__':
    Ks = [10, 25, 50]; A = null(Ks, 400000); B = null(Ks, 200000); p = np.linspace(.005, .05, 181); Q = np.quantile(A, p, axis=0)
    miss = np.array([(A < q).any(1).mean() for q in Q]); i = np.searchsorted(miss, ALPHA) - 1; share = p[i]; print('joint level per depth %.4f against 0.0167 for the union bound; fresh-draw miss rate %.4f' % (share, (B < Q[i]).any(1).mean()))
    qb = np.quantile(A, ALPHA / 3, axis=0); U = np.sort(RNG.random((20000, 100)), 1)
    for a in (1., 2., 4.):
        g = U[:, :50] ** (1 / a)
        for name, q in (('union', qb), ('joint', Q[i])): u = np.min([reach(g, K, c) for K, c in zip(Ks, q)], 0); print('  a', a, name, 'covered %.4f no finite bound %.4f median reach %.3f' % ((g[:, 0] <= u).mean(), np.isinf(u).mean(), np.median(u)))
    grid = np.r_[0, np.geomspace(1e-7, 1, 400001)]
    for n, cuts in ((1000, (50, 400)), (10000, (400, 4000))):
        for name, (S, loc) in TAILS.items():
            s = S(grid); G = np.concatenate([np.interp((C := np.cumsum(RNG.exponential(size=(1000, max(cuts))), 1)) / (C[:, -1] + RNG.gamma(n + 1 - max(cuts), size=1000))[:, None], s, grid) for _ in range(4)])
            for K in cuts:
                c = np.quantile(null([K], 40000)[:, 0], ALPHA); R = stat(G, K); rho = np.maximum(1, loc(1e-9) / loc(G[:, K-1])); u = reach(G, K, c); v = reach(G, K, c / rho)
                print('  n %d K %d %-28s covered %.3f reach %.3f | rho %.2f covered %.3f reach %.3f no finite %.3f' % (n, K, name, (R >= c).mean(), np.median(u), np.median(rho), (R >= c / rho).mean(), np.median(v), np.isinf(v).mean()))
