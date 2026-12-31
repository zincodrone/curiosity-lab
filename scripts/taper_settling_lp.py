"""How sharp can a band-limited step be without overshoot? CC0.

Target: sign(sin x). Approximations: sum over odd m <= 2N-1 of b_m sin(m x).
"Settling point": smallest x_s with 1-tol <= S(x) <= 1 for all x in [x_s, pi/2].
Three fixed tapers are compared with the best coefficients found by a linear
program. Requires NumPy and SciPy. Prints results; writes no files.
"""
import math
import numpy as np
from scipy.optimize import linprog


def basis(x, n):
    return np.sin(np.outer(x, np.arange(1, 2 * n, 2)))


def tapers(n):
    m = np.arange(1, 2 * n, 2)
    t, step = m / (2 * n), 4 / (math.pi * m)
    a = math.pi / (2 * n + 1)  # Fejer-Korovkin (Jackson) weights, degree 2n-1
    k = 2 * n + 1
    fk = ((k - m) * np.cos(m * a) + np.sin(m * a) / np.tan(a)) / k
    return {"plain": step, "Lanczos": step * np.sinc(t), "Fejer": step * (1 - t),
            "Fejer-Korovkin": step * fk}


def settle(b, n, tol, grid):
    s = basis(grid, n) @ b
    bad = np.nonzero(s < 1 - tol)[0]
    return grid[bad[-1] + 1] if bad[-1] + 1 < len(grid) else math.nan  # never settles


def best(n, tol, density=40):
    """Bisect on x_s; each step asks an LP for the smallest worst violation."""
    m_count = n  # number of odd terms
    full = np.linspace(0, math.pi / 2, density * n + 1)[1:]
    top = basis(full, n)

    def violation(xs):
        x = np.linspace(xs, math.pi / 2, density * n)
        low = basis(x, n)
        # S <= 1 + e and S >= -1 - e on (0, pi/2]; S >= 1 - tol - e past xs.
        a = np.vstack((top, -top, -low))
        a = np.hstack((a, -np.ones((len(a), 1))))
        rhs = np.concatenate((np.ones(len(top)), np.ones(len(top)), -(1 - tol) * np.ones(len(low))))
        c = np.zeros(m_count + 1)
        c[-1] = 1
        r = linprog(c, A_ub=a, b_ub=rhs, bounds=[(None, None)] * m_count + [(-1, None)], method="highs")
        assert r.status == 0, r.message
        return r.x[-1], r.x[:-1]

    lo, hi = 0.05 / n, math.pi / 2
    coef = None
    for _ in range(22):
        mid = (lo + hi) / 2
        e, b = violation(mid)
        if e <= 1e-9:
            hi, coef = mid, b
        else:
            lo = mid
    return hi, coef


for n in (8, 16, 32):
    grid = np.linspace(0, math.pi / 2, 200001)[1:]
    print(f"N={n}")
    for name, b in tapers(n).items():
        s = basis(grid, n) @ b
        w = 2 * grid[np.argmax(s >= 0.8)]
        row = [n * settle(b, n, tol, grid) for tol in (0.2, 0.1, 0.05, 0.02)]
        print(f"  {name:15s} max {s.max():.6f}  N*width(10-90) {n * w:.4f}  "
              "N*settle " + " ".join(f"{r:.4f}" for r in row))
    out = []
    for tol in (0.2, 0.1, 0.05, 0.02):
        xs, b = best(n, tol)
        s = basis(grid, n) @ b
        past = s[grid >= xs]
        out.append(f"{n * xs:.4f}")
        assert s.max() < 1 + 2e-3 and past.min() > 1 - tol - 2e-3, (s.max(), past.min())
    print("  best (LP)" + " " * 47 + " ".join(out))
