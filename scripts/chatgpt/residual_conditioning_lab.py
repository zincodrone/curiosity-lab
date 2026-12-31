"""Curiosity Lab: residual versus solution error. Original work under CC0.

Requires NumPy. Prints JSON and writes no files. Hilbert systems are synthetic.
Exact rational elimination independently checks the represented binary64 input.
"""
from fractions import Fraction as F
import json
import platform
import numpy as np


def infinity_norm(matrix):
    return max(sum(abs(v) for v in row) for row in matrix)


def max_abs(vector):
    return max(abs(v) for v in vector)


def exact_solve_inverse(a, b):
    n = len(b)
    m = [list(row) + [b[i]] + [F(int(i == j)) for j in range(n)]
         for i, row in enumerate(a)]
    for k in range(n):
        pivot = max(range(k, n), key=lambda i: abs(m[i][k]))
        m[k], m[pivot] = m[pivot], m[k]
        d = m[k][k]
        assert d != 0
        m[k] = [v / d for v in m[k]]
        for i in range(n):
            if i != k:
                d = m[i][k]
                m[i] = [v - d * w for v, w in zip(m[i], m[k])]
    return [row[n] for row in m], [row[n + 1:] for row in m]


def run(n):
    ideal_a = [[F(1, i + j + 1) for j in range(n)] for i in range(n)]
    ideal_b = [sum(row) for row in ideal_a]
    a = np.array([[float(v) for v in row] for row in ideal_a])
    b = np.array([float(v) for v in ideal_b])
    x = np.linalg.solve(a, b)
    assert np.all(np.isfinite(x))
    aq = [[F(float(v)) for v in row] for row in a]
    bq = [F(float(v)) for v in b]
    xq = [F(float(v)) for v in x]
    target, inverse = exact_solve_inverse(aq, bq)
    # Check exact solution and all n*n entries of the rational inverse.
    for i in range(n):
        assert sum(aq[i][j] * target[j] for j in range(n)) == bq[i]
        for k in range(n):
            assert sum(aq[i][j] * inverse[j][k] for j in range(n)) == int(i == k)
    r = [bq[i] - sum(aq[i][j] * xq[j] for j in range(n)) for i in range(n)]
    rho = max_abs(r) / max_abs(bq)
    forward = max_abs([v - w for v, w in zip(xq, target)]) / max_abs(target)
    condition = infinity_norm(aq) * infinity_norm(inverse)
    assert forward <= condition * rho
    return {
        "n": n,
        "exact_evaluated_relative_residual_inf": float(rho),
        "float_evaluated_relative_residual_inf": float(np.linalg.norm(b - a @ x, np.inf) / np.linalg.norm(b, np.inf)),
        "relative_forward_error_represented_problem_inf": float(forward),
        "max_abs_error_vs_ideal_ones": float(max_abs([v - 1 for v in xq])),
        "max_abs_input_rounding_solution_shift": float(max_abs([v - 1 for v in target])),
        "condition_number_inf_represented_problem": float(condition),
        "condition_times_relative_residual": float(condition * rho),
        "relative_matrix_rounding_inf": float(infinity_norm([[aq[i][j] - ideal_a[i][j] for j in range(n)] for i in range(n)]) / infinity_norm(ideal_a)),
        "relative_rhs_rounding_inf": float(max_abs([v - w for v, w in zip(bq, ideal_b)]) / max_abs(ideal_b)),
        "exact_solution_inverse_and_bound_checks_passed": True,
    }


if __name__ == "__main__":
    rows = [run(n) for n in [2, 4, 6, 8, 10, 12]]
    print(json.dumps({"experiment": "residual_vs_forward_error", "python": platform.python_version(),
                      "numpy": np.__version__, "rows": rows,
                      "all_exact_checks_passed": True}, indent=2))
