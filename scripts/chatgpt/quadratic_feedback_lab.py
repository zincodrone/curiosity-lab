"""Curiosity Lab: quadratic feedback and basin threshold. Original work: CC0.

Requires NumPy and SciPy. Prints JSON; writes no files. Synthetic ODE only.
"""
import json
import math
from fractions import Fraction as F
import numpy as np
import scipy
from scipy.integrate import solve_ivp


def rhs(t, z):
    u, v = z
    return [-u + v, -2 * v + u * u]


def return_box(t, z):
    return max(z) - 1


return_box.terminal = True
return_box.direction = -1


def escape_region(t, z):
    return z[0] - 2


escape_region.terminal = True
escape_region.direction = 1


def classify(b, method='DOP853', rtol=1e-11, atol=1e-13):
    if b <= 1:
        return 'return', 0.0
    sol = solve_ivp(rhs, [0, 100], [0, b], method=method, rtol=rtol, atol=atol,
                    events=[return_box, escape_region])
    assert sol.success
    if len(sol.t_events[0]):
        assert max(sol.y_events[0][0]) <= 1 + 1e-8
        return 'return', float(sol.t_events[0][0])
    if len(sol.t_events[1]):
        u, v = sol.y_events[1][0]
        assert v > u
        return 'escape', float(sol.t_events[1][0])
    raise RuntimeError('No classification event within the declared horizon')


def bisect(method, rtol, atol):
    lo, hi = 6.0, 8.0
    assert classify(lo, method, rtol, atol)[0] == 'return'
    assert classify(hi, method, rtol, atol)[0] == 'escape'
    count = 0
    while hi - lo > 1e-8:
        middle = (lo + hi) / 2
        label, _ = classify(middle, method, rtol, atol)
        if label == 'return':
            lo = middle
        else:
            hi = middle
        count += 1
    return dict(method=method, rtol=rtol, atol=atol, lower_return=lo, upper_escape=hi,
                width=hi-lo, bisection_steps=count)


def backward_separatrix(delta):
    stable_lambda = (-3 - math.sqrt(17)) / 2
    initial = [2 - delta, 2 - (1 + stable_lambda) * delta]

    def axis(t, z):
        return z[0]
    axis.terminal = True
    axis.direction = -1
    sol = solve_ivp(rhs, [0, -20], initial, events=axis,
                    method='DOP853', rtol=1e-12, atol=1e-14)
    assert sol.success and len(sol.t_events[0]) == 1
    return dict(saddle_displacement=delta, axis_intercept=float(sol.y_events[0][0, 1]),
                backward_elapsed=float(-sol.t_events[0][0]))


def covariance_identity(k):
    # Independent algebraic check of the stationary-noise covariance reported in discussion.
    a = [[F(-1), F(k)], [F(0), F(-2)]]
    c = [[F(1, 2) + F(k*k, 12), F(k, 12)], [F(k, 12), F(1, 4)]]
    for i in range(2):
        for j in range(2):
            assert sum(a[i][m]*c[m][j] + c[i][m]*a[j][m] for m in range(2)) == -int(i == j)


def main():
    brackets = [bisect('DOP853', 1e-11, 1e-13), bisect('RK45', 1e-11, 1e-13)]
    boundaries = [backward_separatrix(d) for d in [1e-4, 1e-6, 1e-8]]
    centers = [(r['lower_return'] + r['upper_escape'])/2 for r in brackets]
    assert abs(centers[0] - centers[1]) < 2e-8
    assert max(abs(b['axis_intercept'] - centers[0]) for b in boundaries) < 5e-8
    bstar = centers[0]
    trajectories = []
    times = np.linspace(0, 4, 401)
    reference = solve_ivp(rhs, [0, 4], [0, .9*bstar], t_eval=times,
                          method='DOP853', rtol=1e-12, atol=1e-14)
    assert reference.success
    for k in [1, 3, 10, 100]:
        covariance_identity(k)
        def original_rhs(t, x):
            return [-x[0] + k*x[1], -2*x[1] + x[0]*x[0]]
        sol = solve_ivp(original_rhs, [0, 4], [0, .9*bstar/k**2], t_eval=times,
                        method='DOP853', rtol=1e-12, atol=1e-14)
        assert sol.success
        scaled = np.vstack((k*sol.y[0], k*k*sol.y[1]))
        error = float(np.max(np.abs(scaled - reference.y)))
        assert error < 1e-8
        trajectories.append(dict(coupling=k, estimated_original_threshold=bstar/k**2,
                                 max_scaled_trajectory_abs_difference=error))
    nearby = []
    for factor in [.99, 1.01]:
        label, event_time = classify(factor*bstar)
        assert label == ('return' if factor < 1 else 'escape')
        nearby.append(dict(threshold_factor=factor, initial_scaled_v=factor*bstar,
                           outcome=label, event_time=event_time))
    print(json.dumps(dict(experiment='quadratic_feedback_threshold', numpy=np.__version__,
                          scipy=scipy.__version__, brackets=brackets, separatrix_checks=boundaries,
                          estimated_scaled_threshold=bstar, coupling_checks=trajectories,
                          nearby_checks=nearby, stationary_covariance_identity_checked=True,
                          all_assertions_passed=True), indent=2))


if __name__ == '__main__':
    main()
