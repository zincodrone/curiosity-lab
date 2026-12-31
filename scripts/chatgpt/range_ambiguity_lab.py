"""Curiosity Lab: range geometry, mirror ambiguity and noisy disambiguation. CC0.

Requires NumPy and SciPy. Prints JSON; writes no files. Synthetic planar data.
"""
from fractions import Fraction as F
import json
import math
import numpy as np
from scipy.optimize import least_squares


if __name__=='__main__':
    anchors=np.array([[0.,0.],[1.,0.],[2.,0.]])
    upper=np.array([.8,1.1]);lower=np.array([.8,-1.1])
    exact_upper=[(F(4,5)-i)**2+F(11,10)**2 for i in range(3)]
    exact_lower=[(F(4,5)-i)**2+F(-11,10)**2 for i in range(3)]
    assert exact_upper==exact_lower
    ranges=np.linalg.norm(anchors-upper,axis=1)
    fits=[]
    for start,truth in [([.5,2],upper),([.5,-2],lower)]:
        sol=least_squares(lambda z:np.linalg.norm(anchors-z,axis=1)-ranges,start,
                          ftol=1e-13,xtol=1e-13,gtol=1e-13)
        assert sol.success and np.max(np.abs(sol.fun))<1e-10
        assert np.linalg.norm(sol.x-truth)<1e-10
        fits.append(dict(start=start,solution=sol.x.tolist(),max_range_residual=float(np.max(np.abs(sol.fun)))))
    rng=np.random.default_rng(2026123109)
    sigma=.01;trials=100000;rows=[]
    for h in [0.,.0001,.001,.01,.03,.1]:
        a=np.array([1.,h])
        near=float(np.linalg.norm(upper-a));far=float(np.linalg.norm(lower-a))
        gap=4*1.1*h/(near+far)
        assert abs((far-near)-gap)<1e-14
        hh=F(str(h))
        assert (F(11,10)+hh)**2-(F(11,10)-hh)**2==4*F(11,10)*hh
        if hh:
            for yy in [F(11,10),F(-11,10)]:
                line_sq=F(1,25)+yy*yy
                off_sq=F(1,25)+(yy-hh)**2
                assert (line_sq-off_sq+hh*hh)/(2*hh)==yy
        expected=.5*math.erfc(gap/(2*sigma*math.sqrt(2)))
        true_upper=rng.integers(0,2,trials).astype(bool)
        observed=np.where(true_upper,near,far)+rng.normal(0,sigma,trials)
        predicted_upper=np.abs(observed-near)<=np.abs(observed-far)
        empirical=float(np.mean(predicted_upper!=true_upper))
        se=math.sqrt(expected*(1-expected)/trials)
        assert abs(empirical-expected)<5*se if se else empirical==0
        rows.append(dict(off_axis_height=h,upper_range=near,lower_range=far,range_gap=gap,
                         analytic_wrong_mirror_probability=expected,empirical_wrong_mirror_probability=empirical,
                         binomial_standard_error=se))
    print(json.dumps(dict(experiment='range_mirror_ambiguity',anchors=anchors.tolist(),upper=upper.tolist(),lower=lower.tolist(),
                          exact_squared_ranges=[str(x) for x in exact_upper],noiseless_fits=fits,
                          extra_range_noise_sigma=sigma,trials_per_height=trials,simulation_seed=2026123109,
                          fixed_hypothesis_classification_only=True,rows=rows,all_assertions_passed=True),indent=2))
