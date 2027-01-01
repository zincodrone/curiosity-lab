"""Same-trajectory subsampling control for diffusion estimation. Original CC0.
Requires NumPy/SciPy. Prints JSON; no file IO. No likelihood fit performed.
"""
import json
import math
import numpy as np
from scipy.sparse import diags


def moments(n,dt):
    a=.4*dt+.005;b=-.0025
    covariance=diags([np.full(n-1,b),np.full(n,a),np.full(n-1,b)],[-1,0,1],format='csr')
    weights=diags([np.full(n-1,1/(n-1)),np.full(n,1/n),np.full(n-1,1/(n-1))],[-1,0,1],format='csr')/(2*dt)
    product=weights@covariance;p2=product@product
    variance=2*float(p2.diagonal().sum());fourth=48*float((p2@p2).diagonal().sum())+3*variance**2
    assert abs(float(product.diagonal().sum())-.2)<1e-13
    return variance,fourth


def main():
    n=10000;dt=.001;trials=4096;factors=[1,10,100]
    rng=np.random.default_rng(202612311902);values={f:[] for f in factors}
    for start in range(0,trials,32):
        size=min(32,trials-start)
        physical=np.column_stack((np.zeros(size),np.cumsum(rng.normal(0,math.sqrt(.4*dt),size=(size,n)),axis=1)))
        observed=physical+rng.normal(0,.05,size=(size,n+1))
        for factor in factors:
            increments=np.diff(observed[:,::factor],axis=1)
            estimate=(np.mean(increments**2,axis=1)+2*np.mean(increments[:,1:]*increments[:,:-1],axis=1))/(2*dt*factor)
            values[factor].extend(estimate.tolist())
    arrays={f:np.array(v) for f,v in values.items()};rows=[]
    for factor in factors:
        v=arrays[factor];variance,fourth=moments(n//factor,dt*factor)
        se=math.sqrt(variance/trials);vse=math.sqrt((fourth-(trials-3)/(trials-1)*variance**2)/trials)
        assert abs(float(np.mean(v))-.2)<6*se
        assert abs(float(np.var(v,ddof=1))-variance)<6*vse
        difference=v-arrays[1]
        rows.append(dict(subsampling_factor=factor,interval=dt*factor,retained_positions=n//factor+1,
            exact_expectation=.2,exact_standard_deviation=math.sqrt(variance),
            empirical_mean=float(np.mean(v)),empirical_standard_deviation=float(np.std(v,ddof=1)),
            mean_standard_error=se,variance_standard_error=vse,
            paired_mean_difference_from_full=float(np.mean(difference)),
            paired_difference_standard_error=float(np.std(difference,ddof=1)/math.sqrt(trials)),
            correlation_with_full=float(np.corrcoef(v,arrays[1])[0,1])))
    return dict(experiment='same_trajectory_subsample_control',true_diffusion=.2,
        localization_sd=.05,duration=10,shared_high_rate_trajectories=trials,rows=rows,
        no_new_noise_on_subsampling=True,likelihood_not_implemented=True,
        validation=dict(analytic_mean_variance_checks=6,all_assertions_passed=True))


if __name__=='__main__':print(json.dumps(main(),indent=2))
