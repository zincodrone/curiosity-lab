"""How high a polynomial degree can least squares use on equally spaced points, and what a few moved points buy.
CC0. NumPy only; writes no files.  Noise gain at t = variance of the fitted value / variance of one reading, on [-1, 1].
"""
import numpy as np
from numpy.polynomial.chebyshev import chebvander

T = np.cos(np.linspace(0, np.pi, 4001)); GX, GW = np.polynomial.legendre.leggauss(400)


def gain(x, d):
    """Average gain over the interval and the largest gain (attained at or near an end)."""
    R = np.linalg.qr(chebvander(x, d), mode='r'); f = lambda t: (np.linalg.solve(R.T, chebvander(t, d).T) ** 2).sum(0); return float(f(GX) @ GW / 2), float(f(T).max())


def moved(n, k, d, reach):
    """n readings: k at each end squeezed in, spaced like Chebyshev points over the outer 'reach', the rest equally spaced."""
    if k == 0: return np.linspace(-1, 1, n)
    edge = 1 - reach * (1 - np.cos(np.pi / 2 * np.arange(k) / k)); return np.sort(np.r_[-edge, edge, np.linspace(-1 + reach, 1 - reach, n - 2 * k)])


if __name__ == '__main__':
    print('equally spaced: average gain x n / (d + 1), by n and d^2 / n'); ratios = (.5, 1, 2, 4, 8, 16)
    for n in (65, 129, 257, 513, 1025, 2049):
        row = []
        for r in ratios: d = int(round(np.sqrt(r * n))); row.append('d%3d %9.3g max %9.3g' % (d, *[g * n / (d + 1) for g in gain(np.linspace(-1, 1, n), d)]) if d < n - 1 else '-'); 
        print('  n', n, ' | '.join(row))
    print('largest degree whose average gain stays below 1, and whose largest gain stays below 1:')
    for n in (17, 33, 65, 129, 257, 513, 1025, 2049):
        x = np.linspace(-1, 1, n); a = b = 0
        for d in range(1, n - 1):
            g = gain(x, d); a = d if g[0] < 1 and a == d - 1 else a; b = d if g[1] < 1 and b == d - 1 else b
            if g[0] > 1e3: break
        print('  n', n, 'average', a, '%.2f root n' % (a / np.sqrt(n)), ' largest', b, '%.2f root n' % (b / np.sqrt(n)))
    n, d = 65, 32; print('n 65, degree 32, 0.03 noise: equally spaced', gain(np.linspace(-1, 1, n), d), 'noise error %.4f' % (.03 * np.sqrt(gain(np.linspace(-1, 1, n), d)[0])), ' Chebyshev points', gain(np.cos(np.pi * (np.arange(n) + .5) / n), d))
    for k in (1, 2, 3, 4, 5, 6, 8, 10, 12):
        best = min((gain(moved(n, k, d, r), d), r) for r in np.linspace(.01, .5, 99)); print('  readings placed at each end', k, 'best reach %.3f' % best[1], 'average gain %.3f largest %.3g  noise error %.4f' % (*best[0], .03 * np.sqrt(best[0][0])))
    y = lambda x: 1 / (1 + 25 * x * x); x0 = np.linspace(-1, 1, n)
    for name, x in (('equal', x0), ('4 at each end', min(((gain(moved(n, 4, d, r), d), r) for r in np.linspace(.01, .5, 99)))[1]),):
        x = x if np.ndim(x) else moved(n, 4, d, x); c = np.linalg.lstsq(chebvander(x, d), y(x), rcond=None)[0]; b = float(((chebvander(GX, d) @ c - y(GX)) ** 2) @ GW / 2); print('  peak,', name, 'bias %.5f total at noise .03 %.4f' % (np.sqrt(b), np.sqrt(b + 9e-4 * gain(x, d)[0])))
    print('repeat the two end readings instead (n - 2m equally spaced, ends measured 1 + m times), degree 32, n 65:')
    for m in (1, 2, 4): print('  m', m, 'average %.3f largest %.3g' % gain(np.r_[np.linspace(-1, 1, n - 2 * m), [-1, 1] * m], d))
    print('degree about half of n: equal spacing, then k readings squeezed in at each end (best reach on a fine scale)')
    for n, d in ((33, 16), (65, 32), (129, 64), (257, 128), (65, 44)):
        row = ['equal %.3g / %.3g' % gain(np.linspace(-1, 1, n), d)]
        for k in (1, 2, 3, 4, 6, 8): g, r = min((gain(moved(n, k, d, r), d), r) for r in np.geomspace(5e-4, .4, 60)); row.append('k%d %.3f / %.3g at %.4f' % (k, *g, r))
        print('  n %d d %d parameters/n %.3f | ' % (n, d, (d + 1) / n) + ' | '.join(row))
