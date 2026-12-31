"""When do stale two-choice loads become worse than one random choice? CC0.

n destinations; each batch of beta*n jobs uses the loads from its start.
Ties take the first candidate. Reports the excess (maximum minus average) after
every complete batch, paired with one choice on the same first candidates.
Requires NumPy. Prints results; writes no files.
"""
import math
import numpy as np


def excess(n, beta, batches, reps, rng):
    stale, one = np.zeros((reps, batches)), np.zeros((reps, batches))
    for r in range(reps):
        load, base = np.zeros(n, int), np.zeros(n, int)
        for k in range(batches):
            a, b = rng.integers(0, n, size=(2, beta * n))
            load = load + np.bincount(np.where(load[b] < load[a], b, a), minlength=n)
            base += np.bincount(a, minlength=n)
            stale[r, k] = load.max() - beta * (k + 1)
            one[r, k] = base.max() - beta * (k + 1)
    return stale, one


rng = np.random.default_rng(311239)
n = 1024

print("excess after each batch, n=1024, beta=64, 40 runs")
s, o = excess(n, 64, 12, 40, rng)
print("  stale     ", np.round(s.mean(0), 1))
print("  one choice", np.round(o.mean(0), 1))

print("\nscaling: settled stale excess divided by beta (batches 41-60, 10 runs), odd and even batches")
for beta in (4, 8, 16, 32, 64, 128, 256):
    s, _ = excess(n, beta, 60, 10, rng)
    late = s[:, 40:]
    print(f"  beta {beta:4d}: all {late.mean() / beta:.3f}  odd {late[:, 0::2].mean() / beta:.3f}  even {late[:, 1::2].mean() / beta:.3f}")

print("\ncrossover: difference stale minus one choice at average loads near 64, 256 and 1024, 30 runs")
for lam in (64, 256, 1024):
    for c in (1, 1.5, 2, 2.5, 3, 4, 8):
        beta = round(c * math.sqrt(lam))
        if beta >= lam:
            continue
        k = round(lam / beta)
        s, o = excess(n, beta, k, 30, rng)
        d = s[:, -1] - o[:, -1]
        prev = s[:, -2] - o[:, -2] if k > 1 else d * np.nan
        print(f"  load {beta * k:5d} beta {beta:4d} beta/sqrt(load) {beta / math.sqrt(beta * k):5.2f} batches {k:3d}: "
              f"{d.mean():8.2f} (se {d.std(ddof=1) / 30 ** .5:.2f})   one batch earlier {prev.mean():8.2f}")
