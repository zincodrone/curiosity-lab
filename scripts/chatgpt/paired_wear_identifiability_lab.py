#!/usr/bin/env python3
"""CC0. Shared gamma frailty identifies wear only within the assumed model.
Run: python3 paired_wear_identifiability_lab.py > paired_wear_identifiability_results.json
No file or network access. Requires NumPy, SciPy and SymPy.
"""
import json
import numpy as np
from scipy.stats import kendalltau,norm
import sympy as s


def taus(arr):
    return np.array([kendalltau(v[:,0],v[:,1],method='asymptotic').statistic for v in arr])


def main():
    a,b,t,u=s.symbols('a b t u',positive=True)
    h=s.exp(b*t)-1;survival=(1+h)**(-a)
    assert s.simplify(survival-s.exp(-a*b*t))==0
    joint=(s.exp(b*t)+s.exp(b*u)-1)**(-a)
    assert s.simplify(joint.subs(u,0)-s.exp(-a*b*t))==0
    beta_second=s.simplify(s.gamma(a+2)*s.gamma(a)*s.gamma(2*a)/(s.gamma(2*a+2)*s.gamma(a)**2))
    assert s.simplify(4*beta_second-1-1/(1+2*a))==0
    rng=np.random.default_rng(1270166);shape=2.;wear=.5;rate=shape*wear;reps=4096;rows=[]
    for n in [25,50,100,200,1000]:
        null=rng.exponential(1/rate,size=(reps,n,2));tau_null=taus(null)
        # Null rank threshold calibrated from independent training batches.
        training=rng.exponential(1/rate,size=(reps,n,2));cutoff=float(np.quantile(taus(training),.95))
        g=rng.gamma(shape,1.,size=(reps,n));e=rng.exponential(size=(reps,n,2))
        lifetimes=np.log1p(e/g[:,:,None])/wear
        tau=taus(lifetimes)
        expected_tau=1/(1+2*shape)
        assert abs(tau.mean()-expected_tau)<6*tau.std(ddof=1)/np.sqrt(reps)
        rho_hat=1/lifetimes.mean(axis=(1,2));tau_positive=np.maximum(tau,0)
        b_hat=2*rho_hat*tau_positive/(1-tau_positive)
        a_hat=np.where(tau>0,(1/np.maximum(tau,1e-30)-1)/2,np.inf)
        rows.append(dict(pairs=n,replications=reps,mean_kendall_tau=float(tau.mean()),expected_tau=expected_tau,
                         calibrated_one_sided_tau_cutoff=cutoff,null_rejection=float(np.mean(tau_null>cutoff)),
                         wear_model_rejection=float(np.mean(tau>cutoff)),nonpositive_tau_fraction=float(np.mean(tau<=0)),
                         wear_rate_estimate_median=float(np.median(b_hat)),
                         wear_rate_estimate_5_95=np.quantile(b_hat,[.05,.95]).tolist(),
                         frailty_shape_estimate_median=float(np.median(a_hat))))
    g=rng.gamma(shape,1.,size=200000);ee=rng.exponential(size=(200000,2));tt=np.log1p(ee/g[:,None])/wear
    joint_checks=[]
    for x,y in [(.5,.5),(1.,1.),(.5,2.)]:
        p=(np.exp(wear*x)+np.exp(wear*y)-1)**(-shape)
        observed=float(np.mean((tt[:,0]>x)&(tt[:,1]>y)))
        assert abs(observed-p)<6*np.sqrt(p*(1-p)/len(tt))
        joint_checks.append(dict(t1=x,t2=y,predicted=float(p),observed=observed))
    print(json.dumps(dict(model=dict(shared_gamma_shape=shape,frailty_rate=1,exponential_wear_rate=wear,
                                     common_exponential_population_rate=rate),
                         identifiability=dict(joint_survival=str(joint),tau='1/(1+2a)',
                                              shape_from_tau='(1/tau-1)/2',wear_curve_from_survival='H(t)=S(t)^(-1/a)-1'),
                         power_and_estimation=rows,joint_survival_checks=joint_checks,reproducibility_seed=1270166,
                         validation='Symbolic marginal/joint/tau identities, three joint-survival probabilities and all Kendall-mean checks passed',
                         limits='Gamma shared frailty with fixed rate scale and conditional independence; unknown causal mechanism not identified outside this model; finite Monte Carlo rank calibration, not universal test power'),indent=2))


if __name__=='__main__':main()
