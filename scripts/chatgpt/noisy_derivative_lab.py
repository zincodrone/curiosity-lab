"""Curiosity Lab: smaller spacing can worsen a noisy derivative. CC0.

Requires NumPy and SciPy. Prints JSON; writes no files. Synthetic sin(x) data.
Each estimator uses eight independent noisy readings per estimate.
"""
from fractions import Fraction as F
import json
import math
import numpy as np
from scipy.optimize import minimize_scalar

SIGMA=1e-3
TRIALS=20000


def theory(h,order):
    if order==2:
        mean=math.sin(h)/h
        variance=SIGMA**2/(8*h*h)
    else:
        mean=(8*math.sin(h)-math.sin(2*h))/(6*h)
        variance=65*SIGMA**2/(144*h*h)
    bias=mean-1
    return bias,variance,bias*bias+variance


def run(order,child):
    if order==2:
        offsets=[-1]*4+[1]*4
        coefficients=[F(-1,8)]*4+[F(1,8)]*4
        norm=F(1,8)
    else:
        offsets=[-2,-2,-1,-1,1,1,2,2]
        coefficients=[F(1,24)]*2+[F(-1,3)]*2+[F(1,3)]*2+[F(-1,24)]*2
        norm=F(65,144)
    for degree in range(order+1):
        assert sum(c*F(x)**degree for c,x in zip(coefficients,offsets))==int(degree==1)
    assert sum(c*c for c in coefficients)==norm
    coefficients=np.array([float(c) for c in coefficients])
    offsets=np.array(offsets)
    rng=np.random.default_rng(child)
    rows=[]
    for h in np.logspace(-4,0,41):
        h=float(h)
        readings=np.sin(offsets*h)+rng.normal(0,SIGMA,(TRIALS,8))
        estimates=readings@(coefficients/h)
        errors=estimates-1
        empirical_mse=float(np.mean(errors**2))
        bias,variance,mse=theory(h,order)
        se=math.sqrt((2*variance**2+4*bias*bias*variance)/TRIALS)
        z=(empirical_mse-mse)/se
        assert abs(z)<5
        rows.append(dict(spacing=h,theoretical_bias=bias,theoretical_variance=variance,
                         theoretical_RMSE=math.sqrt(mse),empirical_RMSE=math.sqrt(empirical_mse),
                         theoretical_MSE=mse,empirical_MSE=empirical_mse,
                         MSE_standard_error=se,MSE_z=z))
    optimum=minimize_scalar(lambda logh:theory(math.exp(logh),order)[2],
                            bounds=(math.log(1e-4),0),method='bounded',options={'xatol':1e-12})
    assert optimum.success
    h=math.exp(float(optimum.x))
    assert theory(h,order)[2]<=min(row['theoretical_MSE'] for row in rows)
    return dict(order=order,readings_per_estimate=8,distinct_locations=len(set(offsets)),
                exact_dimensionless_noise_weight_norm_squared=str(norm),
                optimal_spacing_in_tested_interval=h,
                optimal_theoretical_RMSE=math.sqrt(theory(h,order)[2]),
                furthest_optimal_sample_distance=h*max(abs(offsets)),rows=rows)


if __name__=='__main__':
    children=np.random.SeedSequence(2026123105).spawn(2)
    models=[run(order,child) for order,child in zip([2,4],children)]
    print(json.dumps(dict(experiment='noisy_numerical_derivative',noise_standard_deviation=SIGMA,
                          trials_per_spacing_and_estimator=TRIALS,simulation_seed=2026123105,
                          exact_target_derivative=1,models=models,all_assertions_passed=True),indent=2))
