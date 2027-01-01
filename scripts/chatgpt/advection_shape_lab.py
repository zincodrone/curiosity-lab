"""Curiosity Lab: stable, conservative transport can still distort a pulse.
Original CC0. Requires NumPy/SciPy. Prints JSON; no file IO.
Periodic u_t+u_x=0 on [0,1), one circulation, Courant number 4/5.
"""
from fractions import Fraction as F
import json
import math
import numpy as np
from scipy.stats import binom


def step(u,c,method):
    left=np.roll(u,1)
    if method=='upwind':return (1-c)*u+c*left
    right=np.roll(u,-1)
    return u-c*(right-left)/2+c*c*(right-2*u+left)/2


def main():
    c=.8;rows=[];chart=None;maxfft=0.0;maxmass=0.0;maxenergy=0.0
    for n in [100,200,400,800]:
        count=5*n//4;x=(np.arange(n)+.5)/n
        initial=((x>=.25)&(x<.5)).astype(float)
        theta=2*np.pi*np.fft.fftfreq(n)
        for method in ['upwind','lax_wendroff']:
            u=initial.copy();old_energy=float(u@u)
            for _ in range(count):
                u=step(u,c,method)
                masserr=abs(float(np.mean(u))-.25);maxmass=max(maxmass,masserr)
                energy=float(u@u);maxenergy=max(maxenergy,energy-old_energy);old_energy=energy
                assert masserr<3e-14 and energy<=float(initial@initial)+1e-11
                if method=='upwind':assert np.min(u)>=0 and np.max(u)<=1
            gain=(1-c)+c*np.exp(-1j*theta) if method=='upwind' else 1-1j*c*np.sin(theta)+c*c*(np.cos(theta)-1)
            assert np.max(np.abs(gain))<=1+5e-16
            spectral=np.fft.ifft(np.fft.fft(initial)*gain**count).real
            error=float(np.max(np.abs(spectral-u)));maxfft=max(maxfft,error);assert error<2e-13
            row=dict(cells=n,steps=count,method=method,mass=float(np.mean(u)),minimum=float(np.min(u)),
                maximum=float(np.max(u)),L1_error=float(np.mean(np.abs(u-initial))),
                L2_error=float(np.sqrt(np.mean((u-initial)**2))),
                total_variation=float(np.sum(np.abs(np.roll(u,-1)-u))),
                negative_mass=float(np.mean(np.maximum(-u,0))),
                squared_L2_norm=float(np.mean(u*u)),max_fft_difference=error)
            if method=='upwind':
                j=np.arange(count+1);p=binom.pmf(j,count,c)
                mean=float(p@j);var=float(p@((j-count*c)**2))
                assert abs(float(np.sum(p))-1)<2e-14
                assert abs(mean-n)<2e-10 and abs(var-n*(1-c))<2e-10
                kernel=np.bincount(j%n,weights=p,minlength=n)
                conv=np.fft.ifft(np.fft.fft(initial)*np.fft.fft(kernel)).real
                assert np.max(np.abs(conv-u))<2e-13
                row['binomial_displacement_variance']=var
                row['physical_smear_standard_deviation']=math.sqrt(var)/n
            if n==200:
                if chart is None:chart=dict(x=x.tolist(),initial=initial.tolist())
                chart[method]=u.tolist()
            rows.append(row)
        for method in ['upwind','lax_wendroff']:
            v=initial.copy()
            for _ in range(n):v=step(v,1,method)
            assert np.array_equal(v,initial)
    nu=F(4,5)
    coefficients=[nu*(nu+1)/2,1-nu*nu,nu*(nu-1)/2]
    assert sum(coefficients)==1 and coefficients[-1]==F(-2,25)
    assert maxenergy<1e-11
    return dict(experiment='advection_stability_conservation_shape',courant_number=c,rows=rows,
        one_step_lax_wendroff_coefficients=[str(v) for v in coefficients],
        exact_first_step_negative_value='-2/25',
        validation=dict(spectral_crosschecks=8,binomial_crosschecks=4,unit_courant_return_checks=8,
            max_fft_difference=maxfft,max_mass_error=maxmass,max_squared_L2_step_increase=maxenergy,
            all_assertions_passed=True),chart=chart)


if __name__=='__main__':print(json.dumps(main(),indent=2))
