#!/usr/bin/env python3
"""CC0. Diffusion-induced instability in a signed two-field toy model.
Run: python diffusion_pattern_lab.py > diffusion_pattern_results.json
Requires NumPy and SciPy. No file/network reads.
"""
import json
import numpy as np
from scipy.linalg import expm
from scipy.integrate import solve_ivp

J=np.array([[1.,-1.],[3.,-2.]])
def reaction(y,cubic):return np.array([y[0]-y[1]-cubic*y[0]**3,3*y[0]-2*y[1]])

def simulate(length,dv,h,end=100.,n=128,cubic=1.,amplitude=.001):
    x=np.arange(n)*length/n;k=2*np.pi*np.fft.fftfreq(n,d=length/n);k1=2*np.pi/length
    m=J-np.diag([k1*k1,dv*k1*k1]);vals,vec=np.linalg.eig(m)
    j=np.argmax(vals.real);v=vec[:,j].real
    if np.max(abs(v))<1e-10:v=np.array([1.,0.])
    v/=v[0];y=amplitude*v[:,None]*np.cos(k1*x)[None,:]
    steps=int(round(end/h));assert abs(steps*h-end)<1e-10
    multiplier=np.exp(-np.array([1.,dv])[:,None]*k[None,:]**2*h/2)
    history=[];snapshot=None
    for step in range(steps+1):
        if step%max(1,int(round(1/h)))==0:
            history.append(dict(time=step*h,rms_u=float(np.sqrt(np.mean(y[0]**2))),
                                first_mode_u=float(2*np.mean(y[0]*np.cos(k1*x)))))
        if step==steps:break
        y=np.fft.ifft(np.fft.fft(y,axis=1)*multiplier,axis=1).real
        f1=reaction(y,cubic);f2=reaction(y+h*f1/2,cubic)
        f3=reaction(y+h*f2/2,cubic);f4=reaction(y+h*f3,cubic)
        y+=h*(f1+2*f2+2*f3+f4)/6
        y=np.fft.ifft(np.fft.fft(y,axis=1)*multiplier,axis=1).real
        assert np.all(np.isfinite(y))
    lap=np.fft.ifft(-k[None,:]**2*np.fft.fft(y,axis=1),axis=1).real
    residual=reaction(y,cubic)+np.array([1.,dv])[:,None]*lap
    return dict(length=length,dv=dv,h=h,grid=n,history=history,x=x.tolist(),u=y[0].tolist(),v=y[1].tolist(),
                final_rms_u=float(np.sqrt(np.mean(y[0]**2))),final_peak_u=float(np.max(abs(y[0]))),
                final_rhs_rms=float(np.sqrt(np.mean(residual**2)))),y

def implicit_reference():
    n=64;length=4*np.pi;x=np.arange(n)*length/n;k=2*np.pi*np.fft.fftfreq(n,d=length/n)
    lap=np.fft.ifft(-k[:,None]**2*np.fft.fft(np.eye(n),axis=0),axis=0).real
    m=J-np.diag([.25,5.]);values,vectors=np.linalg.eig(m);v=vectors[:,np.argmax(values.real)].real;v/=v[0]
    initial=.001*v[:,None]*np.cos(x/2)[None,:]
    def rhs(t,z):
        y=z.reshape(2,n);return (reaction(y,1)+np.array([lap@y[0],20*lap@y[1]])).ravel()
    def jac(t,z):
        y=z.reshape(2,n);eye=np.eye(n)
        return np.block([[np.diag(1-3*y[0]**2)+lap,-eye],[3*eye,-2*eye+20*lap]])
    sol=solve_ivp(rhs,[0,100],initial.ravel(),method='BDF',jac=jac,rtol=1e-8,atol=1e-10)
    assert sol.success
    final=sol.y[:,-1].reshape(2,n)
    return final,float(np.sqrt(np.mean(rhs(100,final.ravel())**2)))

def main():
    assert np.all(np.linalg.eigvals(J).real<0)
    roots=np.sort(np.roots([20.,-18.,1.])).real
    # Independently evaluate determinant polynomial and modal growth signs.
    dispersion=[]
    for q in np.linspace(0,1.2,241):
        m=J-np.diag([q,20*q]);assert abs(np.linalg.det(m)-(1-18*q+20*q*q))<1e-12
        rate=float(max(np.linalg.eigvals(m).real));dispersion.append(dict(q=float(q),growth=rate))
        if min(abs(q-roots))>1e-8:assert (rate>0)==(roots[0]<q<roots[1])
    runs=[]
    for length,dv in [(4*np.pi,20.),(2*np.pi,20.),(4*np.pi,1.)]:
        r,_=simulate(length,dv,.01);runs.append(r)
    refinement=[];fields=[]
    for h in [.04,.02,.01]:
        r,y=simulate(4*np.pi,20.,h,end=30.);fields.append(y)
        refinement.append(dict(h=h,final_rms_u=r['final_rms_u']))
    errors=[float(np.linalg.norm(fields[j]-fields[j+1])) for j in [0,1]]
    ratio=errors[0]/errors[1];assert 3.7<ratio<4.3
    r64,y64=simulate(4*np.pi,20.,.01,end=30.,n=64)
    r256,y256=simulate(4*np.pi,20.,.01,end=30.,n=256)
    grid_error=float(np.max(abs(y64-y256[:,::4])));assert grid_error<1e-8
    linear,_=simulate(4*np.pi,20.,.01,end=10.,cubic=0.,amplitude=1e-6)
    rate=float(max(np.linalg.eigvals(J-np.diag([.25,5.])).real))
    observed=np.log(linear['history'][-1]['first_mode_u']/linear['history'][0]['first_mode_u'])/10
    assert abs(observed-rate)<1e-4
    # Exact local reaction evolution as a separate no-diffusion linear control.
    v=np.array([1.,.3]);full=expm(J*2)@v;two=expm(J)@expm(J)@v
    assert np.max(abs(full-two))<1e-14
    assert runs[0]['final_rms_u']>.1 and runs[1]['final_rms_u']<1e-8 and runs[2]['final_rms_u']<1e-8
    implicit,residual=implicit_reference();fine,yfine=simulate(4*np.pi,20.,.005,end=100.,n=64)
    coarse=np.array([runs[0]['u'],runs[0]['v']])[:,::2]
    implicit_errors=[float(np.max(abs(coarse-implicit))),float(np.max(abs(yfine-implicit)))]
    assert residual<1e-7 and 3.7<implicit_errors[0]/implicit_errors[1]<4.3
    print(json.dumps(dict(model='u_t=u-v-u^3+u_xx; v_t=3u-2v+Dv*v_xx; periodic ring; signed dimensionless fields',
        homogeneous_eigenvalues=['-.5+sqrt(3)/2*i','-.5-sqrt(3)/2*i'],unstable_q_band=roots.tolist(),
        dispersion=dispersion,runs=runs,refinement=refinement,refinement_difference_ratio=ratio,
        grid64_256_max_difference=grid_error,linear_predicted_growth=rate,linear_measured_growth=float(observed),
        implicit_reference_rhs_rms=residual,split_vs_implicit_errors_h01_h005=implicit_errors,
        validation='Modal determinant/sign, growth-rate, second-order time-refinement, 64/256-grid, independent BDF comparison, reaction-semigroup and domain/equal-diffusion controls passed',
        limits='Toy signed fields, not calibrated chemistry; periodic 1D domain and one seeded mode; finite-time pattern, no proof of global attractor or uniqueness'),indent=2))

if __name__=='__main__':main()
