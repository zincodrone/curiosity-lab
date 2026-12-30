# Compare ensemble mean and typical outcomes in an independent random product.
import json
from math import comb, log, sqrt
from fractions import Fraction as F
import numpy as np

def main():
    n=100
    low,high=F(1,2),F(17,10)
    probabilities=[F(comb(n,k),2**n) for k in range(n+1)]
    values=[low**(n-k)*high**k for k in range(n+1)]
    expected=sum(p*v for p,v in zip(probabilities,values))
    assert sum(probabilities)==1
    assert expected==F(11,10)**n
    median_k=next(k for k in range(n+1) if sum(probabilities[:k+1])>=F(1,2))
    grow_probability=sum(p for p,v in zip(probabilities,values) if v>1)
    tail=[]
    for k in range(n+1):
        prob=sum(probabilities[k:])
        contribution=sum(p*v for p,v in zip(probabilities[k:],values[k:]))/expected
        tail.append(dict(minimum_high_steps=k,path_probability=float(prob),
                         fraction_of_expectation=float(contribution)))
    rare_half=max((r for r in tail if r['fraction_of_expectation']>=0.5),
                  key=lambda r:r['minimum_high_steps'])
    rng=np.random.default_rng(291246)
    lookup=np.array([float(v) for v in values])
    simulations=[]
    for rep in range(10):
        k=rng.binomial(n,0.5,100000)
        x=lookup[k]
        simulations.append(dict(replication=rep+1,paths=100000,
                                mean=float(x.mean()),median=float(np.median(x)),
                                proportion_above_start=float((x>1).mean()),
                                max_high_steps=int(k.max())))
    # Independent explicit-path multiplication crosscheck of the count shortcut.
    bits=np.random.default_rng(291247).integers(0,2,size=(1000,n))
    products=np.prod(np.where(bits,1.7,0.5),axis=1)
    counted=lookup[bits.sum(axis=1)]
    relative=float(np.max(np.abs(products-counted)/counted))
    assert relative<2e-14
    print(json.dumps(dict(steps=n,initial_value=1,low_multiplier=0.5,high_multiplier=1.7,
                          probability_each=0.5,mean_multiplier=1.1,
                          geometric_multiplier=sqrt(0.85),mean_log_multiplier=log(0.85)/2,
                          exact_mean=float(expected),median_high_steps=median_k,
                          exact_median=float(values[median_k]),
                          exact_probability_above_start=float(grow_probability),
                          rare_half=rare_half,simulations=simulations,
                          explicit_product_relative_check=relative,tail_table=tail),indent=2))

if __name__=='__main__':
    main()
