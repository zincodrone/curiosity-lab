# Test whether conserved mass is sufficient to validate an explicit diffusion solver.
import json
import numpy as np
from scipy.linalg import expm

def main():
    n,steps=100,200
    initial=np.zeros(n)
    initial[0]=1.0
    freq=np.arange(n)
    eigenvalues=-4*np.sin(np.pi*freq/n)**2
    lap=np.roll(np.eye(n),1,axis=0)+np.roll(np.eye(n),-1,axis=0)-2*np.eye(n)
    rows=[]
    for r in [0.25,0.49,0.5,0.51]:
        u=initial.copy()
        max_mass_error=0.0
        minimum_ever=0.0
        for _ in range(steps):
            u=(1-2*r)*u+r*(np.roll(u,1)+np.roll(u,-1))
            max_mass_error=max(max_mass_error,abs(float(u.sum())-1))
            minimum_ever=min(minimum_ever,float(u.min()))
        reference=np.fft.ifft(np.fft.fft(initial)*np.exp(r*steps*eigenvalues)).real
        matrix_reference=expm(r*steps*lap)@initial
        ref_error=float(np.max(np.abs(reference-matrix_reference)))
        discrete_spectral=np.fft.ifft(np.fft.fft(initial)*(1+r*eigenvalues)**steps).real
        spectral_error=float(np.max(np.abs(u-discrete_spectral)))
        assert ref_error<2e-14
        assert spectral_error<2e-10
        assert max_mass_error<1e-9
        if r<=0.5:
            assert minimum_ever>=0
        else:
            assert minimum_ever<0
        rows.append(dict(r=r,steps=steps,dimensionless_time=r*steps,
                         final_min=float(u.min()),final_max=float(u.max()),
                         minimum_ever=minimum_ever,max_mass_error=max_mass_error,
                         final_l1_error=float(np.abs(u-reference).sum()),
                         checkerboard_amplification=1-4*r,
                         max_fourier_amplification=float(np.max(np.abs(1+r*eigenvalues))),
                         reference_crosscheck_maxerror=ref_error,
                         timestep_spectral_crosscheck_maxerror=spectral_error,
                         final_profile=u.tolist(),reference_profile=reference.tolist()))
    print(json.dumps(dict(grid_points=n,initial='unit spike on a periodic grid',rows=rows),indent=2))

if __name__=='__main__':
    main()
