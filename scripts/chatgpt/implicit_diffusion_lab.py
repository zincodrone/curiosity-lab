# Compare implicit diffusion stability, positivity and startup damping.
import json
import numpy as np
from scipy.linalg import solve, expm

N=100
L=np.roll(np.eye(N),1,axis=0)+np.roll(np.eye(N),-1,axis=0)-2*np.eye(N)
EIG=-4*np.sin(np.pi*np.arange(N)/N)**2
INITIAL=np.r_[1.0,np.zeros(N-1)]

def multiplier(method,r):
    if method=='BE':return 1/(1-r*EIG)
    return (1+r*EIG/2)/(1-r*EIG/2)

def integrate(schedule):
    spectrum=np.fft.fft(INITIAL)
    direct=INITIAL.copy()
    elapsed=0.0
    minimum_ever=0.0
    max_mass_error=0.0
    max_direct_error=0.0
    for method,r in schedule:
        gain=multiplier(method,r)
        assert np.max(np.abs(gain))<=1+1e-14
        spectrum*=gain
        u=np.fft.ifft(spectrum).real
        if method=='BE':
            direct=solve(np.eye(N)-r*L,direct,assume_a='pos')
        else:
            direct=solve(np.eye(N)-r*L/2,(np.eye(N)+r*L/2)@direct,assume_a='pos')
        max_direct_error=max(max_direct_error,float(np.max(np.abs(u-direct))))
        max_mass_error=max(max_mass_error,abs(float(u.sum())-1))
        minimum_ever=min(minimum_ever,float(u.min()))
        elapsed+=r
    exact=np.fft.ifft(np.fft.fft(INITIAL)*np.exp(elapsed*EIG)).real
    assert max_direct_error<1e-12
    assert max_mass_error<1e-12
    return dict(time=elapsed,min_final=float(u.min()),max_final=float(u.max()),
                minimum_ever=minimum_ever,max_mass_error=max_mass_error,
                l1_error=float(np.abs(u-exact).sum()),l2_norm=float(np.linalg.norm(u)),
                max_direct_crosscheck_error=max_direct_error,
                profile=u.tolist(),reference=exact.tolist())

def main():
    one_step=[]
    for r in [0.5,2,10,50]:
        one_step.append(dict(r=r,BE=integrate([('BE',r)]),CN=integrate([('CN',r)])))
    schedules={'backward_euler':[('BE',10)]*10,
               'crank_nicolson':[('CN',10)]*10,
               'smoothed_start':[('BE',5)]*2+[('CN',10)]*9}
    comparisons={name:integrate(schedule) for name,schedule in schedules.items()}
    assert all(v['time']==100 for v in comparisons.values())
    assert one_step[-1]['CN']['min_final']<0
    assert all(v['BE']['min_final']>=-1e-14 for v in one_step)
    assert comparisons['smoothed_start']['l1_error']<comparisons['crank_nicolson']['l1_error']
    fft_reference=np.array(comparisons['smoothed_start']['reference'])
    expm_error=float(np.max(np.abs(expm(100*L)@INITIAL-fft_reference)))
    assert expm_error<1e-13
    print(json.dumps(dict(grid=N,one_step=one_step,at_time_100=comparisons,
                          matrix_exponential_crosscheck_error=expm_error),indent=2))

if __name__=='__main__':
    main()
