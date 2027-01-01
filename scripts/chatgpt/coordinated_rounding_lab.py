"""Curiosity Lab: unbiased grid rounding with bounded prefix error. CC0.

Requires NumPy. Fixed, nonadaptive rational inputs; denominator 20.
Prints JSON; no file IO. Uses exact integer phase enumeration and
4096 independent-rounding trials per input sequence.
"""
import json
import math
import numpy as np

D=20
N=10003
TRIALS=4096


def run(name,nums,rng):
    prefix=np.cumsum(nums,dtype=np.int64)
    phases=np.arange(D,dtype=np.int64)
    rounded=(prefix[None,:]+phases[:,None])//D
    increments=np.diff(np.column_stack((np.zeros(D,dtype=np.int64),rounded)),axis=1)
    err=D*rounded-prefix
    # Exact marginal unbiasedness of each move and every prefix.
    assert np.all(np.sum(increments,axis=0)==nums)
    assert np.all(np.sum(err,axis=0)==0)
    assert np.max(np.abs(err))<D
    floor=nums//D;frac=nums%D
    assert np.all((increments==floor)|(increments==floor+1))
    marginal_squared=np.sum((D*increments-nums)**2,axis=0)
    assert np.all(marginal_squared==D*frac*(D-frac))
    var=float(np.sum(frac*(D-frac)))/(D*D)
    p=frac/D
    fourth=3*var*var+float(np.sum(p*(1-p)*(1-6*p*(1-p))))
    terminal=[];maxprefix=[]
    for start in range(0,TRIALS,64):
        size=min(64,TRIALS-start)
        u=rng.integers(0,D,size=(size,len(nums)))
        moves=(nums+u)//D
        errors=np.cumsum(D*moves-nums,axis=1)/D
        terminal.extend(errors[:,-1].tolist())
        maxprefix.extend(np.max(np.abs(errors),axis=1).tolist())
    terminal=np.array(terminal);sample_var=float(np.var(terminal,ddof=1))
    mean=float(np.mean(terminal));mean_se=math.sqrt(var/TRIALS)
    variance_se=math.sqrt((fourth-(TRIALS-3)/(TRIALS-1)*var*var)/TRIALS)
    assert abs(mean)<6*mean_se
    assert abs(sample_var-var)<6*variance_se
    r=int(prefix[-1]%D)
    coordinated_var=float(np.mean(err[:,-1]**2))/(D*D)
    assert coordinated_var==r*(D-r)/(D*D)
    nearest=(nums+D//2)//D
    nearest_errors=np.cumsum(D*nearest-nums)/D
    samplephase=7
    return dict(name=name,moves=len(nums),exact_total_numerator=int(prefix[-1]),denominator=D,
        nearest=dict(terminal_error=float(nearest_errors[-1]),max_abs_prefix_error=float(np.max(np.abs(nearest_errors)))),
        independent=dict(trials=TRIALS,exact_terminal_variance=var,exact_terminal_sd=math.sqrt(var),
            empirical_terminal_mean=mean,mean_standard_error=mean_se,
            empirical_terminal_variance=sample_var,variance_standard_error=variance_se,
            empirical_terminal_sd=math.sqrt(sample_var),
            mean_max_abs_prefix_error=float(np.mean(maxprefix))),
        coordinated=dict(enumerated_phases=D,exact_terminal_variance=coordinated_var,
            exact_terminal_sd=math.sqrt(coordinated_var),max_abs_prefix_error=float(np.max(np.abs(err)))/D),
        trace=dict(prefix_indices=list(range(0,len(nums),50))+[len(nums)-1],
            nearest_error=(nearest_errors[::50].tolist()+[float(nearest_errors[-1])]),
            coordinated_error=((err[samplephase,::50]/D).tolist()+[float(err[samplephase,-1]/D)])),
        exact_integer_assertions_passed=True)


def main():
    rng=np.random.default_rng(20261231)
    rows=[run('constant_tenths',np.full(N,2,dtype=np.int64),rng),
          run('mixed_signed',np.resize(np.array([3,-7,13,21,-23,6,17,-11,8],dtype=np.int64),N),rng)]
    return dict(experiment='coordinated_unbiased_grid_rounding',rows=rows,
        validation=dict(exact_phase_prefix_cases=2*D*N,simulated_independent_runs=2*TRIALS,
            all_assertions_passed=True),seed=20261231)


if __name__=='__main__':print(json.dumps(main(),indent=2))
