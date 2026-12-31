"""Sharpest odd step polynomial with no overshoot, by Remez exchange. CC0.

p(s) = s*q(s^2) has degree 2N-1 in s = sin x. Best uniform approximation of 1 on
[a, 1] with error E, divided by 1+E, satisfies p <= 1 and p >= 1-tol there when
E = tol/(2-tol). Bisection on a then gives the settling point x_s = asin(a).
At each stage N+1 alternating errors bound the best E from below and the largest
error bounds it from above. Requires NumPy. Prints results; writes no files.
"""
import math
import numpy as np


class Odd:
    """p(s) = s*q(s^2), q given by barycentric interpolation at nodes u."""

    def __init__(self, s, vals):
        self.u, self.q = s * s, vals / s
        d = 4 * (self.u[:, None] - self.u[None, :])
        np.fill_diagonal(d, 1)
        logw = -np.log(np.abs(d)).sum(1)
        self.w = np.exp(logw - logw.max()) * np.sign(d).prod(1)

    def __call__(self, s):
        d = (s * s)[:, None] - self.u[None, :]
        hit = d == 0
        d[hit] = 1
        c = self.w / d
        out = (c @ self.q) / c.sum(1)
        r, k = np.nonzero(hit)
        out[r] = self.q[k]
        return s * out


def remez(n, a, per=60):
    # Work in x (s = sin x), where the ripple is nearly evenly spaced.
    xa = math.asin(a)
    # Start from Chebyshev points in u = s^2.
    x = np.arcsin(np.sqrt(a * a + (1 - a * a) * (1 - np.cos(np.linspace(0, math.pi, n + 1))) / 2))
    x[0], x[-1] = xa, math.pi / 2
    alt = (-1.0) ** np.arange(n + 1)
    grid = np.linspace(xa, math.pi / 2, per * n + 1)
    for _ in range(60):
        s = np.sin(x)
        w = Odd(s, np.ones(n + 1)).w / s
        e = w.sum() / (w * alt).sum()          # levelled error at N+1 nodes
        p = Odd(s, 1 - e * alt)
        err = p(np.sin(grid)) - 1
        # One extremum per sign run, refined by parabolas in x of shrinking size.
        cut = np.nonzero(np.diff(np.sign(err)))[0] + 1
        runs = np.split(np.arange(len(grid)), cut)
        i = np.array([r[np.argmax(np.abs(err[r]))] for r in runs])
        new, h = grid[i], grid[1] - grid[0]
        inside = (i > 0) & (i < len(grid) - 1)
        for _ in range(4):
            l, m, r = (p(np.sin(new + k * h)) for k in (-1, 0, 1))
            den = l - 2 * m + r
            move = np.where(inside & (den != 0), 0.5 * (l - r) / np.where(den == 0, 1, den), 0)
            new = np.clip(new + np.clip(move, -1, 1) * h, xa, math.pi / 2)
            h /= 5
        assert len(new) == n + 1, (len(new), n)
        worst = np.abs(p(np.sin(new)) - 1).max()
        x = new
        if worst / abs(e) - 1 < 1e-10:
            break
    return abs(e), worst, p


def settling(n, tol):
    goal = tol / (2 - tol)
    lo, hi = 0.3 / n, 12.0 / n
    for _ in range(45):
        m = (lo + hi) / 2
        if remez(n, math.sin(m))[1] > goal:
            lo = m
        else:
            hi = m
    return hi


def report(n, tol):
    xs = settling(n, tol)
    e, worst, p = remez(n, math.sin(xs))
    near = np.linspace(0, xs, 4001)[1:]
    far = np.linspace(xs, math.pi / 2, 400 * n + 1)
    f = lambda x: p(np.sin(x)) / (1 + worst)
    viol = max(f(near).max() - 1, -1 - f(near).min(), f(far).max() - 1, (1 - tol) - f(far).min())
    return xs, worst / e - 1, viol


print("A is twice the extrapolated limit, as in Eremenko-Yuditskii, E*sqrt(A)*exp(A) -> sqrt(2/pi) =",
      round(math.sqrt(2 / math.pi), 5))
for tol in (0.2, 0.1, 0.05, 0.02, 1e-3, 1e-5):
    prev = None
    for n in ((8, 16, 32, 64, 128) if tol == 0.2 else (32, 64, 128)):
        xs, gap, viol = report(n, tol)
        c = (n - 0.5) * xs
        rich = None if prev is None else (4 * c - prev) / 3
        print(f"tol {tol} N={n}: N*xs={n * xs:.8f} (N-1/2)*xs={c:.8f} extrapolated "
              f"{'-' if rich is None else format(rich, '.7f')}  bound gap {gap:.0e}  largest violation {viol:.0e}")
        prev = c
    e, big_a = tol / (2 - tol), 2 * rich
    print(f"   E*sqrt(A)*exp(A) = {e * math.sqrt(big_a) * math.exp(big_a):.5f}")
