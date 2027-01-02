"""Turns ChatGPT's integral statistic H(largest) / sum H into an actual upper bound for the endpoint and measures its reach.
CC0. NumPy and SciPy; writes no files.  H(z) = integral_0^z exp(eta (1 - exp(-s))) ds, eta = assumed limit on how fast
the log of the local exponent falls per unit of g / g_K.  Here eta and rho are computed from the true tail.
"""
import numpy as np
from scipy.special import expi

RNG = np.random.default_rng(161803); ALPHA = .05


def H(z, eta):
    return np.where(z < 1e-4, z + eta * z * z / 2, np.exp(eta) * (expi(-eta) - expi(-eta * np.exp(-z))))


def stat(D, t, eta=None):
    g = D + t[:, None]; L = np.log1p((D[:, -1:] - D[:, :-1]) / g[:, :-1]); L = L if eta is None else H(L, eta[:, None]); return L[:, 0] / L.sum(1)


def reach(D, c, eta=None):
    """c may differ by sample.  Assumes the accepted trial endpoints form one interval (argued in the note, checked below)."""
    far = D[:, -1:] - D[:, :-1]; inf = far[:, 0] / far.sum(1) >= c; lo = np.full(len(D), -35.); hi = np.full(len(D), 12.); s = D[:, -1]
    for _ in range(32): mid = (lo + hi) / 2; ok = stat(D, s * np.exp(mid), eta) >= c; lo = np.where(ok, mid, lo); hi = np.where(ok, hi, mid)
    return np.where(inf, np.inf, s * np.exp(lo))


def cutoff(d):
    r = np.concatenate([(lambda e: e.max(1) / e.sum(1))(RNG.exponential(size=(2000, d))) for _ in range(50 if d > 1000 else 150)]); return np.quantile(r, ALPHA)


TAILS = {  # S, local exponent a, steepness -d log a / dg (rising in g for both)
    'S = g^2 exp(1-g)': (lambda g: g**2 * np.exp(1-g), lambda g: 2 - g, lambda g: 1 / (2 - g)),
    'density x^2(1-x)': (lambda g: 6*g**2 - 8*g**3 + 3*g**4, lambda g: 12*(1-g)**2 / (6 - 8*g + 3*g**2), lambda g: 2/(1-g) - (8 - 6*g)/(6 - 8*g + 3*g**2))}

if __name__ == '__main__':
    z = np.geomspace(1e-3, 30, 4000)
    for eta in (.01, .1, 1., 3., 10.):
        psi = np.exp(eta * (1 - np.exp(-z))) * -np.expm1(-z) / (H(z, eta) * np.exp(-z)); assert (np.diff(np.log(psi)) > 0).all()
    print('key function rises for every eta tried'); grid = np.r_[0, np.geomspace(1e-7, 1 - 1e-9, 400001)]; x = np.linspace(0, .99, 1000); assert all((np.diff(t[2](x)) > 0).all() for t in TAILS.values())
    for n, K, reps in ((100, 50, 4000), (1000, 50, 4000), (1000, 400, 4000), (10000, 400, 4000), (10000, 4000, 800)):
        c = cutoff(K - 1)
        for name, (S, a, steep) in TAILS.items():
            C = np.cumsum(RNG.exponential(size=(reps, K)), 1); g = np.interp(C / (C[:, -1] + RNG.gamma(n + 1 - K, size=reps))[:, None], S(grid), grid); D = g - g[:, :1]; gK = g[:, -1]; eta = steep(gK) * gK; rho = a(0.) / a(gK)
            print('n %d K %d %s: eta %.3f rho %.3f' % (n, K, name, np.median(eta), np.median(rho)))
            for lab, cc, e in (('plain', np.full(reps, c), None), ('cut-off / rho', c / rho, None), ('cut-off / exp(eta)', c / np.exp(eta), None), ('integral', np.full(reps, c), eta)):
                u = reach(D, cc, e); print('   %-19s covered %.3f  no finite bound %.3f  typical reach %.4f' % (lab, (g[:, 0] <= u).mean(), np.isinf(u).mean(), np.median(u)))
            m = D[:200]; r = np.array([stat(m, m[:, -1] * q, eta[:200]) for q in np.geomspace(1e-6, 1e4, 40)]); assert (np.diff(r, axis=0) < 1e-12).all()
