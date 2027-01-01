#!/usr/bin/env python3
"""CC0. Ordinary bootstrap failure for a Uniform(0,theta) endpoint.
Run: python bootstrap_endpoint_lab.py > bootstrap_endpoint_results.json
Requires NumPy. No network/file reads.
"""
import json
import numpy as np

def main():
    rng=np.random.default_rng(2710116);reps=16384;rows=[]
    for n in [5,10,20,50,100,500]:
        data=np.sort(rng.random((reps,n)),axis=1);maximum=data[:,-1]
        # Exact conditional bootstrap-max quantiles, avoiding resampling error.
        def quantile(p):
            k=min(n,max(1,int(np.ceil(n*p**(1/n)))));return data[:,k-1]
        lower,upper=quantile(.025),quantile(.975)
        assert np.all(upper<=maximum) and np.all(maximum<1)
        percentile_coverage=float(np.mean((lower<=1)&(1<=upper)));assert percentile_coverage==0
        exact_upper=maximum/.05**(1/n);covered=exact_upper>=1
        coverage=float(covered.mean());se=np.sqrt(.95*.05/reps)
        assert abs(coverage-.95)<6*se
        gaps=n*(1-maximum)
        for t in [.25,1.,2.]:
            expected=1-(1-t/n)**n;observed=float(np.mean(gaps<=t))
            assert abs(observed-expected)<6*np.sqrt(expected*(1-expected)/reps)
        # Direct resampling indices independently checks the bootstrap atom for one dataset.
        indices=rng.integers(0,n,size=(65536,n));boot_max=data[0,indices].max(axis=1)
        atom=1-(1-1/n)**n;observed_atom=float(np.mean(boot_max==maximum[0]))
        assert abs(observed_atom-atom)<6*np.sqrt(atom*(1-atom)/len(boot_max))
        rows.append(dict(sample_size=n,replications=reps,percentile_95_coverage=percentile_coverage,
            model_exact_one_sided_95_coverage=coverage,coverage_se=float(se),
            bootstrap_zero_gap_atom=atom,direct_resampling_atom=observed_atom,
            mean_exact_interval_width=float(np.mean(exact_upper-maximum)),
            exact_expected_interval_width=n/(n+1)*(.05**(-1/n)-1)))
    # Exhaustive index enumeration at n=3 verifies the maximum-rank probabilities.
    import itertools
    ranks=[max(v)+1 for v in itertools.product(range(3),repeat=3)]
    for k in [1,2,3]:assert sum(r<=k for r in ranks)==k**3
    n=50;sample=np.sort(rng.random(n));m=sample[-1];k=np.arange(1,n+1)
    masses=(k/n)**n-((k-1)/n)**n;assert abs(masses.sum()-1)<1e-14
    example=dict(sample_size=n,sample_maximum=float(m),bootstrap_gaps=(n*(m-sample)/m).tolist(),
                 bootstrap_masses=masses.tolist())
    print(json.dumps(dict(model='IID Uniform(0,theta), theta=1; estimator sample maximum',
        rows=rows,seed=2710116,example=example,
        exact_interval='[M, M/alpha^(1/n)] has coverage1-alpha under the uniform model',
        finite_true_gap_cdf='P(n(theta-M)/theta<=t)=1-(1-t/n)^n for 0<=t<=n',
        bootstrap_atom_limit=float(1-np.exp(-1)),
        validation='Exact conditional quantiles/support, six-SE coverage/CDF/resampling checks and exhaustive n3 index controls passed',
        limits='Continuous uniform model and raw maximum estimator; percentile method studied, not every bootstrap construction; exact interval requires the model'),indent=2))

if __name__=='__main__':main()
