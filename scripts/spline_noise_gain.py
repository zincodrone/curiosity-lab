"""Average noise variance gain of spline interpolation on an endless uniform grid, and of splines with fewer knots.
CC0. NumPy and SciPy; writes no files.  Gain = mean over position of the sum of squared weights.
"""
from fractions import Fraction
from math import factorial

import numpy as np
from scipy.interpolate import BSpline, CubicSpline, make_lsq_spline, make_interp_spline

GL, GW = np.polynomial.legendre.leggauss(8)


def symbol(p):
    """Centred degree-p B-spline at 0, 1, 2, ..., as exact fractions (the values times p! are whole numbers)."""
    b = BSpline.basis_element(np.arange(p + 2) - (p + 1) / 2, extrapolate=False); return [Fraction(round(float(b(k)) * factorial(p)), factorial(p)) for k in range(p // 2 + 1)]


def gain(p):
    """(1 / 2 pi) integral of b_(2p+1) / b_p^2."""
    w = np.arange(4096) * 2 * np.pi / 4096; f = lambda q: (lambda s: float(s[0]) + sum(2 * float(v) * np.cos(k * w) for k, v in enumerate(s) if k))(symbol(q)); return float(np.mean(f(2 * p + 1) / f(p) ** 2))


def positions(n):
    """Points and weights that integrate each cell exactly for squared cubics."""
    return (np.arange(n - 1)[:, None] + (GL + 1) / 2).ravel(), np.tile(GW / 2, n - 1) / (n - 1)


if __name__ == '__main__':
    exact = (56 + 3 * np.sqrt(3)) / 70; s7 = symbol(7); cheb = [[1], [0, 1], [-1, 0, 2], [0, -3, 0, 4]]; num = [630 * sum((1 if k == 0 else 2) * v * (cheb[k][i] if i < len(cheb[k]) else 0) for k, v in enumerate(s7)) for i in range(4)]
    print('cubic values', symbol(3), ' 630 x degree-7 symbol, powers of cos:', num); rest = [num[0] - 4 * (num[2] - 4), num[1] - 4 - 4 * (num[2] - 4)]; print('divided by (cos + 2)^2: cos +', num[2] - 4, ' remainder', rest)
    print('closed form', exact, 'by quadrature', gain(3), ' degrees 1, 3, 5, 7, 9:', [round(gain(p), 6) for p in (1, 3, 5, 7, 9)])
    n = 401; x = np.arange(n); u = np.zeros(n); u[200] = 1; t, w = positions(n); print('squared area of the actual cardinal cubic on 401 points:', float((CubicSpline(x, u)(t) ** 2 @ w) * (n - 1)))
    for n in (17, 33, 65, 129, 257, 513):
        t, w = positions(n); g = [float((CubicSpline(np.arange(n), np.eye(n), bc_type=b)(t) ** 2).sum(1) @ w) for b in ('not-a-knot', 'natural')]; print('n', n, 'not-a-knot %.5f natural %.5f  excess x intervals %.4f %.4f' % (*g, *[(v - exact) * (n - 1) for v in g]))
    A = CubicSpline(np.arange(201), np.eye(201))(100 + np.linspace(0, .5, 6)); print('gain at 0, .1 ... .5 of a cell from a sample', (A ** 2).sum(1).round(4))
    print('cubic splines with a knot every m samples, n = 129 on [-1, 1]: gain, parameters / n, root expected error at noise .03 and .001')
    n = 129; x = np.linspace(-1, 1, n); i, w = positions(n); t = -1 + 2 * i / (n - 1)
    for m in (1, 2, 4, 8, 16, 32):
        if m == 1: fit = lambda Y: CubicSpline(x, Y)(t); par = n
        else: inner = x[::m][1:-1]; kn = np.r_[[x[0]] * 4, inner, [x[-1]] * 4]; par = len(kn) - 4; fit = lambda Y: make_lsq_spline(x, Y, kn, 3)(t)
        g = float((fit(np.eye(n)) ** 2).sum(1) @ w); row = []
        for f in (np.exp, lambda z: 1 / (1 + 25 * z * z)): b = float((fit(f(x)) - f(t)) ** 2 @ w); row += ['%.6f' % np.sqrt(b + s * s * g) for s in (.03, .001)]
        print('  m %2d gain %.4f  %.4f  exp %s %s  peak %s %s' % (m, g, par / n, *row))
