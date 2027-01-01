#!/usr/bin/env python3
"""CC0. One exact fixed-count trace comparison, not an all-word theorem.
Run: python gap_order_trace_lab.py > gap_order_trace_results.json
Requires SymPy. No file/network reads.
"""
import json
import sympy as s

def main():
    h=s.symbols('h');u=s.Matrix([[1,h],[0,1]]);v=u.T
    def trace(gaps):
        p=s.eye(2)
        for gap in gaps:p=u**gap*v*p
        return s.expand(s.trace(p))
    balanced=trace([1,2,1,2]);clustered=trace([1,1,2,2])
    assert s.factor(balanced-clustered)==h**4
    beta,g=s.symbols('beta g',positive=True);d=s.diag(s.sqrt(beta),1)
    a=s.Matrix([[1,g],[0,1]]);b=s.Matrix([[beta,0],[g,beta]])
    assert s.simplify(d.inv()*a*d-s.Matrix([[1,g/s.sqrt(beta)],[0,1]]))==s.zeros(2)
    assert s.simplify(d.inv()*b*d-beta*s.Matrix([[1,0],[g/s.sqrt(beta),1]]))==s.zeros(2)
    original=s.simplify(beta**4*(h**4).subs(h,g/s.sqrt(beta)))
    assert original==beta**2*g**4
    print(json.dumps(dict(gaps_balanced=[1,2,1,2],gaps_clustered=[1,1,2,2],A_count=6,B_count=4,
        balanced_trace=str(balanced),clustered_trace=str(clustered),trace_difference='h^4',
        original_normalized_family_difference=str(original),
        validation='Exact polynomial subtraction and two diagonal-similarity identities passed',
        limits='One pair of length10 words; no enumeration of all fixed-count words and no general theorem'),indent=2))

if __name__=='__main__':main()
