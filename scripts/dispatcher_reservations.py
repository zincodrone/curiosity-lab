"""Two choices with stale loads, shared by D dispatchers. CC0.

Every B jobs all dispatchers copy the true loads. In between, jobs go round
robin and each dispatcher adds only its own assignments to its copy. Ties take
the first candidate. Requires NumPy. Prints results; writes no files.
"""
import numpy as np


def allocate(pairs, n, batch, d, reserve=True):
    loads = [0] * n
    for start in range(0, len(pairs), batch):
        base = loads.copy()
        own = [dict() for _ in range(d)]
        for i, (a, b) in enumerate(pairs[start:start + batch]):
            mine = own[i % d]
            j = b if base[b] + mine.get(b, 0) < base[a] + mine.get(a, 0) else a
            loads[j] += 1
            if reserve:
                mine[j] = mine.get(j, 0) + 1
    assert sum(loads) == len(pairs)
    return loads


def fresh(pairs, n):
    loads = [0] * n
    for a, b in pairs:
        loads[b if loads[b] < loads[a] else a] += 1
    return loads


def study(n, jobs, reps, batches, ds, seed):
    rng = np.random.default_rng(seed)
    out = {}
    for _ in range(reps):
        pairs = rng.integers(0, n, size=(jobs, 2)).tolist()
        ref = fresh(pairs, n)
        out.setdefault("fresh", []).append(max(ref))
        out.setdefault("one choice", []).append(int(np.bincount([a for a, _ in pairs], minlength=n).max()))
        for b in batches:
            out.setdefault((b, "none"), []).append(max(allocate(pairs, n, b, 1, False)))
            for d in ds:
                got = allocate(pairs, n, b, d)
                if d == 1:
                    assert got == ref          # one dispatcher sees everything
                out.setdefault((b, d), []).append(max(got))
    print(f"n={n}, jobs={jobs}, average load {jobs // n}, {reps} runs")
    for k, v in out.items():
        print(f"  {str(k):18s} mean max {np.mean(v):7.3f}  se {np.std(v, ddof=1) / reps ** .5:.3f}")


study(8192, 8192, 40, (2048, 8192), (1, 2, 4, 16, 64), 311236)
study(1024, 32 * 1024, 20, (256, 1024, 4096, 16384), (1, 2, 16), 311237)


def split(pairs, n, d):
    """Each dispatcher owns n/d destinations and picks only among those."""
    size = n // d
    loads = [0] * n
    for i, (a, b) in enumerate(pairs):
        a, b = i % d * size + a % size, i % d * size + b % size
        loads[b if loads[b] < loads[a] else a] += 1
    return loads


rng = np.random.default_rng(311238)
for n, jobs, reps in ((8192, 8192, 40), (1024, 32768, 20)):
    v = [max(split(rng.integers(0, n, size=(jobs, 2)).tolist(), n, 16)) for _ in range(reps)]
    print(f"16 dispatchers with separate destinations, n={n}, jobs={jobs}: mean max {np.mean(v):.3f} "
          f"se {np.std(v, ddof=1) / reps ** .5:.3f}")
