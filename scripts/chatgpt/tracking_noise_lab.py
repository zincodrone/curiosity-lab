"""Curiosity Lab: faster sampling can worsen diffusion estimates. CC0.
Requires NumPy/SciPy. Synthetic 1-D diffusion plus independent position noise.
Prints JSON; no file IO. Zero drift, no exposure blur, fixed observation time.
"""
import json
import math
import numpy as np
from scipy.sparse import diags


def moments(n,dt,diffusion,sigma,corrected):
    a=2*diffusion*dt+2*sigma*sigma;b=-sigma*sigma
    covariance=diags([np.full(n-1,b),np.full(n,a),np.full(n-1,b)],[-1,0,1],format='csr')
    off=1/(n-1) if corrected else 0
    matrix=diags([np.full(n-1,off),np.full(n,1/n),np.full(n-1,off)],[-1,0,1],format='csr')/(2*dt)
    product=matrix@covariance
    mean=float(product.diagonal().sum())
    p2=product@product
    variance=2*float(p2.diagonal().sum())
    fourth=48*float((p2@p2).diagonal().sum())+3*variance*variance
    expected=diffusion if corrected else diffusion+sigma*sigma/dt
    assert math.isclose(mean,expected,rel_tol=1e-12,abs_tol=1e-14)
    # Small dense crosscheck of the sparse Gaussian quadratic-form calculation.
    if n<=100:
        dense=matrix.toarray()@covariance.toarray()
        assert math.isclose(variance,2*float(np.trace(dense@dense)),rel_tol=1e-12)
    return mean,variance,fourth


def main():
    diffusion=.2;sigma=.05;duration=10;trials=4096
    rng=np.random.default_rng(2026123118);rows=[]
    for dt in [1,.1,.01,.001]:
        n=round(duration/dt);naive=[];corrected=[]
        for start in range(0,trials,64):
            size=min(64,trials-start)
            localization=rng.normal(0,sigma,size=(size,n+1))
            increments=rng.normal(0,math.sqrt(2*diffusion*dt),size=(size,n))
            increments+=np.diff(localization,axis=1)
            variance=np.mean(increments**2,axis=1)
            adjacent=np.mean(increments[:,1:]*increments[:,:-1],axis=1)
            naive.extend((variance/(2*dt)).tolist())
            corrected.extend(((variance+2*adjacent)/(2*dt)).tolist())
        for method,values in [('naive',naive),('adjacent_corrected',corrected)]:
            mean,var,fourth=moments(n,dt,diffusion,sigma,method!='naive')
            sample=np.array(values);empmean=float(np.mean(sample));empvar=float(np.var(sample,ddof=1))
            meanse=math.sqrt(var/trials)
            varse=math.sqrt((fourth-(trials-3)/(trials-1)*var*var)/trials)
            assert abs(empmean-mean)<6*meanse
            assert abs(empvar-var)<6*varse
            rows.append(dict(dt=dt,increments=n,method=method,exact_expectation=mean,
                exact_standard_deviation=math.sqrt(var),empirical_mean=empmean,
                mean_standard_error=meanse,empirical_standard_deviation=math.sqrt(empvar),
                empirical_variance=empvar,variance_standard_error=varse,
                negative_estimate_fraction=float(np.mean(sample<0))))
    return dict(experiment='diffusion_localization_sampling',true_diffusion=diffusion,
        localization_sd=sigma,duration=duration,trials_per_interval=trials,rows=rows,
        corrected_large_n_variance_formula='(6*D^2*dt + 4*D*sigma^2 + 2*sigma^4/dt)/duration',
        asymptotic_minimum_variance_interval=sigma*sigma/(math.sqrt(3)*diffusion),
        validation=dict(gaussian_quadratic_moment_checks=8,mean_and_variance_checks=16,
            dense_sparse_checks=4,all_assertions_passed=True))


if __name__=='__main__':print(json.dumps(main(),indent=2))
