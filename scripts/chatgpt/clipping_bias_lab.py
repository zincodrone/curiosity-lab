#!/usr/bin/env python3
"""CC0. Exact mean-force checks and reproducible stochastic-gradient experiment.
Run: python3 clipping_bias_lab.py > clipping_bias_results.json
No file or network access. Requires NumPy.
"""
import json
from fractions import Fraction as F
import numpy as np


def clipped_force(x, c):
    clip = lambda z: max(-c, min(c, z))
    return F(9, 10) * clip(x - 1) + F(1, 10) * clip(x + 9)


def main():
    thresholds = [F(1, 4), F(1, 2), F(1), F(2), F(5), F(9), F(12)]
    assert F(9, 10) * -1 + F(1, 10) * 9 == 0
    assert F(9, 10) * 1 + F(1, 10) * 81 == 9
    exact = []
    for c in thresholds:
        root = max(F(0), 1 - c / 9)
        assert clipped_force(root, c) == 0
        assert clipped_force(root - F(1, 1000), c) < 0
        assert clipped_force(root + F(1, 1000), c) > 0
        exact.append(dict(threshold=str(c), root=str(root),
                          excess_loss=str(root * root / 2),
                          force_at_true_minimum=str(clipped_force(F(0), c))))

    seed, trials, steps, alpha = 612318, 4096, 16000, .01
    rng = np.random.default_rng(seed)
    x = np.zeros((3, trials))
    checkpoints = {0, 1, 10, 100, 500, 2000, 8000, steps}
    history = [dict(step=0, means=x.mean(axis=1).tolist())]
    for step in range(1, steps + 1):
        noise = np.where(rng.random(trials) < .1, 9., -1.)
        gaussian = rng.normal(0., 3., trials)
        x[0] -= alpha * (x[0] + noise)
        x[1] -= alpha * np.clip(x[1] + noise, -1., 1.)
        x[2] -= alpha * np.clip(x[2] + gaussian, -1., 1.)
        if step in checkpoints:
            history.append(dict(step=step, means=x.mean(axis=1).tolist()))

    rows = []
    for name, row in zip(['skew_unclipped', 'skew_clipped_at_1',
                          'gaussian_clipped_at_1'], x):
        rows.append(dict(method=name, mean=float(row.mean()),
                         sd=float(row.std(ddof=1)),
                         mean_se=float(row.std(ddof=1) / np.sqrt(trials)),
                         mean_excess_loss=float(np.mean(row**2) / 2)))
    # Exact finite-horizon variance of the unclipped linear recursion.
    variance = alpha * 9 / (2 - alpha) * (1 - (1 - alpha)**(2 * steps))
    assert abs(rows[0]['mean']) < 6 * rows[0]['mean_se']
    assert abs(rows[2]['mean']) < 6 * rows[2]['mean_se']
    empirical_var = float(x[0].var(ddof=1))
    centered = x[0] - x[0].mean()
    variance_se = np.sqrt((np.mean(centered**4) - empirical_var**2) / trials)
    assert abs(empirical_var - variance) < 6 * variance_se
    # A broad consistency check, not an assertion that the stationary mean
    # exactly equals the mean-force root at a constant step size.
    assert abs(rows[1]['mean'] - 8 / 9) < .005 + 6 * rows[1]['mean_se']
    assert all(np.isfinite(x.ravel()))
    print(json.dumps(dict(
        objective='Excess population loss x^2/2; true minimizer zero',
        asymmetric_noise=[dict(value=-1, probability=.9), dict(value=9, probability=.1)],
        exact_threshold_checks=exact,
        simulation=dict(seed=seed, trials=trials, steps=steps, alpha=alpha,
                        numpy_version=np.__version__, final=rows, trajectory=history),
        unclipped_exact_finite_horizon_variance=variance,
        validation='All exact force/sign, moment, finite-value and six-SE controls passed',
        caveat='Mean-force root is not asserted to be the exact finite-step stationary mean'
    ), indent=2))


if __name__ == '__main__':
    main()
