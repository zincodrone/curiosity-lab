"""Curiosity Lab: exact-distance reranking after Gaussian shortlisting. CC0.
Requires NumPy/SciPy. Conditional binomial quadrature, direct validation.
Prints JSON; no file IO. 100 equal-length rivals, one true nearest point.
"""
import json
import math
import numpy as np
from scipy.integrate import quad_vec
from scipy.special import roots_genlaguerre
from scipy.stats import chi2,ncx2,binom,f


def conditional_probability(z,k,angle,ratio):
    if angle==90:return chi2.cdf(k*z/(ratio*ratio),k)
    sine=math.sin(math.radians(angle));cot=math.cos(math.radians(angle))/sine
    return ncx2.cdf(k*z/(ratio*ratio*sine*sine),k,k*z*cot*cot)


def distribution(k,angle,ratio):
    ranks=np.arange(1,102)
    def integrand(z):
        p=conditional_probability(z,k,angle,ratio)
        return k*chi2.pdf(k*z,k)*np.r_[binom.cdf(ranks-1,100,p),p,p*p]
    value,error=quad_vec(integrand,0,4,epsabs=2e-11,epsrel=2e-10)
    assert chi2.sf(4*k,k)<1e-30
    assert abs(value[100]-1)<1e-10
    nodes,weights=roots_genlaguerre(256,k/2-1)
    weights=weights/np.sum(weights)
    probabilities=conditional_probability(2*nodes/k,k,angle,ratio)
    laguerre=binom.cdf(ranks[:,None]-1,100,probabilities[None,:])@weights
    cross=float(np.max(np.abs(laguerre-value[:101])))
    assert cross<3e-5
    u=math.asinh((ratio-1/ratio)/(2*math.sin(math.radians(angle))))
    pair=float(f.cdf(math.exp(-2*u),k,k))
    assert abs(value[101]-pair)<1e-10
    return value[:101],dict(estimated_quadrature_error=float(error),laguerre_max_difference=cross,
        pairwise_flip_probability=pair,pairwise_indicator_correlation=float((value[102]-pair*pair)/(pair*(1-pair))))


def main():
    k=128;ratio=1.01;trials=4096;rng=np.random.default_rng(202612311801);rows=[]
    for angle in [5,90]:
        cdf,checks=distribution(k,angle,ratio)
        shortlist=int(np.flatnonzero(cdf>=.95)[0]+1)
        ranks=[];s=math.sin(math.radians(angle));c=math.cos(math.radians(angle))
        for start in range(0,trials,32):
            size=min(32,trials-start)
            base=rng.normal(size=(size,k))
            rival=rng.normal(size=(size,100,k))
            rival=ratio*(c*base[:,None,:]+s*rival)
            rank=1+np.sum(np.sum(rival*rival,axis=2)<np.sum(base*base,axis=1)[:,None],axis=1)
            ranks.extend(rank.tolist())
        ranks=np.array(ranks)
        recall=float(np.mean(ranks<=shortlist))
        se=math.sqrt(float(cdf[shortlist-1])*(1-float(cdf[shortlist-1]))/trials)
        assert abs(recall-float(cdf[shortlist-1]))<6*se
        rows.append(dict(angle_degrees=angle,projected_dimension=k,rivals=100,
            minimum_shortlist_for_95_percent=shortlist,recall_at_previous=float(cdf[shortlist-2]) if shortlist>1 else 0,
            recall_at_shortlist=float(cdf[shortlist-1]),direct_validation_trials=trials,
            direct_validation_recall=recall,recall_standard_error=se,
            cdf=cdf.tolist(),checks=checks))
    # Equal-distance orthogonal candidates have uniformly distributed ranks.
    control,_=distribution(k,90,1)
    assert np.max(np.abs(control-np.arange(1,102)/101))<1e-10
    return dict(experiment='projection_shortlist_rerank',rows=rows,
        validation=dict(adaptive_and_laguerre_crosschecks=3,uniform_rank_control=True,
            exact_pair_probability_checks=3,direct_maps=2*trials,all_assertions_passed=True))


if __name__=='__main__':print(json.dumps(main(),indent=2))
