"""Curiosity Lab exchange: retained samples and missed Gaussian peaks. CC0.

Requires NumPy and SciPy. Prints JSON; writes no files. Synthetic functions.
"""
import json
import math
import numpy as np
from scipy.integrate import quad

TOL=1.49e-8


def simpson(center,width):
    seen={}
    flags=[]
    def f(x):
        assert x not in seen
        value=math.exp(-((x-center)/width)**2)
        seen[x]=value
        return value
    def refine(a,b,fa,fm,fb,old,tolerance,depth):
        middle=(a+b)/2
        f1,f3=f((a+middle)/2),f((middle+b)/2)
        left=(middle-a)/6*(fa+4*f1+fm)
        right=(b-middle)/6*(fm+4*f3+fb)
        delta=left+right-old
        if abs(delta)<=15*tolerance or depth==0:
            if depth==0:flags.append('depth cap')
            return left+right+delta/15,abs(delta)/15
        l,le=refine(a,middle,fa,f1,fm,left,tolerance/2,depth-1)
        r,re=refine(middle,b,fm,f3,fb,right,tolerance/2,depth-1)
        return l+r,le+re
    fa,fm,fb=f(0.),f(.5),f(1.)
    value,error=refine(0.,1.,fa,fm,fb,(fa+4*fm+fb)/6,TOL,30)
    return dict(value=value,error_estimate=error,evaluations=len(seen),max_sample=max(seen.values()),warning=bool(flags))


def scipy_quad(center,width):
    values=[]
    def f(x):
        value=math.exp(-((x-center)/width)**2);values.append(value);return value
    result=quad(f,0,1,full_output=1)
    return dict(value=result[0],error_estimate=result[1],evaluations=result[2]['neval'],
                max_sample=max(values),warning=len(result)>3)


def compare(center,width):
    reference=width*math.sqrt(math.pi)/2*(math.erf((1-center)/width)+math.erf(center/width))
    output={}
    for name,method in [('retained_simpson',simpson),('scipy_quad',scipy_quad)]:
        result=method(center,width)
        absolute=abs(result['value']-reference)
        result['relative_error']=absolute/reference
        result['silent_miss']=absolute>.01*reference and not result['warning'] and absolute>10*result['error_estimate']
        output[name]=result
    return dict(center=center,width=width,reference=reference,methods=output)


if __name__=='__main__':
    early=[compare(c,1e-4) for c in [.5,.25]]
    assert all(r['methods']['retained_simpson']['relative_error']<1e-5 for r in early)
    rng=np.random.default_rng(2026123109)
    trials=[compare(float(c),.001) for c in rng.uniform(.1,.9,2000)]
    summary={}
    for name in ['retained_simpson','scipy_quad']:
        records=[r['methods'][name] for r in trials]
        summary[name]=dict(silent_misses=sum(r['silent_miss'] for r in records),
                           seen_half_height_then_silently_missed=sum(r['silent_miss'] and r['max_sample']>=.5 for r in records),
                           warnings=sum(r['warning'] for r in records),
                           median_evaluations=float(np.median([r['evaluations'] for r in records])),
                           mean_evaluations=float(np.mean([r['evaluations'] for r in records])))
    print(json.dumps(dict(experiment='retained_samples_narrow_peak',absolute_tolerance=TOL,
                          early_sample_cases=early,random_trials=2000,random_width=.001,
                          simulation_seed=2026123109,random_center_range=[.1,.9],summary=summary,
                          all_assertions_passed=True),indent=2))
