"""All ways to cut an 8x8 grid into eight connected eight-cell zones, up to a border cap,
and the best correlation such a search finds in pure noise.
CC0. NumPy and SciPy; fixed seed; writes no files. Run: python3 border_cap_zoning.py 36
"""
import sys
import numpy as np
from scipy.stats import t as student

NB = [sum(1 << (r+a)*8 + c+b for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= r+a < 8 and 0 <= c+b < 8) for r in range(8) for c in range(8)]
FULL = (1 << 64) - 1; COL0 = sum(1 << 8*i for i in range(8)); COL7 = COL0 << 7


def spread(m): return ((m << 8) | (m >> 8) | ((m & ~COL7) << 1) | ((m & ~COL0) >> 1)) & FULL


def perimeter(m):
    inner = (m & (m >> 8)).bit_count() + (m & ((m & ~COL0) >> 1)).bit_count()
    return 4 * m.bit_count() - 2 * inner


def shapes(limit):
    """Every connected eight-cell set, grown one cell at a time; keep short perimeters."""
    level = {1 << i for i in range(64)}
    for _ in range(7):
        new = set()
        for m in level:
            edge = spread(m) & ~m
            while edge: b = edge & -edge; new.add(m | b); edge ^= b
        level = new
    return len(level), [(m, perimeter(m)) for m in level if perimeter(m) <= limit]


def fillable(free):
    """Every connected empty region must hold a multiple of eight cells."""
    while free:
        g = free & -free
        while (h := (g | spread(g)) & free) != g: g = h
        if g.bit_count() % 8: return False
        free ^= g
    return True


def tilings(cap):
    total, keep = shapes(12 + 2 * (cap - 32)); low = [[] for _ in range(64)]
    for m, p in keep: low[(m & -m).bit_length() - 1].append((p - 12, m))
    for l in low: l.sort()
    out = []; known = {}

    def go(used, slack, zones):
        if used == FULL: out.append((2 * (cap - 32) - slack, zones)); return
        free = FULL ^ used; i = (free & -free).bit_length() - 1
        for extra, m in low[i]:
            if extra > slack: break
            if m & used: continue
            u = used | m; ok = known.get(u)
            if ok is None: ok = known[u] = fillable(FULL ^ u)
            if ok: go(u, slack - extra, zones + (m,))
    go(0, 2 * (cap - 32), ())
    print('connected eight-cell placements', total, 'within perimeter limit', len(keep), flush=True)
    return out


def main(cap, maps=4000):
    found = tilings(cap); border = np.array([32 + e // 2 for e, _ in found])
    rng = np.random.default_rng(77); x, y = rng.normal(size=(2, 64, maps)); z = lambda q: 2 * student.sf(q * np.sqrt(6 / (1 - q * q)), 6)
    cut = student.ppf(.975, 6); cut /= np.sqrt(6 + cut * cut); best = np.zeros(maps); order = np.argsort(border, kind='stable')
    bits = np.array([[[m >> i & 1 for i in range(64)] for m in found[j][1]] for j in order], np.float32) if len(found) < 400000 else None
    done = 0; pick = np.zeros(maps)
    for L in range(32, cap + 1):
        n = int((border == L).sum())
        for s in range(done, done + n, 500):
            b = bits[s:min(s + 500, done + n)]; u = b @ x.astype(np.float32); v = b @ y.astype(np.float32)
            u -= u.mean(1, keepdims=True); v -= v.mean(1, keepdims=True)
            r = abs((u * v).sum(1)) / np.sqrt((u * u).sum(1) * (v * v).sum(1)); best = np.maximum(best, r.max(0))
        done += n; med = float(np.median(best))
        sub = rng.choice(done, min(36, done), replace=False); b = bits[sub]; u = b @ x; v = b @ y; u -= u.mean(1, keepdims=True); v -= v.mean(1, keepdims=True)
        few = (abs((u * v).sum(1)) / np.sqrt((u * u).sum(1) * (v * v).sum(1))).max(0)
        print(f'cap {L}: new {n} total {done} median best |r| {med:.4f} over cut-off {(best > cut).mean():.4f} 95% {np.quantile(best, .95):.4f} '
              f'equivalent independent tries {np.log(.5) / np.log1p(-z(med)):.1f} | 36 random members: median {np.median(few):.4f}', flush=True)


if __name__ == '__main__': main(int(sys.argv[1]) if len(sys.argv) > 1 else 36)
