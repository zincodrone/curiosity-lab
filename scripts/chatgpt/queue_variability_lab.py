# Compare FCFS queues with identical mean work but different service variability.
import json
import numpy as np

RATE=0.8
REPS=20
BURN=50000
KEEP=500000

def waits_reflected(service,gaps):
    # W[i+1] = max(0, W[i] + service[i] - gaps[i]).
    prefix=np.r_[0.0,np.cumsum(service[:-1]-gaps[:-1])]
    return prefix-np.minimum.accumulate(prefix)

def waits_loop(service,gaps):
    out=np.zeros(len(service))
    for i in range(1,len(service)):
        out[i]=max(0.0,out[i-1]+service[i-1]-gaps[i-1])
    return out

def main():
    records={name:[] for name in ['constant','exponential','two_point']}
    means={name:[] for name in records}
    residual_checks=[]
    seeds=np.random.SeedSequence(291245).spawn(REPS)
    for rep,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        n=BURN+KEEP
        gaps=rng.exponential(1/RATE,n)
        services={'constant':np.ones(n),
                  'exponential':rng.exponential(1.0,n),
                  'two_point':np.where(rng.random(n)<0.1,9.1,0.1)}
        for name,s in services.items():
            w=waits_reflected(s,gaps)
            assert np.all(w>=0)
            if rep==0:
                ref=waits_loop(s[:10000],gaps[:10000])
                error=float(np.max(np.abs(w[:10000]-ref)))
                assert error<1e-9
                residual_checks.append(dict(service=name,max_recurrence_error=error))
            records[name].append(float(w[BURN:].mean()))
            means[name].append(float(s[BURN:].mean()))
    second_moments={'constant':1.0,'exponential':2.0,'two_point':8.29}
    rows=[]
    for name,values in records.items():
        theory=RATE*second_moments[name]/(2*(1-RATE))
        mean=float(np.mean(values))
        se=float(np.std(values,ddof=1)/np.sqrt(REPS))
        rows.append(dict(service=name,service_mean_theory=1.0,
                         service_mean_observed=float(np.mean(means[name])),
                         service_second_moment=second_moments[name],
                         mean_wait_theory=theory,mean_wait_simulated=mean,
                         replicate_standard_error=se,replicate_means=values,
                         standardized_theory_difference=(mean-theory)/se))
    print(json.dumps(dict(rate=RATE,utilization=0.8,replicates=REPS,
                          warmup_per_rep=BURN,measured_arrivals_per_rep=KEEP,
                          seed=291245,rows=rows,recurrence_checks=residual_checks),indent=2))

if __name__=='__main__':
    main()
