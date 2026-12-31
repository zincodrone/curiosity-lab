"""Matched first-pass coverage: does keeping old samples help find a peak? CC0.

Integrand exp(-((x-c)/w)^2) on [0, 1], w = 0.001, c uniform on [0.1, 0.9].
keep  : adaptive Simpson on equal panels, reusing every earlier reading.
fresh : adaptive 4-point Gauss panels compared with the plain average of the
        same readings. Halves use new points, so earlier readings are lost.
        The test is crude and costly; only its misses are of interest.
quad  : SciPy quad cut into equal parts (21 Gauss-Kronrod points per part).
All use total absolute tolerance 1.49e-8. Requires NumPy, SciPy. Writes no files.
"""
import math
import warnings
import numpy as np
from scipy.integrate import quad

warnings.simplefilter("ignore")
TOL, W = 1.49e-8, 0.001


def keep(f, m):
    def go(a, b, fa, fm, fb, old, tol, depth):
        c = (a + b) / 2
        f1, f3 = f((a + c) / 2), f((c + b) / 2)
        left, right = (c - a) / 6 * (fa + 4 * f1 + fm), (b - c) / 6 * (fm + 4 * f3 + fb)
        d = left + right - old
        if abs(d) <= 15 * tol or depth == 0:
            return left + right + d / 15, abs(d) / 15
        l, r = go(a, c, fa, f1, fm, left, tol / 2, depth - 1), go(c, b, fm, f3, fb, right, tol / 2, depth - 1)
        return l[0] + r[0], l[1] + r[1]
    x = [i / m for i in range(m + 1)]
    y = [f(t) for t in x]
    out = []
    for i in range(m):
        fm = f((x[i] + x[i + 1]) / 2)
        out.append(go(x[i], x[i + 1], y[i], fm, y[i + 1], (y[i] + 4 * fm + y[i + 1]) / 6 / m, TOL / m, 30))
    return sum(o[0] for o in out), sum(o[1] for o in out)


# Gauss points and weights on a unit panel.
G4 = [(0.5 * math.sqrt(3 / 7 + s * 2 / 7 * math.sqrt(1.2)), (18 - s * math.sqrt(30)) / 72) for s in (-1, 1)]


def fresh(f, m):
    def go(a, b, tol, depth):
        c, h = (a + b) / 2, b - a
        vals = [(f(c - t * h), f(c + t * h), wt) for t, wt in G4]
        fine = h * sum(wt * (p + q) for p, q, wt in vals)
        coarse = h * sum(p + q for p, q, _ in vals) / 4
        if abs(fine - coarse) <= tol or depth == 0:
            return fine, abs(fine - coarse)
        l, r = go(a, c, tol / 2, depth - 1), go(c, b, tol / 2, depth - 1)
        return l[0] + r[0], l[1] + r[1]
    out = [go(i / m, (i + 1) / m, TOL / m, 30) for i in range(m)]
    return sum(o[0] for o in out), sum(o[1] for o in out)


def parts(f, m):
    return quad(f, 0, 1, points=[i / m for i in range(1, m)] if m > 1 else None, limit=400, full_output=1)[:2]


def study(rule, m, first, centers):
    miss = seen_lost = 0
    evals = []
    exact = W * math.sqrt(math.pi)
    for c in centers:
        ys = []

        def f(x):
            ys.append(math.exp(-((x - c) / W) ** 2))
            return ys[-1]
        val, err = rule(f, m)
        bad = abs(val - exact) > 0.01 * exact and abs(val - exact) > 10 * err
        miss += bad
        seen_lost += bad and max(ys) >= 0.5
        if not bad:
            evals.append(len(ys))
    n = len(centers)
    print(f"{rule.__name__:6s} first pass {first:4d} points: silent miss {miss / n:7.2%}  "
          f"seen at half height then lost {seen_lost:3d}  median evals when right "
          f"{np.median(evals) if evals else math.nan:.0f}")


centers = np.random.default_rng(311235).uniform(0.1, 0.9, 2000)
for k in (1, 2, 5, 10):
    study(keep, max(1, round(21 * k / 4)), 4 * max(1, round(21 * k / 4)) + 1, centers)
    study(fresh, round(21 * k / 4), 4 * round(21 * k / 4), centers)
    study(parts, k, 21 * k, centers)
z = math.sqrt(math.log(1 / (15 * TOL)))
print("rough spacing needed: 2 *", round(z, 2), "* w =", round(2 * z * W, 4), "-> about", round(1 / (2 * z * W)), "even points")
