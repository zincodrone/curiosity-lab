#!/usr/bin/env python3
"""CC0. Independent pilot/test allocation for a dephased-pair CHSH experiment.
Run: python3 bell_pilot_budget_lab.py > bell_pilot_budget_results.json
No file or network access. Requires NumPy and SciPy.
Normal-error rejection rates below are descriptive, not strict confidence bounds.
"""
import json
import numpy as np
from scipy.stats import binom


def plan(estimate,total):
    b=np.arctan(np.clip(estimate,0,1));sz=np.sin(b);sx=np.sqrt(1-np.clip(estimate,0,1)**2*sz**2)
    nz=np.clip(np.floor(total*sz/(2*sz+2*sx)).astype(int),10,(total-20)//2)
    nx0=(total-2*nz)//2;nx1=total-2*nz-nx0
    return b,np.array([nz,nz,nx0,nx1])


def conditional(c,b,n):
    ez=np.cos(b);ex=c*np.sin(b)
    means=np.array([ez,ez,ex,-ex])
    var=np.sum((1-means**2)/n,axis=0)
    return means,2*(ez+ex),var


def draw(rng,c,b,n):
    means,expected,var=conditional(c,b,n)
    counts=rng.binomial(n,(1+means)/2)
    observed=2*counts/n-1
    score=observed[0]+observed[1]+observed[2]-observed[3]
    estimated_var=np.sum((1-observed**2)/n,axis=0)
    z=(score-2)/np.sqrt(np.maximum(estimated_var,1e-30))
    residual=score-expected;r=len(score)
    assert abs(residual.mean())<6*np.sqrt(var.sum())/r
    centered_sq=residual**2-var
    assert abs(centered_sq.mean())<6*centered_sq.std(ddof=1)/np.sqrt(r)
    return score,z,expected,var


def main():
    total=500000;repeats=4096;rng=np.random.default_rng(1270133);rows=[]
    for c in [0.,.03,.1,.25]:
        b,nn=plan(np.full(repeats,c),total)
        score,z,expected,var=draw(rng,c,b,nn)
        oracle_snr=float(((expected-2)/np.sqrt(var)).mean())
        rows.append(dict(coherence=c,pilot_pairs=0,second_pairs=total,oracle=True,
                         predicted_mean=float(expected.mean()),observed_mean=float(score.mean()),
                         expected_standardized_excess=oracle_snr,ratio_to_oracle=1. if c else None,
                         approximate_three_SE_rejection=float(np.mean(z>3)),
                         pilot_plan_has_positive_true_excess=float(np.mean(expected>2+1e-12))))
        for pilot in [500,5000,25000,50000]:
            successes=rng.binomial(pilot,(1+c)/2,size=repeats)
            est=np.clip(2*successes/pilot-1,0,1)
            b,nn=plan(est,total-pilot)
            assert np.all(nn.sum(axis=0)+pilot==total)
            score,z,expected,var=draw(rng,c,b,nn)
            # Independent deterministic integration over every pilot outcome.
            k=np.arange(pilot+1);prob=binom.pmf(k,pilot,(1+c)/2)
            assert abs(prob.sum()-1)<1e-11
            bb,n_all=plan(np.clip(2*k/pilot-1,0,1),total-pilot)
            _,es,vs=conditional(c,bb,n_all)
            mean=float(prob@es);variance=float(prob@(vs+(es-mean)**2))
            assert abs(score.mean()-mean)<6*np.sqrt(variance/repeats)
            snr=float(prob@((es-2)/np.sqrt(vs)))
            rows.append(dict(coherence=c,pilot_pairs=pilot,second_pairs=total-pilot,oracle=False,
                             predicted_mean=mean,observed_mean=float(score.mean()),
                             predicted_overall_sd=float(np.sqrt(variance)),observed_sd=float(score.std(ddof=1)),
                             expected_standardized_excess=snr,ratio_to_oracle=snr/oracle_snr if c else None,
                             approximate_three_SE_rejection=float(np.mean(z>3)),
                             pilot_plan_has_positive_true_excess=float(prob@(es>2+1e-12))))
    print(json.dumps(dict(settings=dict(total_pairs=total,repetitions=repeats,reproducibility_seed=1270133,
                                       pilot_measurement='XX product',angle='atan(clipped pilot estimate)',
                                       allocation='Estimated spread proportional, at least 10 pairs per setting'),
                         results=rows,validation='Every budget identity, conditional mean/variance control and pilot-integrated mean control passed',
                         limits='Known dephased state family, ideal independent shots, normal plug-in standard errors; no strict confidence claim; oracle uses same angle rule, not sample-cost-optimal angle'),indent=2))


if __name__=='__main__':main()
