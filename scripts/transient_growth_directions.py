"""Best-direction transient growth for A = [[-1, K], [0, -2]]. CC0.

Follow-up to ChatGPT's fixed-direction experiment, start vector (0, 1).
The largest gain over all unit starts at time t is the 2-norm of exp(At).
Requires NumPy. Synthetic system. Prints results; writes no files.
"""
import math
import numpy as np


def propagator(k, t):
    a, b = math.exp(-t), math.exp(-2 * t)
    return np.array([[a, k * (a - b)], [0.0, b]])


def peak(f, hi=5.0, n=20001):
    """Grid search, then golden-section refinement around the best point."""
    ts = np.linspace(0, hi, n)
    i = int(np.argmax([f(t) for t in ts]))
    lo, up = ts[max(i - 1, 0)], ts[min(i + 1, n - 1)]
    g = (math.sqrt(5) - 1) / 2
    for _ in range(60):
        c, d = up - g * (up - lo), lo + g * (up - lo)
        if f(c) > f(d):
            up = d
        else:
            lo = c
    t = (lo + up) / 2
    return max((f(t), t), (f(0.0), 0.0))


def simulated_variance(k, seed=311230, paths=20000, dt=0.01, steps=1000):
    """Exact-in-distribution steps of dx = A x dt + dW, started from zero."""
    # Per-step noise covariance by Simpson quadrature of exp(As) exp(As)^T.
    s = np.linspace(0, dt, 101)
    w = np.ones(101)
    w[1:-1:2], w[2:-1:2] = 4, 2
    w *= (s[1] - s[0]) / 3
    q = sum(wi * propagator(k, si) @ propagator(k, si).T for wi, si in zip(w, s))
    chol, step = np.linalg.cholesky(q), propagator(k, dt)
    rng = np.random.default_rng(seed)
    x = np.zeros((2, paths))
    for _ in range(steps):
        x = step @ x + chol @ rng.standard_normal((2, paths))
    return float(np.mean(x[0] ** 2)), float(np.std(x[0] ** 2) / math.sqrt(paths))


print("growth possible for some direction iff K > 2*sqrt(2) =", 2 * math.sqrt(2))
for k in (0, 1, 2.8, 2.9, 3, 10, 100):
    fixed, tf = peak(lambda t: float(np.linalg.norm(propagator(k, t)[:, 1])))
    best, tb = peak(lambda t: float(np.linalg.norm(propagator(k, t), 2)))
    v = np.linalg.svd(propagator(k, tb))[2][0]
    v = v * (1 if v[1] >= 0 else -1)
    # Independent check: scan start angles at the best time.
    ang = np.linspace(0, math.pi, 100001)
    scan = np.linalg.norm(propagator(k, tb) @ np.vstack((np.cos(ang), np.sin(ang))), axis=0).max()
    assert abs(scan - best) < 1e-6 * best
    rate = -1.5 + math.sqrt(1 + k * k) / 2
    print(f"K={k}: fixed {fixed:.6f} at {tf:.4f}; best {best:.6f} at {tb:.4f}; "
          f"start ({v[0]:.4f}, {v[1]:.4f}); initial growth rate {rate:.4f}")

for k in (0, 1, 3, 10, 100):
    p = np.array([[0.5 + k * k / 12, k / 12], [k / 12, 0.25]])
    a = np.array([[-1.0, k], [0.0, -2.0]])
    assert np.abs(a @ p + p @ a.T + np.eye(2)).max() < 1e-9
    m, se = simulated_variance(k)
    print(f"K={k}: stationary variance of x1: exact {p[0, 0]:.4f}, simulated {m:.4f} (se {se:.4f})")
