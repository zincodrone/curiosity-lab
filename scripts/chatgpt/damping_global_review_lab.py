"""Numerical checks accompanying an all-tolerance damping proof. CC0.
Requires NumPy/SciPy. Not an interval-arithmetic proof. Prints JSON only.
"""
import json
import math
import numpy as np
from scipy.optimize import brentq


def phase_gap(beta):
    return brentq(lambda v:math.exp(-beta*v)-beta*math.sin(v)+math.cos(v),
                  0,math.pi,xtol=5e-15)


def candidate(L,n):
    beta=L/(n*math.pi);v=phase_gap(beta)
    return math.sqrt(1+beta*beta)*(n*math.pi-v)


def main():
    maximum_residual=0.0;inequality_checks=0
    for beta in np.geomspace(.001,1000,2001):
        beta=float(beta);v=phase_gap(beta)
        residual=abs(beta*math.sin(v)-math.cos(v)-math.exp(-beta*v))
        maximum_residual=max(maximum_residual,residual)
        assert residual<3e-12
        factor=1-v/math.tan(v)
        assert factor>0 and beta*factor<v
        assert beta<1/math.tan(v/2)
        inequality_checks+=1
    rows=[]
    for L in [.001,.1,1,math.log(50),math.log(1000),math.log(1e12),math.log(1e100),500]:
        values=[candidate(L,n) for n in range(1,1001)]
        assert all(a<b for a,b in zip(values,values[1:]))
        for n in range(1,41):
            beta=L/(n*math.pi);v=phase_gap(beta)
            derivative=(1-v/math.tan(v)-L/(beta*beta))/math.sqrt(1+beta*beta)
            assert derivative<0
        critical=brentq(lambda t:math.log1p(t)-t+L,0,max(10,2*L+10))
        assert values[0]<critical
        rows.append(dict(L=L,epsilon=math.exp(-L),first_tangent_time=values[0],
            second_tangent_time=values[1],critical_time=critical,
            first_tangent_peak=math.hypot(L,math.pi)))
    limit=brentq(lambda s:math.exp(s)*(s-1)-1,1,2)
    return dict(experiment='damping_global_review',rows=rows,
        phase_inequality_checks=inequality_checks,ordered_tangent_values=8000,
        candidate_derivative_checks=320,max_phase_residual=maximum_residual,
        tiny_band_peak_gap_limit=limit,all_assertions_passed=True,
        validation_is_numerical_not_interval_arithmetic=True)


if __name__=='__main__':print(json.dumps(main(),indent=2))
