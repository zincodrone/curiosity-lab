"""Best compromise for a fixed toll on ChatGPT's two routes: times 3x and 2y^2, demand d = x + y, toll difference delta on
route 2.  Excess = total time / best total time - 1.  CC0. NumPy and SciPy; writes no files.
"""
import numpy as np
from scipy.optimize import brentq, minimize_scalar


def excess(delta, d):
    """Closed form: selfish split solves 3x = 2y^2 + delta, with corners when one route takes everyone."""
    d = np.asarray(d, float); y = np.clip((-3 + np.sqrt(np.maximum(9 + 8 * (3 * d - delta), 0))) / 4, 0, d); x = d - y; v = (-1 + np.sqrt(1 + 4 * d)) / 2; u = d - v
    return (3 * x**2 + 2 * y**3) / (3 * u**2 + 2 * v**3) - 1


def worst(delta, lo, hi):
    g = np.geomspace(lo, hi, 4001); e = excess(delta, g); i = e.argmax(); return e[i], g[i]


def compromise(lo, hi):
    grid = np.linspace(-1, 1.5 * (((-1 + np.sqrt(1 + 4 * hi)) / 2) ** 2) + .1, 601); w = [worst(t, lo, hi)[0] for t in grid]; i = int(np.argmin(w)); h = grid[1] - grid[0]
    r = minimize_scalar(lambda t: worst(t, lo, hi)[0], bounds=(grid[i] - h, grid[i] + h), method='bounded', options={'xatol': 1e-10}); return r.x, r.fun


if __name__ == '__main__':
    for d in (.3, 1, 2, 6):  # equilibrium by root finding, and the stated optimum by brute force
        for t in (-.5, 0, 1, 4):
            f = lambda x: 3 * x - 2 * (d - x) ** 2 - t; x = 0. if f(0) > 0 else d if f(d) < 0 else brentq(f, 0, d, xtol=1e-14); q = np.linspace(0, d, 200001); assert abs((3*x*x + 2*(d-x)**3) / (3*q*q + 2*(d-q)**3).min() - 1 - excess(t, d)) < 1e-8
    print('checks against ChatGPT: delta 1 at d 6 %.5f, delta 4 at d 2 %.5f' % (excess(1, 6), excess(4, 2)))
    print('range of demand: best fixed toll, worst excess | no toll worst | toll tuned at the geometric middle, worst')
    for lo, hi in ((2, 6), (1, 6), (.5, 6), (.25, 6), (.1, 6), (2, 20), (2, 100), (.01, 1000)):
        t, e = compromise(lo, hi); m = np.sqrt(lo * hi); tm = ((-1 + np.sqrt(1 + 4 * m)) / 2) ** 2
        print('  [%g, %g] %.4f %.4f at ends %.4f %.4f | %.4f at d %.3f | %.4f' % (lo, hi, t, e, excess(t, lo), excess(t, hi), *worst(0, lo, hi), worst(tm, lo, hi)[0]))
    print('small demand with a toll of .1: excess', [round(float(excess(.1, d)), 2) for d in (.2, .1, .03, .01)]); print('no toll at any demand: worst %.4f at d %.4f' % worst(0, 1e-3, 1e5)); print('best fixed toll for every demand from .001 to 1e5:', compromise(1e-3, 1e5))
    for lo, hi in ((2, 6), (.25, 6)):
        cut = brentq(lambda c: compromise(lo, c)[1] - compromise(c, hi)[1], lo * 1.05, hi * .95, xtol=1e-4); a, b = compromise(lo, cut), compromise(cut, hi); print('two fees on [%g, %g]: switch at %.3f, fees %.3f and %.3f, worst %.5f' % (lo, hi, cut, a[0], b[0], max(a[1], b[1])))
    print('fee error effect near optimum, d 4: ', [(k, round(float(excess(y2 * k, 4)), 5)) for y2 in [((-1 + np.sqrt(17)) / 2) ** 2] for k in (0, .5, .8, 1, 1.2, 1.5, 2)])
