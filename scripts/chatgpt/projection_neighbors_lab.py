"""Curiosity Lab: distance preservation can coexist with neighbor flips. CC0.
Requires NumPy/SciPy. Synthetic query0, candidates e1 and (1+gap)e2.
Gaussian projection entries N(0,1/k). Prints JSON; writes no files.
"""
import json
import math
from fractions import Fraction as F
import numpy as np
from scipy.stats import f


def main():
    rng=np.random.default_rng(2026123116);trials=100000;rows=[]
    for k in [8,32,128]:
        summaries={gap:dict(flips=0,good=0,both=0) for gap in [.01,.1,.5]}
        for start in range(0,trials,1000):
            count=min(1000,trials-start)
            a=rng.normal(size=(count,k))/math.sqrt(k)
            b=rng.normal(size=(count,k))/math.sqrt(k)
            aa=np.sum(a*a,axis=1);bb=np.sum(b*b,axis=1);ab=np.sum(a*b,axis=1)
            for gap,out in summaries.items():
                scale=1+gap;flips=scale*scale*bb<aa
                ratios=np.column_stack((np.sqrt(aa),np.sqrt(bb),
                    np.sqrt(aa+scale*scale*bb-2*scale*ab)/math.sqrt(1+scale*scale)))
                good=np.all((ratios>=.9)&(ratios<=1.1),axis=1)
                out['flips']+=int(np.sum(flips));out['good']+=int(np.sum(good));out['both']+=int(np.sum(flips&good))
        for gap,out in summaries.items():
            exact=float(f.cdf(1/(1+gap)**2,k,k));emp=out['flips']/trials
            se=math.sqrt(exact*(1-exact)/trials)
            assert abs(emp-exact)<6*se
            # Symmetry: for integer k=2 the F CDF is x/(1+x).
            if k==8:
                xx=1/(1+gap)**2
                assert math.isclose(float(f.cdf(xx,2,2)),xx/(1+xx),rel_tol=1e-14)
            rows.append(dict(projected_dimension=k,relative_neighbor_gap=gap,trials=trials,
                exact_flip_probability=exact,empirical_flip_probability=emp,flip_standard_error=se,
                all_three_distances_within_ten_percent=out['good']/trials,
                preserved_and_flipped_probability=out['both']/trials,
                flip_given_all_distances_preserved=out['both']/out['good'] if out['good'] else None,
                preserved_trials=out['good'],preserved_and_flipped_trials=out['both']))
    assert all(r['preserved_and_flipped_trials']==0 for r in rows if r['relative_neighbor_gap']==.5)
    # A deterministic linear map with orthogonal candidate images.
    # Original norms 1 and 1.01; image norms 1.006 and 1.004.
    da=F(503,500);db=F(251,250);original_b=F(101,100);eps=F(3,500)
    ratios_squared=[da*da,(db/original_b)**2,(da*da+db*db)/(1+original_b*original_b)]
    assert da>db
    assert all((1-eps)**2<=r<=(1+eps)**2 for r in ratios_squared)
    certificate=dict(original_norms=['1','101/100'],image_norms=[str(da),str(db)],
        all_pairwise_relative_error_bound=str(eps),exact_squared_ratios=[str(v) for v in ratios_squared],
        nearest_order_flipped=True,all_fraction_checks_passed=True)
    return dict(experiment='gaussian_projection_neighbor_order',ambient_dimension=256,rows=rows,
        deterministic_certificate=certificate,
        validation=dict(projected_three_point_trials=300000,probability_comparisons=9,
            exact_two_dimensional_cdf_checks=3,margin_guarantee_checks=True,all_assertions_passed=True))


if __name__=='__main__':print(json.dumps(main(),indent=2))
