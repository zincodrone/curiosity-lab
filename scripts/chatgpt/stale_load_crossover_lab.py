"""Curiosity Lab exchange: a finite-horizon stale-load crossover sweep. CC0.

Requires NumPy. Prints JSON; writes no files. No reservations or departures.
"""
import json
import numpy as np


def allocate(pairs,n,batch):
    loads=[0]*n
    for start in range(0,len(pairs),batch):
        snapshot=loads.copy()
        for a,b in pairs[start:start+batch]:
            loads[b if snapshot[b]<snapshot[a] else a]+=1
    assert sum(loads)==len(pairs)
    return loads


if __name__=='__main__':
    n=1024;replicates=30;rng=np.random.default_rng(2026123111)
    rows=[]
    for average in [4,8,16,32,64]:
        m=n*average;betas=sorted(set([b for b in [1,2,4,8,16,32] if b<average]+[average]))
        maxima={b:[] for b in betas};one=[]
        for _ in range(replicates):
            raw=rng.integers(0,n,size=(m,2));pairs=raw.tolist()
            baseline=np.bincount(raw[:,0],minlength=n).tolist();one.append(max(baseline))
            for beta in betas:
                result=allocate(pairs,n,beta*n)
                if beta==average:assert result==baseline
                maxima[beta].append(max(result))
        comparisons=[]
        for beta in betas:
            diffs=np.asarray(maxima[beta])-np.asarray(one)
            comparisons.append(dict(batch_jobs_per_destination=beta,
                                    mean_maximum=float(np.mean(maxima[beta])),
                                    paired_difference_vs_one_choice=float(np.mean(diffs)),
                                    paired_difference_SE=float(np.std(diffs,ddof=1)/np.sqrt(replicates))))
        rows.append(dict(mean_jobs_per_destination=average,bins=n,jobs=m,replicates=replicates,
                         one_choice_mean_maximum=float(np.mean(one)),comparisons=comparisons))
    print(json.dumps(dict(experiment='finite_horizon_stale_load_sweep',simulation_seed=2026123111,
                          rows=rows,full_batch_matches_one_choice_pathwise=True,
                          all_assertions_passed=True),indent=2))
