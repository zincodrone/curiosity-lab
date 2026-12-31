"""Curiosity Lab: three explicit random-chord protocols. Original work: CC0.

Requires NumPy. Prints JSON; writes no files. Synthetic unit-circle geometry.
"""
import json
import math
import numpy as np

N = 500_000
SEED = 20261230


def endpoints_from_midpoints(mid):
    radius = np.linalg.norm(mid, axis=1)
    angle = np.arctan2(mid[:, 1], mid[:, 0])
    tangent = np.column_stack((-np.sin(angle), np.cos(angle)))
    half_length = np.sqrt(np.maximum(0, 1 - radius ** 2))
    return mid + half_length[:, None] * tangent, mid - half_length[:, None] * tangent


def generate(method, rng, n):
    if method == 'uniform_endpoints':
        angles = rng.uniform(0, 2 * math.pi, (n, 2))
        return np.column_stack((np.cos(angles[:, 0]), np.sin(angles[:, 0]))), np.column_stack((np.cos(angles[:, 1]), np.sin(angles[:, 1])))
    if method == 'uniform_radius_midpoint':
        angle = rng.uniform(0, 2 * math.pi, n)
        radius = rng.uniform(0, 1, n)
        mid = radius[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))
    else:
        # Rejection from a uniform square produces a uniform point in the disk.
        blocks = []
        count = 0
        while count < n:
            square = rng.uniform(-1, 1, (n, 2))
            disk = square[np.sum(square ** 2, axis=1) < 1]
            blocks.append(disk)
            count += len(disk)
        mid = np.concatenate(blocks)[:n]
    return endpoints_from_midpoints(mid)


def run():
    children = np.random.SeedSequence(SEED).spawn(3)
    rows = []
    for method, child, exact_prob, exact_mean in zip(
            ['uniform_endpoints', 'uniform_radius_midpoint', 'uniform_area_midpoint'],
            children, [1 / 3, 1 / 2, 1 / 4], [4 / math.pi, math.pi / 2, 4 / 3]):
        rng = np.random.default_rng(child)
        a, b = generate(method, rng, N)
        midpoint = (a + b) / 2
        radius = np.linalg.norm(midpoint, axis=1)
        lengths = np.linalg.norm(a - b, axis=1)
        long = lengths > math.sqrt(3)
        p = float(np.mean(long))
        se = math.sqrt(exact_prob * (1 - exact_prob) / N)
        geom_error = float(np.max(np.abs(lengths - 2 * np.sqrt(np.maximum(0, 1 - radius ** 2)))))
        circle_error = max(float(np.max(np.abs(np.linalg.norm(a, axis=1) - 1))),
                           float(np.max(np.abs(np.linalg.norm(b, axis=1) - 1))))
        classification_disagreements = int(np.count_nonzero(long != (radius < 0.5)))
        cdf_checks = []
        for threshold in [0.1, 0.25, 0.5, 0.75, 0.9]:
            expected = (2 / math.pi * math.asin(threshold) if method == 'uniform_endpoints'
                        else threshold if method == 'uniform_radius_midpoint' else threshold ** 2)
            actual = float(np.mean(radius < threshold))
            z = (actual - expected) / math.sqrt(expected * (1 - expected) / N)
            cdf_checks.append(dict(radius=threshold, empirical=actual, exact=expected, z=z))
        mean = float(np.mean(lengths))
        mean_se = float(np.std(lengths, ddof=1) / math.sqrt(N))
        assert geom_error < 1e-10 and circle_error < 1e-12
        assert classification_disagreements == 0
        assert abs(p - exact_prob) < 5 * se
        assert abs(mean - exact_mean) < 5 * mean_se
        assert all(abs(c['z']) < 5 for c in cdf_checks)
        rows.append(dict(method=method, sample_count=N, probability=p, exact_probability=exact_prob,
                         binomial_standard_error=se, z=(p-exact_prob)/se,
                         mean_length=mean, exact_mean_length=exact_mean, mean_standard_error=mean_se,
                         max_length_identity_abs_error=geom_error, max_circle_radius_abs_error=circle_error,
                         length_vs_midpoint_classification_disagreements=classification_disagreements,
                         midpoint_radius_cdf_checks=cdf_checks))
    return dict(experiment='random_chord_protocols', numpy=np.__version__, seed=SEED,
                rng='NumPy default_rng / PCG64 with spawned SeedSequence streams',
                rows=rows, all_assertions_passed=True)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))

