#!/usr/bin/env python3
"""CC0. Exact minimum-border equal-area zoning, and null selection effects.
Run: python3 minimum_border_zoning_lab.py > minimum_border_zoning_results.json
No file or network access. Requires NumPy and SciPy.

Eight zones of area eight have perimeter >=12 each, so total internal
border length >=(8*12-32)/2=32. At equality, every zone is a 2x4 rectangle,
its rotation, or a 3x3 square missing a corner. All placements and exact
cover tilings of these shapes are enumerated below; no heuristic search.
"""
import json
from functools import lru_cache
from itertools import product
import numpy as np
from scipy.stats import t as student_t


def recursive(rect,depth):
    r0,r1,c0,c1=rect
    if not depth:return [(rect,)]
    out=[]
    for halves in [[(r0,(r0+r1)//2,c0,c1),((r0+r1)//2,r1,c0,c1)],
                   [(r0,r1,c0,(c0+c1)//2),(r0,r1,(c0+c1)//2,c1)]]:
        for a,b in product(recursive(halves[0],depth-1),recursive(halves[1],depth-1)):
            out.append(tuple(sorted(a+b)))
    return out


def perimeter(mask):
    p=0
    for i in range(64):
        if (mask>>i)&1:
            r,c=divmod(i,8)
            for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)]:
                rr,cc=r+dr,c+dc
                if not(0<=rr<8 and 0<=cc<8) or not((mask>>(rr*8+cc))&1):p+=1
    return p


def main():
    shapes=set()
    for h,w in [(2,4),(4,2)]:
        for r in range(9-h):
            for c in range(9-w):shapes.add(sum(1<<((r+i)*8+c+j) for i in range(h) for j in range(w)))
    for r in range(6):
        for c in range(6):
            for missing in [(0,0),(0,2),(2,0),(2,2)]:
                shapes.add(sum(1<<((r+i)*8+c+j) for i in range(3) for j in range(3) if (i,j)!=missing))
    assert len(shapes)==214
    assert all(m.bit_count()==8 and perimeter(m)==12 for m in shapes)
    by_cell=[[m for m in sorted(shapes) if (m>>i)&1] for i in range(64)]
    full=(1<<64)-1
    @lru_cache(None)
    def completions(mask):
        if mask==full:return ((),)
        remaining=full^mask;i=(remaining&-remaining).bit_length()-1;out=[]
        for piece in by_cell[i]:
            if not(mask&piece):
                for tail in completions(mask|piece):out.append(tuple(sorted((piece,)+tail)))
        return tuple(out)
    compact=sorted(set(completions(0)));assert len(compact)==36
    for part in compact:
        assert len(part)==8 and sum(m.bit_count() for m in part)==64
        covered=0
        for m in part:assert not(covered&m);covered|=m
        assert covered==full and (sum(perimeter(m) for m in part)-32)//2==32
    rect=[]
    for p in sorted(set(recursive((0,8,0,8),3))):
        rect.append(tuple(sorted(sum(1<<(r*8+c) for r in range(a,b) for c in range(u,v)) for a,b,u,v in p)))
    rect=sorted(set(rect));assert len(rect)==82
    all_parts=sorted(set(rect+compact));index={p:i for i,p in enumerate(all_parts)}
    masks=np.array([[[1. if (zone>>i)&1 else 0. for i in range(64)] for zone in p] for p in all_parts])/8
    borders=np.array([(sum(perimeter(m) for m in p)-32)//2 for p in all_parts])
    families={'fixed_rows':[index[tuple(sorted(sum(1<<(r*8+c) for c in range(8)) for r in range(8)))]],
              'all_82_rectangles':[index[p] for p in rect],
              'all_global_minimum_border':[index[p] for p in compact]}
    for cap in [32,38,44,50,56]:families['recursive_cap_'+str(cap)]=[index[p] for p in rect if borders[index[p]]<=cap]
    rng=np.random.default_rng(1270155);n=20000;scores={name:[] for name in families}
    weight=masks.reshape(-1,64).T
    for start in range(0,n,500):
        x=rng.normal(size=(500,64));y=rng.normal(size=(500,64))
        xm=(x@weight).reshape(500,len(all_parts),8);ym=(y@weight).reshape(500,len(all_parts),8)
        xm-=xm.mean(axis=2,keepdims=True);ym-=ym.mean(axis=2,keepdims=True)
        rho=np.sum(xm*ym,axis=2)/np.sqrt(np.sum(xm*xm,axis=2)*np.sum(ym*ym,axis=2))
        for name,indices in families.items():scores[name].append(np.max(abs(rho[:,indices]),axis=1))
    tt=student_t.ppf(.975,6);threshold=float(tt/np.sqrt(tt*tt+6));out=[]
    for name,chunks in scores.items():
        z=np.concatenate(chunks);cutoff=float(np.quantile(z[:n//2],.95))
        out.append(dict(family=name,candidate_partitions=len(families[name]),
                        median_best_absolute_correlation=float(np.median(z)),
                        fraction_over_single_zoning_5pct_cutoff=float(np.mean(z>threshold)),
                        calibration_95pct_best_correlation=cutoff,
                        independent_half_fraction_over_calibrated_cutoff=float(np.mean(z[n//2:]>cutoff))))
    fixed=next(z for z in out if z['family']=='fixed_rows')['fraction_over_single_zoning_5pct_cutoff']
    assert abs(fixed-.05)<6*np.sqrt(.05*.95/n)
    print(json.dumps(dict(grid=8,zones=8,cells_per_zone=8,global_minimum_internal_border=32,
                         minimum_perimeter_shape_placements=len(shapes),global_minimum_border_tilings=len(compact),
                         nonrectangular_minimum_border_tilings=sum(any(perimeter(m)==12 and
                             (max(i//8 for i in range(64) if (m>>i)&1)-min(i//8 for i in range(64) if (m>>i)&1)+1)==3 for m in p) for p in compact),
                         recursive_partitions=len(rect),distinct_combined_partitions=len(all_parts),
                         maps=n,reproducibility_seed=1270155,single_zoning_cutoff=threshold,families=out,
                         minimum_border_tilings=[[str(m) for m in p] for p in compact],
                         validation='Complete minimum-perimeter shape classification/exact covers, partition/border controls and fixed-zoning null-rate check passed',
                         limits='Global optimum only at border cap32; looser-cap searches restricted to82 recursive rectangles; independent Gaussian noise maps, not real geographic data'),indent=2))


if __name__=='__main__':main()
