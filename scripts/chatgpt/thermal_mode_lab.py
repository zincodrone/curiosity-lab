#!/usr/bin/env python3
"""CC0. Three-state detailed-balance relaxation and slow-mode cancellation.
Run: python thermal_mode_lab.py > thermal_mode_results.json
Requires NumPy and SciPy. No network/file reads.
"""
import json
import numpy as np
from scipy.linalg import eigh,expm
from scipy.optimize import brentq
from scipy.integrate import solve_ivp

E=np.array([0.,.1,.7]);B=np.array([[0.,1.5,.8],[1.5,0.,1.2],[.8,1.2,0.]])
BATH=.3
def gibbs(t):
    w=np.exp(-E/t);return w/w.sum()

def main():
    pi=gibbs(BATH);q=np.exp((E[:,None]-B)/BATH);np.fill_diagonal(q,0.);q-=np.diag(q.sum(axis=1))
    flux=pi[:,None]*q
    assert np.max(abs(flux-flux.T))<1e-15 and np.max(abs(pi@q))<1e-15
    assert np.max(abs(q.sum(axis=1)))<1e-15
    root=np.sqrt(pi);h=root[:,None]*q/root[None,:]
    assert np.max(abs(h-h.T))<1e-15
    values,u=eigh(h);order=np.argsort(values)[::-1];values=values[order];u=u[:,order]
    assert abs(values[0])<1e-14 and np.all(values[1:]<0)
    slow=u[:,1]/root
    coefficient=lambda t:float((gibbs(t)-pi)@slow)
    special=brentq(coefficient,2.,10.,xtol=1e-13)
    assert abs(coefficient(special))<1e-14
    rows=[];times=np.linspace(0,180,721)
    for label,temp in [('warm',1.),('hot',2.),('slow_mode_cancelled',special),('bath_control',BATH)]:
        p0=gibbs(temp);amplitudes=(p0-pi)/root@u
        def modal(t):return pi+(u@(amplitudes*np.exp(values*t)))*root
        def tv(t):return float(np.sum(abs(modal(t)-pi))/2)
        history=[]
        for time in times:
            p=modal(time);assert p.min()>-1e-14 and abs(p.sum()-1)<1e-13
            kl=float(np.sum(p*np.log(p/pi)))
            history.append(dict(time=float(time),tv=tv(time),kl=max(0.,kl),mean_energy=float(p@E)))
        if label!='bath_control':
            assert np.max(np.diff([r['tv'] for r in history]))<1e-13
            assert np.max(np.diff([r['kl'] for r in history]))<1e-13
        for time in [0.,1.,5.,20.,80.]:assert np.max(abs(modal(time)-p0@expm(q*time)))<1e-14
        ode=solve_ivp(lambda t,p:q.T@p,[0,80],p0,t_eval=[1.,5.,20.,80.],method='DOP853',rtol=1e-11,atol=1e-13)
        assert ode.success
        assert max(np.max(abs(ode.y[:,j]-modal(t))) for j,t in enumerate(ode.t))<2e-11
        thresholds={str(eps):0. if tv(0)<=eps else float(brentq(lambda t:tv(t)-eps,0,1000)) for eps in [1e-2,1e-3,1e-4]}
        rows.append(dict(label=label,preparation_temperature=temp,initial_probabilities=p0.tolist(),
            initial_tv=tv(0),initial_kl=history[0]['kl'],initial_energy=float(p0@E),
            slow_mode_coefficient=coefficient(temp),mode_coefficients=amplitudes.tolist(),
            tv_threshold_times=thresholds,history=history))
    warm,hot,strong,_=rows
    assert hot['initial_tv']>warm['initial_tv'] and hot['initial_kl']>warm['initial_kl']
    assert abs(hot['slow_mode_coefficient'])<abs(warm['slow_mode_coefficient'])
    assert hot['tv_threshold_times']['0.001']<warm['tv_threshold_times']['0.001']
    assert strong['tv_threshold_times']['0.001']<hot['tv_threshold_times']['0.001']
    for eps in [1e-2,1e-3,1e-4]:
        single_mode_time=np.log(strong['initial_tv']/eps)/(-values[2])
        assert abs(strong['tv_threshold_times'][str(eps)]-single_mode_time)<1e-8
    crossing=brentq(lambda t:np.sum(abs(gibbs(2.)@expm(q*t)-pi))-np.sum(abs(gibbs(1.)@expm(q*t)-pi)),.001,100)
    # Two-state control: the only nonstationary mode has a monotone thermal amplitude.
    two=[]
    for t in [BATH,1.,2.,special]:
        prob=np.exp(-np.array([0.,.7])/t);prob/=prob.sum();two.append(float(prob[1]))
    assert np.all(np.diff(two)>0)
    print(json.dumps(dict(energies=E.tolist(),symmetric_barriers=B.tolist(),bath_temperature=BATH,
        row_generator=q.tolist(),bath_probabilities=pi.tolist(),eigenvalues=values.tolist(),
        special_preparation_temperature=special,tv_crossing_hot_warm=float(crossing),cases=rows,
        temperature_scan=[dict(temperature=float(t),slow_coefficient=coefficient(t)) for t in np.linspace(.31,8,200)],
        two_state_excited_probabilities=two,
        validation='Detailed balance, probability conservation/positivity, spectral/expm/independent ODE agreement, monotone TV/KL, threshold ordering and two-state thermal-amplitude controls passed',
        limits='Chosen three-state Arrhenius network; probability relaxation, not a water-freezing or general cooling experiment; special temperature uses model-specific mode cancellation'),indent=2))

if __name__=='__main__':main()
