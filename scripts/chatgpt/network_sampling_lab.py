#!/usr/bin/env python3
"""CC0. Degree bias, reweighting and uniform-target walks on a 21-node star.
Run: python3 network_sampling_lab.py > network_sampling_results.json
No file or network access; requires NumPy and SciPy.
"""
import json
from fractions import Fraction as F
import numpy as np
from scipy.stats import binom


def exact_matrices(leaves):
    n = leaves + 1
    degree = [leaves] + [1]*leaves
    matrices = []
    for metropolis in [False, True]:
        p = [[F(0) for _ in range(n)] for _ in range(n)]
        for i in range(n):
            neighbors = range(1,n) if i == 0 else [0]
            for j in neighbors:
                p[i][j] = F(1,2*degree[i]) * (min(F(1),F(degree[i],degree[j])) if metropolis else 1)
            p[i][i] = 1-sum(p[i])
        pi = [F(1,n)]*n if metropolis else [F(d,2*leaves) for d in degree]
        for i in range(n):
            assert sum(p[i]) == 1
            for j in range(n):
                assert p[i][j] >= 0
                assert pi[i]*p[i][j] == pi[j]*p[j][i]
        for j in range(n):
            assert sum(pi[i]*p[i][j] for i in range(n)) == pi[j]
        matrices.append((np.array(p,dtype=float), np.array(pi,dtype=float)))
    return np.array(degree), matrices


def asymptotic_variance(p, pi, centered):
    assert abs(pi @ centered) < 1e-12
    z = np.linalg.solve(np.eye(len(pi))-p+np.ones((len(pi),1))*pi,centered)
    return float(2*np.dot(pi*centered,z)-np.dot(pi,centered**2))


def summary(values):
    return dict(mean=float(values.mean()), sd=float(values.std(ddof=1)),
                mean_se=float(values.std(ddof=1)/np.sqrt(len(values))))


def validate(values, expected_mean, expected_variance):
    s = summary(values)
    assert abs(s['mean']-expected_mean) < 6*s['mean_se']
    centered = values-values.mean()
    v = float(values.var(ddof=1))
    se = np.sqrt(max(0.,(np.mean(centered**4)-v*v))/len(values))
    assert abs(v-expected_variance) < 6*se


def main():
    leaves, trials, seed = 20, 4096, 123121
    horizons = [128,512,2048,8192]
    degree, matrices = exact_matrices(leaves)
    mu = F(2*leaves,leaves+1)
    biased_mu = F(leaves+1,2)
    ew = F(leaves+1,2*leaves)
    # On this lazy star, hub indicators under the ordinary walk are IID
    # Bernoulli(1/2). Reweighting's delta-method influence has values ±19/21.
    ratio_av = (F(leaves-1,leaves+1)/ew)**2
    mh_variance = F(leaves*(leaves-1)**2,(leaves+1)**2)
    lam = F(leaves-1,2*leaves)
    mh_tau = (1+lam)/(1-lam)
    mh_av = mh_variance*mh_tau
    rw_p,rw_pi = matrices[0]
    mh_p,mh_pi = matrices[1]
    influence = (degree-float(mu))/degree
    assert abs(asymptotic_variance(rw_p,rw_pi,influence)/float(ew)**2-float(ratio_av)) < 1e-11
    assert abs(asymptotic_variance(mh_p,mh_pi,degree-float(mu))-float(mh_av)) < 1e-10

    rng = np.random.default_rng(seed)
    # Start both chains at their own stationary distributions: no burn-in claim.
    rw = np.where(rng.random(trials)<.5,0,rng.integers(1,leaves+1,trials))
    mh = rng.integers(0,leaves+1,trials)
    hub_rw = np.zeros(trials,dtype=np.int64)
    hub_mh = np.zeros(trials,dtype=np.int64)
    visits = [np.zeros(leaves+1,dtype=np.int64) for _ in range(2)]
    results = []
    for t in range(1,max(horizons)+1):
        # The current state counts as one observed sample, including rejections.
        hub_rw += rw==0
        hub_mh += mh==0
        visits[0] += np.bincount(rw,minlength=leaves+1)
        visits[1] += np.bincount(mh,minlength=leaves+1)
        if t in horizons:
            raw = 1+(leaves-1)*hub_rw/t
            weighted = t/(t-hub_rw+hub_rw/leaves)
            uniform = 1+(leaves-1)*hub_mh/t
            k = np.arange(t+1)
            prob = binom.pmf(k,t,.5)
            assert abs(prob.sum()-1)<1e-12
            assert abs(prob@k-t/2)<1e-9
            possible = t/(t-k+k/leaves)
            ratio_mean = float(prob@possible)
            ratio_var = float(prob@((possible-ratio_mean)**2))
            lag = np.arange(1,t)
            mh_finite_var = float(mh_variance)/t*(1+2*np.sum((1-lag/t)*float(lam)**lag))
            validate(raw,float(biased_mu),(leaves-1)**2/(4*t))
            validate(weighted,ratio_mean,ratio_var)
            validate(uniform,float(mu),mh_finite_var)
            results.append(dict(samples=t,unweighted_walk=summary(raw),
                                inverse_degree_ratio=summary(weighted),
                                uniform_metropolis=summary(uniform),
                                predicted=dict(ratio_mean=ratio_mean,ratio_sd=np.sqrt(ratio_var),
                                               metropolis_mean=float(mu),metropolis_sd=np.sqrt(mh_finite_var))))
        proposal_rw = np.where(rw==0,rng.integers(1,leaves+1,trials),0)
        rw = np.where(rng.random(trials)<.5,proposal_rw,rw)
        proposal_mh = np.where(mh==0,rng.integers(1,leaves+1,trials),0)
        acceptance = np.where(mh==0,.5,.5/leaves)
        mh = np.where(rng.random(trials)<acceptance,proposal_mh,mh)

    print(json.dumps(dict(graph='Star with one hub and 20 leaves, no loops in the underlying graph',
        settings=dict(trials=trials,seed=seed,horizons=horizons,laziness=.5,
                      numpy_version=np.__version__,initialization='Each chain stationary'),
        exact=dict(node_uniform_mean_degree=str(mu),ordinary_walk_mean_degree=str(biased_mu),
                   uniform_hub_probability=str(F(1,leaves+1)),ordinary_walk_hub_probability='1/2',
                   ratio_asymptotic_variance=str(ratio_av),metropolis_asymptotic_variance=str(mh_av),
                   metropolis_degree_autocorrelation_factor=str(mh_tau),
                   asymptotic_variance_ratio=str(mh_av/ratio_av)),
        results=results,final_all_node_occupancy=[(v/v.sum()).tolist() for v in visits],
        validation='Exact stochasticity, stationarity and detailed balance for both 21x21 matrices; two independent Poisson solves; twelve finite-sample mean/variance controls all passed',
        limits='One star and one observable; ratio is consistent but finite-sample biased; stationary initialization removes burn-in'),indent=2))


if __name__=='__main__':
    main()
