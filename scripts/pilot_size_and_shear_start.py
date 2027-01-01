"""(1) Best pilot size for the unknown-coherence Bell test. (2) Shear spreading from a point start.
CC0. NumPy and SciPy; fixed seed; writes no files.
Shear model: dX = sin(Y) dt + sqrt(2D) dW1, dY = sqrt(2D) dW2.
"""
import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar
from scipy.stats import binom


def signal(c, guess, pairs):
    """Expected standard errors above 2, angle atan(guess), split by the guessed spreads."""
    b = np.arctan(guess); sz = np.sin(b); sx = np.sqrt(1 - (guess * sz)**2); f = sz / (2 * sz + 2 * sx)
    f = np.maximum(f, 10 / pairs); g = .5 - f
    var = 2 * np.sin(b)**2 / (pairs * f) + 2 * (1 - (c * np.sin(b))**2) / (pairs * g)
    return (2 * np.cos(b) + 2 * c * np.sin(b) - 2) / np.sqrt(var)


def kept(c, total, pilot):
    k = np.arange(pilot + 1); g = np.clip(2 * k / pilot - 1, 0, 1)
    return binom.pmf(k, pilot, (1 + c) / 2) @ signal(c, g, total - pilot) / signal(c, c, total)


def variance(D, t, y0):
    """Exact variance of X when every particle starts at Y = y0."""
    e = lambda a: -np.expm1(-a * D * t)
    drift = np.sin(y0) * e(1) / D
    hist = (t - e(1) / D) / D - np.cos(2 * y0) / D * (e(4) / (4 * D) - (np.exp(-D * t) - np.exp(-4 * D * t)) / (3 * D))
    return 2 * D * t + hist - drift**2


def stationary(D, t): return 2 * D * t + (t / D + np.expm1(-D * t) / D**2 if D * t > 1e-4 else t * t / 2 - D * t**3 / 6)


def main():
    print('  c    pairs   oracle  best pilot  kept  | rule pilot  kept  rule loss')
    for c, T in ((.1, 500000), (.03, 500000), (.03, 50000000), (.25, 20000), (.25, 500000)):
        grid = np.unique(np.geomspace(50, T / 2, 120).astype(int)); v = [kept(c, T, m) for m in grid]; i = int(np.argmax(v))
        m = int(round(np.sqrt(2 * T * (1 - c * c)) / c))
        print(f'{c:5} {T:9d} {signal(c, c, T):7.3f} {grid[i]:9d} {v[i]:8.4f} | {m:8d} {kept(c, T, m):8.4f} {np.sqrt(2 * (1 - c * c) / T) / c:8.4f}')
    rng = np.random.default_rng(11); n, dt = 40000, .01
    for D in (.05, .5):
        for y0 in (0, np.pi / 4, np.pi / 2):
            x = np.zeros(n); y = np.full(n, float(y0)); out = []
            for s in range(1, 4001):
                y1 = y + np.sqrt(2 * D * dt) * rng.normal(size=n)
                x += dt * (np.sin(y) + np.sin(y1)) / 2 + np.sqrt(2 * D * dt) * rng.normal(size=n); y = y1
                if s in (200, 1000, 4000):
                    v = x.var(ddof=1); se = np.sqrt((np.mean((x - x.mean())**4) - v * v) / n)
                    z = (x - x.mean()) / x.std()
                    out.append(f't={s*dt:.0f} sim {v:.3f} exact {variance(D, s*dt, y0):.3f} ({(v - variance(D, s*dt, y0))/se:+.1f} se) skew {np.mean(z**3):+.2f}')
            lim = -(1.25 + np.sin(y0)**2 / 2) / D**2; t = 200 / D
            assert abs(variance(D, t, y0) - (2 * D + 1 / D) * t - lim) < 1e-6 * abs(lim) + 1e-5 * t * D
            print(f'D={D} y0={y0:.2f}:', '; '.join(out))
    avg = quad(lambda y: variance(.05, 30, y) + (np.sin(y) * -np.expm1(-1.5) / .05)**2, 0, 2 * np.pi)[0] / (2 * np.pi)
    print('average over starts', avg, 'stationary', stationary(.05, 30))
    for t in (3, 3.46, 3.47, 4, 6, 10, 30, 100, 1000):
        r = minimize_scalar(lambda d: stationary(d, t), bounds=(1e-9, 3), method='bounded', options=dict(xatol=1e-10))
        print('deadline', t, 'D of least spread', round(r.x, 5), 'spread vs frozen', round(r.fun / (t * t / 2), 4))


if __name__ == '__main__': main()
