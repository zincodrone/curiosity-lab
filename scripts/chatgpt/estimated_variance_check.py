# Compare final eight-block tests with known versus within-block noise variance.
import json
import numpy as np
from scipy.signal import lfilter
from scipy.stats import chi2, f

def run_case(rng,tau,trials=100000):
    m,k,gap=128,8,2800
    nu=k*(m-1)
    known_cut=chi2.ppf(0.95,k-1)
    fcut=f.ppf(0.95,k-1,nu)
    phi=0 if tau is None else np.exp(-1/tau)
    v=0 if tau is None else 0.1
    jump=phi**(gap+1)
    known_n=estimated_n=delta_sum=delta_sq=0
    variance_sum=0.0
    for start in range(0,trials,1000):
        n=min(1000,trials-start)
        means=np.empty((n,k))
        within=np.zeros(n)
        initial=np.sqrt(v)*rng.standard_normal(n)
        for b in range(k):
            innovations=rng.standard_normal((n,m))*np.sqrt(v*(1-phi*phi))
            innovations[:,0]=initial
            drift=lfilter([1.0],[1.0,-phi],innovations,axis=1)
            raw=drift+np.sqrt(0.9)*rng.standard_normal((n,m))
            means[:,b]=raw.mean(axis=1)
            within+=((raw-means[:,b,None])**2).sum(axis=1)
            initial=jump*drift[:,-1]+np.sqrt(v*(1-jump*jump))*rng.standard_normal(n)
        ss=((means-means.mean(axis=1)[:,None])**2).sum(axis=1)
        shat=within/nu
        known=(m*ss/0.9)>known_cut
        estimated=(m*ss/((k-1)*shat))>fcut
        delta=estimated.astype(int)-known.astype(int)
        known_n+=int(known.sum());estimated_n+=int(estimated.sum())
        delta_sum+=int(delta.sum());delta_sq+=int((delta*delta).sum())
        variance_sum+=float(shat.sum())
    diff=delta_sum/trials
    pair_se=np.sqrt((delta_sq-trials*diff*diff)/(trials-1)/trials)
    if tau is None:
        expected=0.9
    else:
        R=np.exp(-np.abs(np.arange(m)[:,None]-np.arange(m)[None,:])/tau)
        expected=0.9+0.1*(m-R.sum()/m)/(m-1)
    return dict(tau=tau,known_rejection=known_n/trials,estimated_rejection=estimated_n/trials,
                estimated_minus_known=diff,paired_difference_se=float(pair_se),
                mean_variance_estimate=variance_sum/trials,expected_variance_estimate=float(expected))

def main():
    rng=np.random.default_rng(291244)
    print(json.dumps(dict(trials_per_case=100000,gap=2800,blocks=8,block_size=128,
                          cases=[run_case(rng,t) for t in [None,1000,10000,100000]]),indent=2))

if __name__=='__main__':
    main()
