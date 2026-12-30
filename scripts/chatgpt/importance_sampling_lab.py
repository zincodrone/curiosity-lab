# Estimate a rare-event-dominated product mean with exact likelihood weighting.
import json
from fractions import Fraction as F
from math import comb
import numpy as np

STEPS=100
BATCH=10000
REPS=100

def main():
    expected=F(11,10)**STEPS
    truth=float(expected)
    proposals=[F(1,2),F(13,20),F(3,4),F(17,20),F(17,22)]
    seeds=np.random.SeedSequence(291250).spawn(len(proposals))
    rows=[]
    for q,seed in zip(proposals,seeds):
        probabilities=[F(comb(STEPS,k))*q**k*(1-q)**(STEPS-k) for k in range(STEPS+1)]
        weighted=[(F(17,20)/q)**k*(F(1,4)/(1-q))**(STEPS-k) for k in range(STEPS+1)]
        assert sum(probabilities)==1
        assert sum(p*w for p,w in zip(probabilities,weighted))==expected
        second=(F(17,20)**2/q+F(1,4)**2/(1-q))**STEPS
        assert sum(p*w*w for p,w in zip(probabilities,weighted))==second
        relative_variance=(second-expected*expected)/(expected*expected)
        assert relative_variance>=0
        if q==F(17,22):
            assert relative_variance==0
            assert all(w==expected for w in weighted)
        rng=np.random.default_rng(seed)
        estimates=[]
        for _ in range(REPS):
            k=rng.binomial(STEPS,float(q),BATCH)
            logw=k*np.log(float(F(17,20)/q))+(STEPS-k)*np.log(float(F(1,4)/(1-q)))
            estimates.append(float(np.exp(logw).mean()))
        relative_errors=np.array(estimates)/truth-1
        rows.append(dict(q_fraction=str(q),q=float(q),
                         theoretical_relative_se=float(relative_variance/BATCH)**0.5,
                         relative_variance_per_draw=float(relative_variance),
                         empirical_relative_rmse=float(np.sqrt(np.mean(relative_errors**2))),
                         median_relative_absolute_error=float(np.median(np.abs(relative_errors))),
                         minimum_estimate=min(estimates),maximum_estimate=max(estimates),
                         estimates=estimates))
    print(json.dumps(dict(steps=STEPS,target_high_probability=0.5,low_factor=0.5,high_factor=1.7,
                          exact_mean=truth,draws_per_estimate=BATCH,replications=REPS,
                          root_seed=291250,proposals=rows),indent=2))

if __name__=='__main__':
    main()
