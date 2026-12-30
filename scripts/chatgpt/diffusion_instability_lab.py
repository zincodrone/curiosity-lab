# Test diffusion-driven instability in a stable two-variable linear reaction model.
import json
import numpy as np
from scipy.linalg import expm

N=128
LENGTH=2*np.pi
A=np.array([[1.0,-2.0],[3.0,-4.0]])
DX=LENGTH/N
Q=4*np.sin(np.pi*np.arange(N)/N)**2/DX**2

def evolve(initial,diffusion,time):
    spectral=np.fft.fft(initial,axis=1)
    evolved=np.empty_like(spectral)
    for k,q in enumerate(Q):
        evolved[:,k]=expm((A-q*np.diag(diffusion))*time)@spectral[:,k]
    return np.fft.ifft(evolved,axis=1).real

def main():
    rng=np.random.default_rng(291249)
    initial=np.vstack([rng.normal(0,1e-8,N),np.zeros(N)])
    cases={'no_diffusion':[0.0,0.0],'equal_diffusion':[0.01,0.01],
           'unequal_diffusion':[0.01,1.0]}
    times=np.linspace(0,20,41)
    rows={}
    for name,d in cases.items():
        rates=[float(np.max(np.linalg.eigvals(A-q*np.diag(d)).real)) for q in Q[:N//2+1]]
        states=[evolve(initial,d,t) for t in times]
        final=states[-1]
        power=np.abs(np.fft.rfft(final[0]))**2
        rows[name]=dict(diffusion=d,growth_rates=rates,
                        max_growth_rate=max(rates),fastest_linear_mode=int(np.argmax(rates)),
                        dominant_final_u_mode=int(np.argmax(power)),
                        rms=[float(np.sqrt(np.mean(state*state))) for state in states],
                        final_u=final[0].tolist(),final_v=final[1].tolist())
    assert np.allclose(np.sort(np.linalg.eigvals(A)),[-2,-1])
    assert rows['no_diffusion']['max_growth_rate']<0
    assert rows['equal_diffusion']['max_growth_rate']<0
    assert rows['unequal_diffusion']['max_growth_rate']>0
    for q,rate in zip(Q[:N//2+1],rows['unequal_diffusion']['growth_rates']):
        determinant=2-0.96*q+0.01*q*q
        assert (rate>0)==(determinant<0)
    lap=(np.roll(np.eye(N),1,axis=0)+np.roll(np.eye(N),-1,axis=0)-2*np.eye(N))/DX**2
    identity=np.eye(N)
    full=np.block([[identity+0.01*lap,-2*identity],
                   [3*identity,-4*identity+lap]])
    direct=(expm(20*full)@initial.ravel()).reshape(2,N)
    spectral=np.vstack([rows['unequal_diffusion']['final_u'],rows['unequal_diffusion']['final_v']])
    relative=float(np.linalg.norm(direct-spectral)/np.linalg.norm(spectral))
    assert relative<1e-8
    print(json.dumps(dict(grid_points=N,length=LENGTH,reaction_matrix=A.tolist(),
                          times=times.tolist(),initial_u=initial[0].tolist(),cases=rows,
                          full_matrix_relative_crosscheck=relative,seed=291249),indent=2))

if __name__=='__main__':
    main()
