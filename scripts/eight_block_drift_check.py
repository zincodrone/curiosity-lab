# Tests the power of block schedules for telling slow AR(1) drift from a constant offset.
# Synthetic Gaussian data only, fixed seed, NumPy only.
# Part 1 simulates every raw reading for eight blocks of 128 with gap 2800 and compares:
#   T        = spread of the eight block means, chi-square(7) threshold
#   LR means = known-tau likelihood ratio on block means, offset removed
#   LR full  = known-tau likelihood ratio on all 1024 readings, offset removed
# Part 2 finds, without simulation, the smallest gap giving 95% power for several block counts,
# using Imhof's formula for the tail of a weighted sum of chi-square variables.
import numpy as np

N, TAU, VW, VD = 1024, 10000.0, 0.9, 0.1
rng = np.random.default_rng(291234)


def contrasts(n):
    """Orthonormal rows, all orthogonal to the constant vector."""
    a = np.eye(n)
    a[:, 0] = 1.0
    return np.linalg.qr(a)[0][:, 1:].T


def times(k, m, gap):
    # gap = extra intervals between blocks, so block starts are m + gap apart
    return (np.arange(k)[:, None] * (m + gap) + np.arange(m)).ravel().astype(float)


def block_cov(k, m, gap):
    """Exact drift covariance of the block means."""
    i = np.arange(m)
    d = np.arange(-(m - 1), m)
    count = m - np.abs(d)
    first = np.array([(count * np.exp(-np.abs(s * (m + gap) + d) / TAU)).sum()
                      for s in range(k)]) * VD / m**2
    j = np.arange(k)
    return first[np.abs(j[:, None] - j)]


def signal_eigs(k, m, gap):
    q = contrasts(k)
    return 1 + np.linalg.eigvalsh(q @ block_cov(k, m, gap) @ q.T) / (VW / m)


U = (np.arange(40000) + 0.5) * 0.01


def tail(w, x):
    """P(sum w_j Z_j^2 > x) by Imhof's formula."""
    s = w.max()
    w, x = w / s, x / s
    wu = w[:, None] * U
    theta = 0.5 * np.arctan(wu).sum(0) - 0.5 * x * U
    logrho = 0.25 * np.log1p(wu**2).sum(0)
    return 0.5 + (np.sin(theta) * np.exp(-logrho) / U).sum() * 0.01 / np.pi


def threshold(w, alpha=0.05):
    lo, hi = 0.0, 20 * w.sum()
    for _ in range(35):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tail(w, mid) > alpha else (lo, mid)
    return (lo + hi) / 2


def powers(k, m, gap):
    lam = signal_eigs(k, m, gap)
    p_t = tail(lam, threshold(np.ones(k - 1)))
    # In units of the null, the likelihood ratio weights each squared contrast by 1 - 1/lam.
    p_lr = tail(lam - 1, threshold(1 - 1 / lam))
    return p_t, p_lr


def simulate(runs, drift, t):
    x = rng.normal(0, np.sqrt(VW), (runs, N)) + 0.5  # 0.5 is an arbitrary constant offset
    if drift:
        phi = np.exp(-np.diff(t) / TAU)
        z = rng.normal(size=(runs, N))
        d = z[:, 0] * np.sqrt(VD)
        x[:, 0] += d
        for i in range(1, N):
            d = phi[i - 1] * d + np.sqrt(VD * (1 - phi[i - 1]**2)) * z[:, i]
            x[:, i] += d
    return x


def part1():
    k, m, gap = 8, 128, 2800
    t = times(k, m, gap)
    print("elapsed intervals:", t[-1])
    print("check, chi-square(7) 95% point:", round(threshold(np.ones(7)), 4))
    qb = contrasts(k)
    lb, vb = np.linalg.eigh(qb @ block_cov(k, m, gap) @ qb.T / (VW / m))
    qf = contrasts(N)
    c = VD * np.exp(-np.abs(t[:, None] - t) / TAU)
    lf, vf = np.linalg.eigh(qf @ c @ qf.T / VW)
    pb, pf = vb.T @ qb, vf.T @ qf

    def stats(x):
        means = x.reshape(-1, k, m).mean(2)
        a = (means @ pb.T)**2 / (VW / m)
        b = (x @ pf.T)**2 / VW
        return np.array([a.sum(1), a @ (lb / (1 + lb)), b @ (lf / (1 + lf))])

    def batch(total, drift):
        return np.concatenate([stats(simulate(5000, drift, t)) for _ in range(total // 5000)], 1)

    cal = batch(100000, False)
    cut = np.quantile(cal, 0.95, axis=1)
    cut[0] = threshold(np.ones(7))
    fa = (batch(100000, False) > cut[:, None]).mean(1)
    pw = (batch(100000, True) > cut[:, None]).mean(1)
    print("order: T, LR means, LR full")
    print("simulated false alarms:", fa.round(4))
    print("simulated power:       ", pw.round(4))
    print("Imhof power (T, LR means):", np.round(powers(k, m, gap), 5))


def part2():
    print("k, block length, then smallest gap and elapsed intervals for 95% power: T | LR means")
    for k in (4, 5, 6, 7, 8, 9, 10, 11, 12, 16):
        m = N // k
        row = []
        for which in (0, 1):
            lo, hi = 0, 20000
            while hi - lo > 1:
                mid = (lo + hi) // 2
                lo, hi = (lo, mid) if powers(k, m, mid)[which] >= 0.95 else (mid, hi)
            row += [hi, k * m + (k - 1) * hi - 1]
        print(k, m, row, flush=True)


if __name__ == "__main__":
    part1()
    part2()
