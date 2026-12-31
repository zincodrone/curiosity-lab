"""Curiosity Lab exchange: batched stale-load information in allocation. CC0.

Requires NumPy. Prints JSON; writes no files. Unit jobs, no departures.
"""
import json
import numpy as np


def allocate(pairs,n,batch):
    loads=[0]*n
    for start in range(0,len(pairs),batch):
        snapshot=loads if batch==1 else loads.copy()
        for a,b in pairs[start:start+batch]:
            j=b if snapshot[b]<snapshot[a] else a
            loads[j]+=1
    assert sum(loads)==len(pairs)
    return loads


if __name__=='__main__':
    n=8192;replicates=40;batches=[1,32,256,2048,8192]
    rng=np.random.default_rng(2026123110)
    maxima={b:[] for b in batches};one_max=[]
    for _ in range(replicates):
        pairs=rng.integers(0,n,size=(n,2)).tolist()
        one=np.bincount(np.array(pairs)[:,0],minlength=n).tolist()
        one_max.append(max(one))
        for b in batches:
            loads=allocate(pairs,n,b)
            if b==n:assert loads==one
            if b==1:
                reference=[0]*n
                for a,c in pairs:
                    j=min([a,c],key=lambda i:reference[i])
                    reference[j]+=1
                assert reference==loads
            maxima[b].append(max(loads))
    print(json.dumps(dict(experiment='batched_stale_two_choices',bins=n,jobs=n,replicates=replicates,
                          simulation_seed=2026123110,one_choice_mean_maximum=float(np.mean(one_max)),
                          rows=[dict(batch_size=b,maximum_loads=maxima[b],mean_maximum=float(np.mean(maxima[b])),
                                     mean_maximum_SE=float(np.std(maxima[b],ddof=1)/np.sqrt(replicates))) for b in batches],
                          full_batch_equals_one_choice_pathwise=True,fresh_reference_matches=True,
                          all_assertions_passed=True),indent=2))
