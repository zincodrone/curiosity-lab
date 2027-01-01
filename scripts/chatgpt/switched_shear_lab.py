#!/usr/bin/env python3
"""CC0. Stable factors, stable convex averages, unstable switched products.
Run: python switched_shear_lab.py > switched_shear_results.json
Requires NumPy and SymPy. No file/network reads.
"""
import json
import numpy as np
import sympy as s

def main():
    a,c=s.symbols('a c',positive=True);A=s.Matrix([[a,c],[0,a]]);B=A.T
    assert s.expand((B*A).trace())==2*a*a+c*c
    assert s.factor((B*A).det())==a**4
    assert s.simplify((s.eye(2)-B*A).det()-(1-a*a-c)*(1-a*a+c))==0
    aa=.5;cc=.9;x=np.array([1.,1.]);x/=np.linalg.norm(x)
    an=np.array([[aa,cc],[0,aa]]);bn=an.T;average=(an+bn)/2
    spectral=lambda m:float(np.max(abs(np.linalg.eigvals(m))))
    assert spectral(an)==spectral(bn)==.5 and spectral(average)<1 and spectral(bn@an)>1
    convex=[]
    for p in np.linspace(0,1,101):
        actual=spectral(p*an+(1-p)*bn);expected=aa+cc*np.sqrt(p*(1-p))
        assert abs(actual-expected)<1e-12;convex.append(dict(weight=float(p),spectral_radius=actual))
    dwell=[]
    for d in range(1,13):
        power=np.linalg.matrix_power(an,d)
        exact=np.array([[aa**d,d*cc*aa**(d-1)],[0,aa**d]])
        assert np.max(abs(power-exact))<1e-14
        cycle=np.linalg.matrix_power(bn,d)@power
        rate=spectral(cycle)**(1/(2*d));threshold=(1-aa**(2*d))/(d*aa**(d-1))
        assert (rate>1)==(cc>threshold)
        dwell.append(dict(block_length=d,coupling_threshold=threshold,per_update_asymptotic_factor=rate))
    paths={}
    for name,matrices in [('A_only',[an]),('B_only',[bn]),('average',[average]),('alternating',[an,bn]),('blocks_of_two',[an,an,bn,bn])]:
        z=x.copy();norms=[float(np.linalg.norm(z))]
        for step in range(80):z=matrices[step%len(matrices)]@z;norms.append(float(np.linalg.norm(z)))
        paths[name]=norms
    # Exhaustive finite products give an independent finite-horizon check.
    products=np.eye(2)[None,:,:]
    finite=[]
    for length in range(1,15):
        products=np.concatenate([an@products,bn@products],axis=0)
        norms=np.linalg.svd(products,compute_uv=False)[:,0]
        maximum=float(norms.max());bound=float(np.linalg.norm(an,2)**length)
        assert abs(maximum-bound)<1e-11*(1+bound)
        finite.append(dict(length=length,products=len(products),maximum_operator_norm=maximum,one_step_bound=bound))
    # Here B=A^T makes the alternating pair attain the common spectral-norm bound.
    one_step=float(np.linalg.norm(an,2));assert abs(np.sqrt(spectral(bn@an))-one_step)<1e-12
    print(json.dumps(dict(A=an.tolist(),B=bn.tolist(),factor_spectral_radius=.5,
        maximum_convex_average_spectral_radius=.95,alternating_pair_radius=spectral(bn@an),
        worst_case_per_update_factor=one_step,
        exact_alternation_threshold='c=1-a^2 for 0<a<1,c>=0',
        exact_convex_hull_stability_condition='a+c/2<1',convex_checks=convex,dwell=dwell,paths=paths,
        exhaustive_products=finite,
        validation='Symbolic determinant/trace identities, 101 convex mixtures, 12 exact block-power checks and exhaustive products through length14 passed',
        limits='Special 2x2 transpose-shear family; dwell table concerns equal periodic blocks, not all constrained switching; finite trajectories are illustrations'),indent=2))

if __name__=='__main__':main()
