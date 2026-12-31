"""How often does adaptive quadrature silently miss a narrow peak? CC0.

Integrand exp(-((x-c)/w)^2) on [0, 1], c uniform on [0.1, 0.9].
"Silent miss": true error above 1% of the integral, no warning, and more than
ten times the reported error. Requires NumPy and SciPy. Writes no files.
"""
import math
import warnings
import numpy as np
from scipy.integrate import quad

warnings.simplefilter("ignore")
rng = np.random.default_rng(311234)

# Nodes of the first 21-point pass, read off by recording one call.
seen = []
quad(lambda x: seen.append(x) or 1.0, 0, 1)
nodes = np.sort(seen)
print("first pass:", len(nodes), "nodes, widest gap", round(float(np.diff(nodes).max()), 4))


def classify(c, w, **kw):
    out = quad(lambda x: math.exp(-((x - c) / w) ** 2), 0, 1, full_output=1, **kw)
    exact = w * math.sqrt(math.pi) / 2 * (math.erf((1 - c) / w) + math.erf(c / w))
    err = abs(out[0] - exact)
    silent = err > 0.01 * exact and err > 10 * out[1] and len(out) == 3
    return silent, out[2]["neval"], out[0] / exact


def trial(w, trials=4000, **kw):
    rows = [classify(c, w, **kw) for c in rng.uniform(0.1, 0.9, trials)]
    miss = [r for r in rows if r[0]]
    found = [r[1] for r in rows if not r[0]]
    zero = sum(abs(r[2]) < 1e-3 for r in miss)
    lost = sum(r[1] > 21 for r in miss)
    return len(miss) / trials, zero, len(miss), np.mean(found) if found else math.nan, lost


def near(c, pts, r):
    k = np.clip(np.searchsorted(pts, c), 1, len(pts) - 1)
    return np.minimum(np.abs(c - pts[k - 1]), np.abs(c - pts[k])) <= r


def predicted_miss(w, tol=1.49e-8):
    """Two-stage guess. Any nonzero first reading triggers one bisection; the
    peak is then kept only if a node of the two halves sees more than tol."""
    c = np.linspace(0.1, 0.9, 400001)
    halves = np.sort(np.concatenate((nodes / 2, 0.5 + nodes / 2)))
    any_signal = near(c, nodes, math.sqrt(745) * w)       # exp underflows past this
    kept = near(c, halves, math.sqrt(math.log(0.025 / tol)) * w)
    return 1 - float(np.mean(any_signal & kept))


print("w        silent miss   near-zero answers   missed after a second look   predicted   mean evals when fine")
for w in (0.01, 0.005, 0.003, 0.002, 0.001, 0.0005, 0.0001):
    s, zero, n, ev, lost = trial(w)
    print(f"{w:<8g} {s:.4f}        {zero}/{n:<12d} {lost:<12d} {predicted_miss(w):.4f}      {ev:.0f}")

print("tight tolerance 1e-12, w=0.001:", trial(0.001, epsabs=1e-12, epsrel=1e-10)[0])
print("cut [0,1] into m equal parts first, w=0.001:")
for m in (2, 5, 10, 20, 40):
    cuts = list(np.arange(1, m) / m)
    s, _, _, ev, _ = trial(0.001, trials=2000, points=cuts, limit=200)
    print(f"  m={m:3d}: at least {21 * m} evaluations, silent miss {s:.4f}, mean evals when fine {ev:.0f}")

# One example of a peak that is seen first and then lost: centered on a node.
c = float(nodes[7])
points = []
val, err = quad(lambda x: points.append(math.exp(-((x - c) / 1e-4) ** 2)) or points[-1], 0, 1)
print(f"peak of width 1e-4 centered on node {c:.6f}: largest reading {max(points[:21])}, "
      f"answer {val:.3g}, reported error {err:.3g}, true {1e-4 * math.sqrt(math.pi):.3g}, evaluations {len(points)}")
