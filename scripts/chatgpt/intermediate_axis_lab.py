# Test torque-free rotation stability with invariant and solver crosschecks.
import json
import numpy as np
from scipy.integrate import solve_ivp

INERTIA=np.array([1.0,2.0,3.0])
EPSILON=1e-4

def rhs(t,w):
    a,b,c=w
    return [-b*c,a*c,-a*b/3]

def invariants(w):
    return 0.5*np.sum(INERTIA[:,None]*w*w,axis=0),np.sum((INERTIA[:,None]*w)**2,axis=0)

def main():
    times=np.linspace(0,40,1001)
    rows=[]
    for axis in range(3):
        initial=np.full(3,EPSILON)
        initial[axis]=1.0
        def crossing(t,w):return w[axis]
        crossing.direction=-1
        main=solve_ivp(rhs,[0,40],initial,method='DOP853',rtol=1e-11,atol=1e-13,
                       t_eval=times,events=crossing)
        check=solve_ivp(rhs,[0,40],initial,method='RK45',rtol=1e-12,atol=1e-14,t_eval=times)
        assert main.success and check.success
        energy,l2=invariants(main.y)
        e_error=float(np.max(np.abs(energy/energy[0]-1)))
        l_error=float(np.max(np.abs(l2/l2[0]-1)))
        cross_error=float(np.max(np.abs(main.y-check.y)))
        assert e_error<1e-8 and l_error<1e-8 and cross_error<1e-6
        transverse=np.linalg.norm(np.delete(main.y,axis,axis=0),axis=0)
        zeros=main.t_events[0]
        row=dict(axis=axis+1,initial=initial.tolist(),
                 max_transverse_amplification=float(transverse.max()/transverse[0]),
                 dominant_min=float(main.y[axis].min()),dominant_max=float(main.y[axis].max()),
                 first_dominant_zero=float(zeros[0]) if len(zeros) else None,
                 max_relative_energy_error=e_error,max_relative_L_squared_error=l_error,
                 solver_max_absolute_difference=cross_error,
                 omega=main.y.tolist(),transverse=transverse.tolist())
        if axis==1:
            window=(times>=5)&(times<=10)
            row['fitted_early_growth_rate']=float(np.polyfit(times[window],np.log(transverse[window]),1)[0])
            row['linear_prediction']=float(1/np.sqrt(3))
            assert abs(row['fitted_early_growth_rate']-row['linear_prediction'])<0.01
            assert len(zeros)>0
        else:
            assert len(zeros)==0 and row['max_transverse_amplification']<2
        rows.append(row)
    rng=np.random.default_rng(291251)
    residuals=[]
    for w in rng.standard_normal((100,3)):
        derivative=np.array(rhs(0,w))
        residuals.extend([float(np.dot(INERTIA*w,derivative)),
                          float(2*np.dot(INERTIA*INERTIA*w,derivative))])
    assert max(abs(v) for v in residuals)<1e-12
    print(json.dumps(dict(inertia=INERTIA.tolist(),perturbation=EPSILON,times=times.tolist(),
                          cases=rows,max_invariant_derivative_residual=max(abs(v) for v in residuals)),indent=2))

if __name__=='__main__':
    main()
