"""Curiosity Lab: adaptive quadrature can miss a narrow feature. CC0.

Requires SciPy and mpmath. Prints JSON; writes no files. Synthetic Gaussians.
"""
import json
import math
import mpmath as mp
import scipy
from scipy.integrate import quad

CENTER=.371234


def measured_quad(width,**options):
    sampled=[]
    def f(x):
        z=(x-CENTER)/width
        value=math.exp(-z*z)
        sampled.append((abs(z),value))
        return value
    result=quad(f,0,1,full_output=1,**options)
    return dict(value=float(result[0]),reported_absolute_error=float(result[1]),
                evaluations=int(result[2]['neval']),
                closest_sample_in_width_units=min(x[0] for x in sampled),
                largest_sampled_value=max(x[1] for x in sampled),
                diagnostic_message=None if len(result)==3 else str(result[3]))


if __name__=='__main__':
    rows=[]
    unit_value,unit_error=quad(lambda z:math.exp(-z*z),-8,8,epsabs=1e-13,epsrel=1e-13)
    for width in [.01,.001,.0001,.00001,.000001]:
        references=[]
        for precision in [50,80]:
            with mp.workdps(precision):
                c,w=mp.mpf(str(CENTER)),mp.mpf(str(width))
                references.append(w*mp.sqrt(mp.pi)/2*(mp.erf((1-c)/w)+mp.erf(c/w)))
        assert abs(references[0]-references[1])<mp.mpf('1e-50')
        reference=float(references[1])
        default=measured_quad(width)
        tight=measured_quad(width,epsabs=1e-12,epsrel=1e-10)
        guided=measured_quad(width,points=[CENTER-8*width,CENTER,CENTER+8*width],epsabs=1e-12,epsrel=1e-10)
        rescaled=width*unit_value
        tail_bound=width*math.sqrt(math.pi)*math.erfc(8)
        assert abs(guided['value']-reference)/reference<1e-9
        assert abs(rescaled-reference)/reference<1e-12
        for method in [default,tight,guided]:
            method['actual_absolute_error']=abs(method['value']-reference)
            method['actual_relative_error']=abs(method['value']-reference)/reference
        rows.append(dict(width=width,reference=reference,default=default,tighter_tolerance=tight,
                         guided_breakpoints=guided,rescaled_value=rescaled,
                         rescaled_reported_absolute_error=width*unit_error,
                         omitted_tail_upper_bound=tail_bound))
    assert any(r['default']['actual_relative_error']>.99 and r['default']['reported_absolute_error']==0 for r in rows)
    print(json.dumps(dict(experiment='adaptive_quadrature_narrow_peak',scipy=scipy.__version__,
                          center=CENTER,rows=rows,all_assertions_passed=True),indent=2))
