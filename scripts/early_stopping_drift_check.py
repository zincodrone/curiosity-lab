# Tests early-stopping rules for telling slow AR(1) drift from a constant offset.
# Eight blocks of 128 readings; a look after each block from the second on. Known variances, known tau.
# Synthetic Gaussian block means with exact block covariance, fixed seed, NumPy only.
# Part 1 re-checks a Bonferroni rule at gap 4400 with a different random generator.
# Part 2 compares ways of spending the 5% false-alarm budget. For each rule it finds the smallest
# gap (in steps of 10) with 95% power, then measures that schedule on fresh draws.
# Statistics: T = spread of the block means so far; LR = known-tau likelihood ratio, offset removed.
import numpy as np

K, M, TAU, VW, VD = 8, 128, 10000.0, 0.9, 0.1
V = VW / M
rng = np.random.default_rng(291237)

# Helmert contrasts: row j-1 uses only the first j+1 blocks, so sums of squares build up look by look.
H = np.zeros((K - 1, K))
for j in range(1, K):
    H[j - 1, :j] = 1
    H[j - 1, j] = -j
    H[j - 1] /= np.sqrt(j * (j + 1))


def alt_chol(gap):
    """Cholesky factor of the contrasts' covariance under drift, in units of the null variance."""
    i = np.arange(M)
    c = np.array([[VD * np.exp(-np.abs((a - b) * (M + gap) + i[:, None] - i) / TAU).mean()
                   for a in range(K)] for b in range(K)])
    return np.linalg.cholesky(H @ c @ H.T / V + np.eye(K - 1))


def path(h, L, kind):
    """Statistic at each look, one row per run."""
    if kind == "T":
        return np.cumsum(h**2, 1)
    e = np.linalg.solve(L, h.T).T
    return np.cumsum(0.5 * h**2 - 0.5 * e**2 - np.log(np.diag(L)), 1)


def boundaries(null, spend):
    """Cutoffs so that the share of null runs stopped by each look follows the spending plan."""
    if isinstance(spend, str):  # one constant cutoff at every look
        return np.full(K - 1, np.quantile(null.max(1), 0.95))
    n = len(null)
    alive = np.ones(n, bool)
    cuts = []
    used = 0
    for j in range(K - 1):
        target = int(round(0.05 * spend[j] * n)) - used
        if target <= 0:
            cuts.append(np.inf)
            continue
        cut = np.partition(null[alive, j], -target - 1)[-target - 1]
        cuts.append(cut)
        hit = alive & (null[:, j] > cut)
        used += hit.sum()
        alive &= ~hit
    return np.array(cuts)


def elapsed(gap):
    j = np.arange(2, K + 1)
    return j * M + (j - 1) * gap - 1


def judge(p, cuts, gap):
    hit = p > cuts
    ever = hit.any(1)
    first = np.where(ever, hit.argmax(1), K - 2)
    return ever.mean(), elapsed(gap)[first].mean()


def part1():
    # Chi-square quantiles at 1 - 0.05/7, estimated here from 4 million draws to avoid needing SciPy.
    q = np.cumsum(rng.normal(size=(4000000, K - 1))**2, 1)
    cuts = np.quantile(q, 1 - 0.05 / 7, axis=0)
    L = alt_chol(4400)
    fa = judge(path(rng.normal(size=(1000000, K - 1)), L, "T"), cuts, 4400)[0]
    pw, mean = judge(path(rng.normal(size=(1000000, K - 1)) @ L.T, L, "T"), cuts, 4400)
    print(f"Bonferroni T, gap 4400: power {pw:.5f}, false alarms {fa:.5f}, mean {mean:.0f}, max {elapsed(4400)[-1]}")


def part2():
    s = np.arange(1, K) / (K - 1)
    last = np.zeros(K - 1)
    last[-1] = 1
    plans = {"final look only": last, "cubic": s**3, "quadratic": s**2, "linear": s, "square root": s**0.5,
             "constant cutoff": "flat"}
    n = 300000
    z0, z1 = rng.normal(size=(n, K - 1)), rng.normal(size=(n, K - 1))
    f0, f1 = rng.normal(size=(2, 1000000, K - 1))
    print("statistic, plan: gap | fresh false alarms, power | mean under drift, mean under null, max")
    for kind in ("T", "LR"):
        for name, spend in plans.items():
            lo, hi = 100, 1000
            while hi - lo > 1:  # gap = 10 * hi
                mid = (lo + hi) // 2
                L = alt_chol(10 * mid)
                cuts = boundaries(path(z0, L, kind), spend)
                ok = judge(path(z1 @ L.T, L, kind), cuts, 10 * mid)[0] >= 0.95
                lo, hi = (lo, mid) if ok else (mid, hi)
            g = 10 * hi
            L = alt_chol(g)
            cuts = boundaries(path(z0, L, kind), spend)
            fa, mean0 = judge(path(f0, L, kind), cuts, g)
            pw, mean1 = judge(path(f1 @ L.T, L, kind), cuts, g)
            print(f"{kind}, {name}: {g} | {fa:.4f}, {pw:.4f} | {mean1:.0f}, {mean0:.0f}, {elapsed(g)[-1]}", flush=True)


if __name__ == "__main__":
    part1()
    part2()
