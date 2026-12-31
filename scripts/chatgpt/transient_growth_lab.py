"""Curiosity Lab: transient Euclidean growth with decaying eigenmodes.

Original work under CC0. Requires NumPy and SciPy. Prints JSON; writes no files.
Synthetic dimensionless model, fixed initial condition (0,1).
"""
import json
import math
from fractions import Fraction as F
import numpy as np
import scipy
from scipy.integrate import solve_ivp
from scipy.linalg import expm


def solution(k, times):
    z = np.exp(-np.asarray(times))
    return np.column_stack((k * z * (1 - z), z * z))


def exact_peak_candidates(k):
    # For z=exp(-t), ||x||^2=k^2 z^2(1-z)^2+z^4.
    # Its nonzero stationary points solve 2(k^2+1)z^2-3k^2 z+k^2=0.
    candidates = [(0.0, 1.0)]
    discriminant = k ** 4 - 8 * k ** 2
    if discriminant >= 0 and k:
        for sign in [-1, 1]:
            z = (3 * k ** 2 + sign * math.sqrt(discriminant)) / (4 * (k ** 2 + 1))
            if 0 < z <= 1:
                t = -math.log(z)
                candidates.append((t, float(np.linalg.norm(solution(k, [t])[0]))))
    return candidates


def check_lyapunov(k):
    # A^T P+P A=-I; positive definiteness follows from p11>0 and det(P)>0.
    a = [[F(-1), F(k)], [F(0), F(-2)]]
    p = [[F(1, 2), F(k, 6)], [F(k, 6), F(k * k, 12) + F(1, 4)]]
    for i in range(2):
        for j in range(2):
            assert sum(a[m][i] * p[m][j] + p[i][m] * a[m][j] for m in range(2)) == -int(i == j)
    determinant = p[0][0] * p[1][1] - p[0][1] ** 2
    assert p[0][0] > 0 and determinant > 0
    return np.array([[float(v) for v in row] for row in p]), float(determinant)


def run(k):
    a = np.array([[-1.0, float(k)], [0.0, -2.0]])
    times = np.linspace(0, 20, 20001)
    reference = solution(k, times)
    norms = np.linalg.norm(reference, axis=1)
    peak_time, peak_gain = max(exact_peak_candidates(k), key=lambda pair: pair[1])
    sampled_gain = float(np.max(norms))
    integrated = solve_ivp(lambda t, x: a @ x, [0, 20], [0, 1], t_eval=times,
                           method='RK45', rtol=1e-10, atol=1e-12)
    assert integrated.success
    ode_error = float(np.max(np.abs(integrated.y.T - reference)))
    expm_error = max(float(np.max(np.abs(expm(a * t) @ [0, 1] - solution(k, [t])[0])))
                     for t in np.linspace(0, 20, 101))
    p, pdet = check_lyapunov(k)
    weighted = np.einsum('ni,ij,nj->n', reference, p, reference)
    assert np.all(np.diff(weighted) < 0)
    assert ode_error < 1e-8 and expm_error < 1e-11
    assert 0 <= peak_gain - sampled_gain < 2e-5
    return dict(coupling=k, eigenvalues=np.linalg.eigvals(a).tolist(),
                fixed_initial_condition=[0, 1], global_peak_gain_for_fixed_initial=peak_gain,
                peak_time=peak_time, sampled_peak_gain=sampled_gain,
                norm_at_final_time=float(norms[-1]), final_time=20,
                max_RK45_component_abs_error=ode_error, max_expm_component_abs_error=expm_error,
                largest_eigenvalue_symmetric_part=float(np.linalg.eigvalsh((a+a.T)/2)[-1]),
                lyapunov_matrix=p.tolist(), lyapunov_determinant=pdet,
                exact_lyapunov_identity_passed=True, sampled_weighted_energy_strictly_decreasing=True)


if __name__ == '__main__':
    rows = [run(k) for k in [0, 1, 3, 10, 100]]
    print(json.dumps(dict(experiment='stable_eigenvalues_transient_growth', numpy=np.__version__,
                          scipy=scipy.__version__, rows=rows, all_assertions_passed=True), indent=2))

