#!/usr/bin/env python3
"""CC0. Quartic gyroscopic oscillator with drag relative to rotating medium.
Run: python3 rotating_drag_ring_lab.py > rotating_drag_ring_results.json
No file or network access. Requires NumPy and SciPy.
"""
import json
import numpy as np
from scipy.integrate import solve_ivp


def main():
    k=beta=1.;b=3.;gamma=.2
    t=np.linspace(0,1200,2401);initial=np.array([.3,.1,.04,-.02,0.])
    cases=[]
    for omega in [0.,.2,.5,1.5,2.5,3.]:
        kk=k-b*omega+omega*omega;bb=b-2*omega
        def rhs(tt,y):
            pos=y[:2];vel=y[2:4];r2=pos@pos
            acc=(kk-beta*r2)*pos-gamma*vel+bb*np.array([vel[1],-vel[0]])
            return np.r_[vel,acc,gamma*(vel@vel)]
        sol=solve_ivp(rhs,[0,t[-1]],initial,t_eval=t,method='DOP853',rtol=2e-10,atol=2e-12,max_step=.4)
        assert sol.success
        y=sol.y.T;r2=np.sum(y[:,:2]**2,axis=1);speed2=np.sum(y[:,2:4]**2,axis=1)
        energy=.5*speed2-.5*kk*r2+.25*beta*r2*r2
        balance=np.max(abs(energy+y[:,4]-energy[0])/(1+abs(energy)+y[:,4]))
        assert balance<2e-9
        radius=float(np.sqrt(r2[-1]));speed=float(np.sqrt(speed2[-1]))
        if kk>0:
            target=np.sqrt(kk/beta)
            cubic=[1,2*gamma,gamma**2+bb**2+2*kk,2*gamma*kk]
            eig=np.roots(cubic);assert max(eig.real)<0
            assert 2*gamma*(gamma**2+bb**2+2*kk)>2*gamma*kk
            assert abs(radius-target)<2e-6 and speed<2e-6
        else:
            target=0.
            mat=np.array([[0,0,1,0],[0,0,0,1],[kk,0,-gamma,bb],[0,kk,-bb,-gamma]])
            eig=np.linalg.eigvals(mat);assert max(eig.real)<0
            assert radius<2e-4 and speed<2e-4
        frame_error=None
        if omega in [.2,.5,3.]:
            z0=complex(initial[0],initial[1]);v0=complex(initial[2],initial[3])-1j*omega*z0
            labinitial=[z0.real,z0.imag,v0.real,v0.imag]
            def labrhs(tt,yy):
                z=complex(yy[0],yy[1]);v=complex(yy[2],yy[3])
                acc=(k-beta*abs(z)**2)*z-(gamma+1j*b)*v-1j*gamma*omega*z
                return [v.real,v.imag,acc.real,acc.imag]
            short=t[t<=100]
            lab=solve_ivp(labrhs,[0,100],labinitial,t_eval=short,method='DOP853',
                          rtol=2e-10,atol=2e-12,max_step=.2)
            assert lab.success
            w=y[:len(short),0]+1j*y[:len(short),1]
            ww=y[:len(short),2]+1j*y[:len(short),3]
            pred=np.column_stack(((np.exp(-1j*omega*short)*w).real,(np.exp(-1j*omega*short)*w).imag,
                                  (np.exp(-1j*omega*short)*(ww-1j*omega*w)).real,
                                  (np.exp(-1j*omega*short)*(ww-1j*omega*w)).imag))
            frame_error=float(np.max(np.linalg.norm(lab.y.T-pred,axis=1)/(1+np.linalg.norm(pred,axis=1))))
            assert frame_error<2e-7
        cases.append(dict(medium_rate=omega,effective_stiffness=kk,effective_gyro=bb,
                          predicted_final_radius=float(target),measured_final_radius=radius,
                          final_rotating_frame_speed=speed,energy_balance_error=float(balance),
                          transverse_or_origin_spectral_abscissa=float(max(eig.real)),
                          direct_lab_frame_error=frame_error,function_evaluations=sol.nfev))
    dice=[[1,20,22,23],[10,11,13,32],[7,8,25,26]]
    moments=[[sum(a**j for a in d) for j in [1,2]] for d in dice]
    assert moments[0]==moments[1]==moments[2]
    wins=[sum(a>b for a in dice[i] for b in dice[j]) for i,j in [(0,1),(1,2),(2,0)]]
    assert wins==[9,10,10]
    print(json.dumps(dict(parameters=dict(k=k,beta=beta,B=b,gamma=gamma),
                         stiffness_zero_rates=[float((b-np.sqrt(b*b-4*k))/2),float((b+np.sqrt(b*b-4*k))/2)],
                         rotating_frame_cases=cases,supplied_closing_dice_check=dict(power_sums=moments[0],wins=wins,total=16),
                         validation='Six equilibrium/ring predictions and rotating-energy balances, three independent lab/rotating trajectory comparisons, and closing dice example passed',
                         limits='One positive friction, one generic initial state, six medium rates; zero-stiffness critical cases handled analytically, not simulated'),indent=2))


if __name__=='__main__':main()
