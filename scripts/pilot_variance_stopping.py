"""Early stopping when the white-noise variance is estimated.
Eight blocks of 128 readings, gaps growing by 1.25, 205,400 intervals in total.
Drift: stationary Gaussian AR(1), variance 0.1; white variance 0.9.
Compares known variance, all-block variance, a variance fixed after block 1,
and a variance re-estimated after every block. Requires numpy and scipy."""
import sys
import numpy as np
from scipy.signal import lfilter
from scipy.stats import chi2, f

K, M, SPAN, RATIO, VD, VW = 8, 128, 205_400, 1.25, 0.1, 0.9
N = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
g = RATIO ** np.arange(K - 1)
gaps = np.round(g * (SPAN - K * M) / g.sum())
ends = M * np.arange(1, K + 1) + np.r_[0, np.cumsum(gaps)]
rng = np.random.default_rng(301230)
C_KNOWN, C_ALL, C_FIRST = chi2.ppf(.95, 7), f.ppf(.95, 7, K * (M - 1)), f.ppf(.95, 7, M - 1)

def block(state, tau, n):
    """One block's readings and the drift state at its last reading."""
    phi = np.exp(-1 / tau)
    e = rng.standard_normal((n, M)) * np.sqrt(VD * (1 - phi**2))
    e[:, 0] = state
    d = lfilter([1], [1, -phi], e, axis=1)
    return d + rng.standard_normal((n, M)) * np.sqrt(VW), d[:, -1]

def trial(tau, n):
    means, rss = np.empty((n, K)), np.empty((n, K))
    state = rng.standard_normal(n) * np.sqrt(VD)
    for k in range(K):
        if tau is None:
            x = rng.standard_normal((n, M)) * np.sqrt(VW)
        else:
            if k:
                r = np.exp(-(gaps[k - 1] + 1) / tau)
                state = r * state + np.sqrt(VD * (1 - r * r)) * rng.standard_normal(n)
            x, state = block(state, tau, n)
        means[:, k] = x.mean(1)
        rss[:, k] = x.var(1) * M
    return means, rss

def elapsed(hit):
    first = np.where(hit.any(1), hit.argmax(1), K - 2)
    return ends[first + 1]

print("cutoffs", C_KNOWN, C_ALL, C_FIRST, "gaps", gaps, "trials", N)
for tau in (None, 1_000, 10_000, 100_000):
    parts = [trial(tau, min(10_000, N - i)) for i in range(0, N, 10_000)]
    m, rss = (np.concatenate(p) for p in zip(*parts))
    j = np.arange(1, K + 1)
    cum = np.cumsum(m**2, 1) - np.cumsum(m, 1) ** 2 / j
    Q = M * cum[:, 1:]                        # between-block sum of squares, never decreases
    s_all = rss.sum(1) / (K * (M - 1))
    s_first = rss[:, 0] / (M - 1)
    s_run = np.cumsum(rss, 1)[:, 1:] / (j[1:] * (M - 1))
    known = Q / VW > C_KNOWN
    first = Q / 7 / s_first[:, None] > C_FIRST
    run = Q / 7 / s_run > C_ALL
    allb = Q[:, -1] / 7 / s_all > C_ALL
    assert (first.any(1) == first[:, -1]).all()
    print("null" if tau is None else f"tau={tau}",
          "known %.5f all %.5f first %.5f running-any-look %.5f running-final %.5f" % (
          known[:, -1].mean(), allb.mean(), first[:, -1].mean(), run.any(1).mean(), run[:, -1].mean()),
          "| mean elapsed known %.0f first %.0f running %.0f" % tuple(elapsed(h).mean() for h in (known, first, run)))
