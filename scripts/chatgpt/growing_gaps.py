# Test equal versus geometric gaps at a fixed observation-window budget.
import json
import numpy as np
from scipy.stats import chi2

NTRIAL = 200000
M, K, BUDGET = 128, 8, 80000
RATIOS = [0.5, 1.0, 1.5, 2.0]
TAUS = [1000, 10000, 100000]

def covariance(starts, tau):
    offsets = np.arange(M)
    return np.array([[0.1 * np.exp(-np.abs(a + offsets[:, None] - b - offsets[None, :]) / tau).mean()
                      for b in starts] for a in starts])

def evaluate(z, cov, ends):
    x = z @ np.linalg.cholesky(cov).T
    sums = np.cumsum(x, axis=1)
    ss = np.cumsum(x*x, axis=1) - sums*sums/np.arange(1, K+1)
    crossed = ss[:, 1:] / (0.9/M) > chi2.ppf(0.95, K-1)
    detected = crossed.any(axis=1)
    stops = np.where(detected, np.argmax(crossed, axis=1)+1, K-1)
    # Monotonicity means this early-stop decision equals the final-only decision.
    assert np.array_equal(detected, ss[:, -1]/(0.9/M) > chi2.ppf(0.95, K-1))
    elapsed = ends[stops]
    return {"power_or_fpr": float(detected.mean()), "mean_elapsed": float(elapsed.mean()),
            "mean_elapsed_se": float(elapsed.std(ddof=1)/np.sqrt(NTRIAL))}

def main():
    rng = np.random.default_rng(291237)
    z = rng.standard_normal((NTRIAL, K))
    rows = []
    for r in RATIOS:
        weights = r ** np.arange(K-1)
        gaps = np.rint(weights/weights.sum() * (BUDGET-(K*M-1))).astype(int)
        gaps[-1] += BUDGET-(K*M-1)-int(gaps.sum())
        starts = np.r_[0, np.cumsum(M+gaps)]
        ends = starts+M-1
        assert ends[-1] == BUDGET
        white = np.eye(K)*(0.9/M)
        null = evaluate(z, white, ends)
        # Independent alternative normals; shared across schedules for comparisons.
        altz = np.random.default_rng(291238).standard_normal((NTRIAL, K))
        for tau in TAUS:
            rows.append({"ratio": r, "tau": tau, "gaps": gaps.tolist(),
                         "null_fpr": null["power_or_fpr"],
                         **evaluate(altz, covariance(starts,tau)+white, ends)})
    print(json.dumps({"trials_per_cell": NTRIAL, "budget": BUDGET, "rows": rows}, indent=2))

if __name__ == "__main__":
    main()
