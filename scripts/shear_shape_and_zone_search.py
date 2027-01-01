"""(1) Late shape of a sheared cloud. (2) How much correlation zoning can find in pure noise.
CC0. NumPy and SciPy; fixed seeds; writes no files.
"""
from itertools import product
import numpy as np
from scipy.linalg import expm
from scipy.stats import t as student


def cumulants(D, t, y0, modes=24, points=32):
    """Cumulants of X from log E exp(h X) on a small complex circle (no moment equations)."""
    k = np.arange(-modes, modes + 1); up = np.eye(len(k), k=-1); down = np.eye(len(k), k=1)
    A = 2 * D + 1 / D; r = min(.1 * D, .35 / np.sqrt(A * t)); vals = []
    for h in r * np.exp(2j * np.pi * np.arange(points) / points):
        m = np.diag(D * h * h - D * k * k + 0j) + h * (up - down) / 2j      # acts on exp(iky) coefficients
        u = expm(m * t)[:, modes]; vals.append(u @ np.exp(1j * k * y0))
    logm = np.log(np.array(vals)); c = np.fft.fft(logm) / points
    f = np.cumprod(np.r_[1, np.arange(1, 7)])
    return [float((c[n] / r**n * f[n]).real) for n in range(1, 5)]


def splits(r0, r1, c0, c1, depth):
    if not depth: return {frozenset([(r0, r1, c0, c1)])}
    r, c = (r0 + r1) // 2, (c0 + c1) // 2; out = set()
    for p, q in (((r0, r, c0, c1), (r, r1, c0, c1)), ((r0, r1, c0, c), (r0, r1, c, c1))):
        out |= {a | b for a, b in product(splits(*p, depth - 1), splits(*q, depth - 1))}
    return out


def corr(a, b):
    a = a - a.mean(-1, keepdims=True); b = b - b.mean(-1, keepdims=True)
    return (a * b).sum(-1) / np.sqrt((a * a).sum(-1) * (b * b).sum(-1))


def connected(cells):
    cells = set(cells); todo = [cells.pop()]
    while todo:
        r, c = todo.pop()
        for q in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)):
            if q in cells: cells.remove(q); todo.append(q)
    return not cells


def redistrict(x, y, rng, steps=60000):
    """Swap border cells between connected eight-cell zones, annealing towards correlation 1."""
    z = np.repeat(np.arange(8), 8).reshape(8, 8); sx = np.array([x[z == i].sum() for i in range(8)]); sy = np.array([y[z == i].sum() for i in range(8)])
    cur = corr(sx, sy); best = cur
    for s in range(steps):
        (a, b), (c, d) = rng.integers(0, 8, (2, 2)); i, j = z[a, b], z[c, d]
        if i == j: continue
        near = lambda r, q, w: any(0 <= r+u < 8 and 0 <= q+v < 8 and z[r+u, q+v] == w for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if not (near(a, b, j) and near(c, d, i)): continue
        nx, ny = sx.copy(), sy.copy(); dx, dy = x[c, d] - x[a, b], y[c, d] - y[a, b]
        nx[i] += dx; nx[j] -= dx; ny[i] += dy; ny[j] -= dy; new = corr(nx, ny)
        if new < cur and rng.random() > np.exp((new - cur) / (.1 * (1 - s / steps) + 1e-9)): continue
        z[a, b], z[c, d] = j, i
        if connected(map(tuple, np.argwhere(z == i))) and connected(map(tuple, np.argwhere(z == j))): sx, sy, cur = nx, ny, new; best = max(best, cur)
        else: z[a, b], z[c, d] = i, j
    return best


def main():
    print('D, start, time: third cumulant (limit), skewness, fourth cumulant / t (limit), excess kurtosis (late formula)')
    for D in (.05, .5):
        A = 2 * D + 1 / D
        for y0 in (np.pi / 4, np.pi / 2):
            lim = -2 * np.sin(y0) * (3 - np.sin(y0)**2) / (3 * D**3)
            for t in (40, 200, 1000, 4000):
                k = cumulants(D, t, y0)
                print(f'{D} {y0:.3f} {t:5d}: {k[2]:.4f} ({lim:.4f}) {k[2]/k[1]**1.5:+.6f}  {k[3]/t:.3f} ({-5.25/D**3:.3f}) {k[3]/k[1]**2:+.5f} ({-5.25/(D**3*A*A*t):+.5f})')
    parts = sorted(map(sorted, splits(0, 8, 0, 8, 3))); M = np.zeros((len(parts), 8, 64))
    for p, part in enumerate(parts):
        for q, (a, b, c, d) in enumerate(part):
            m = np.zeros((8, 8)); m[a:b, c:d] = 1 / 8; M[p, q] = m.ravel()
    rng = np.random.default_rng(21); n = 20000; x, y = rng.normal(size=(2, n, 64))
    r = np.stack([corr(x @ m.T, y @ m.T) for m in M]); cut = student.ppf(.975, 6); cut /= np.sqrt(6 + cut**2)
    top = abs(r).max(0); need = np.quantile(top, .95)
    print('zonings', len(parts), 'single cut-off', round(cut, 4), 'one zoning passes', (abs(r[0]) > cut).mean(), 'some zoning passes', (top > cut).mean(),
          'median best |r|', round(np.median(top), 3), '5% cut-off for the best', round(need, 3), 'both signs pass', ((r.max(0) > cut) & (r.min(0) < -cut)).mean())
    got = np.array([redistrict(x[i].reshape(8, 8), y[i].reshape(8, 8), rng) for i in range(40)])
    print('free connected zones, 40 noise maps: cell r mean', corr(x[:40], y[:40]).mean().round(3), 'best r min/median/max', got.min().round(3), np.median(got).round(3), got.max().round(3), "above .7067:", int((got > cut).sum()))


if __name__ == '__main__': main()
