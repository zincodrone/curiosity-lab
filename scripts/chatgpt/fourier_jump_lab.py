"""Curiosity Lab: Fourier overshoot and Fejer smoothing. Original work: CC0.

Requires NumPy and SciPy. Synthetic mathematical step; no audio or music.
Prints JSON; writes no files.
"""
import json
import math
import numpy as np
import scipy
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import sici


def sums(x, n):
    x=np.asarray(x)
    plain=np.zeros_like(x,dtype=float)
    smoothed=np.zeros_like(x,dtype=float)
    for m in range(1,2*n,2):
        term=(4/math.pi)*np.sin(m*x)/m
        plain+=term
        smoothed+=(1-m/(2*n))*term
    return plain,smoothed


def kernel(z,n):
    denominator=math.sin(z/2)
    if abs(denominator)<1e-12:return 2*n
    return math.sin(n*z)**2/(2*n*denominator**2)


def run(n,limit):
    first_peak_x=math.pi/(2*n)
    peak=float(sums(first_peak_x,n)[0])
    def integrand(z):
        return (2/math.pi if z==0 else math.sin(z)/(math.pi*n*math.sin(z/(2*n))))
    integrated,quad_error=quad(integrand,0,math.pi,epsabs=1e-12,epsrel=1e-12)
    derivative=(4/math.pi)*sum(math.cos(m*first_peak_x) for m in range(1,2*n,2))
    assert abs(peak-integrated)<1e-11 and abs(derivative)<1e-9
    grid=np.linspace(-math.pi,math.pi,40001)
    regular,fejer=sums(grid,n)
    assert np.min(fejer)>=-1-1e-12 and np.max(fejer)<=1+1e-12
    ordinary_width=2*brentq(lambda x:float(sums(x,n)[0])-.8,0,first_peak_x,xtol=1e-14)
    fejer_width=2*brentq(lambda x:float(sums(x,n)[1])-.8,0,math.pi/2,xtol=1e-14)
    assert fejer_width>ordinary_width and peak>limit
    convolution_errors=[]
    if n<=32:
        for x in [.1,.5,1.]:
            pos=quad(lambda y:kernel(x-y,n),0,math.pi,epsabs=1e-10,limit=300)[0]
            neg=quad(lambda y:kernel(x-y,n),-math.pi,0,epsabs=1e-10,limit=300)[0]
            error=abs((pos-neg)/(2*math.pi)-float(sums(x,n)[1]))
            assert error<1e-10
            convolution_errors.append(error)
    return dict(odd_terms=n,highest_harmonic=2*n-1,first_peak_position=first_peak_x,
                first_peak_value=peak,overshoot_fraction_of_jump=(peak-1)/2,
                overshoot_limit_difference=peak-limit,quadrature_peak_abs_difference=abs(peak-integrated),
                quadrature_reported_error=quad_error,first_peak_derivative_residual=derivative,
                sampled_fejer_min=float(np.min(fejer)),sampled_fejer_max=float(np.max(fejer)),
                ordinary_10_to_90_percent_jump_width=ordinary_width,
                fejer_10_to_90_percent_jump_width=fejer_width,
                fejer_kernel_convolution_abs_errors=convolution_errors)


if __name__=='__main__':
    limit=2/math.pi*sici(math.pi)[0]
    rows=[run(n,limit) for n in [8,32,128,512]]
    assert all(rows[i+1]['first_peak_value']<rows[i]['first_peak_value'] for i in range(3))
    print(json.dumps(dict(experiment='fourier_step_overshoot',numpy=np.__version__,scipy=scipy.__version__,
                          limiting_peak=limit,limiting_overshoot_fraction_of_jump=(limit-1)/2,
                          grid_points=40001,rows=rows,all_assertions_passed=True),indent=2))

