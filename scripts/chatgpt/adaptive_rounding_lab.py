"""Exact feedback-rounding comparison. Original CC0.
Standard library only. Prints JSON; no file IO. Denominator20.
The requested input is 0.1 - gain * previous rounded output.
"""
from fractions import Fraction as F
from collections import defaultdict
import json

D=20
STEPS=61


def shared(gain):
    errors=[[] for _ in range(STEPS)]
    for phase in range(D):
        intended=0;rounded=0;previous=0
        for step in range(STEPS):
            request=2-gain*previous;intended+=request
            new=(intended+phase)//D;y=new-rounded
            assert y in [request//D,request//D+1]
            error=D*new-intended;assert abs(error)<D
            errors[step].append(error);rounded=new;previous=y
    means=[F(sum(row),D*D) for row in errors]
    return dict(terminal_mean_error=str(means[-1]),terminal_mean_error_float=float(means[-1]),
        max_absolute_mean_prefix_error=float(max(map(abs,means))),
        mean_prefix_error=[float(v) for v in means],max_path_error=max(abs(v) for row in errors for v in row)/D)


def fresh(gain):
    states={(0,0,0):F(1)};means=[];maxpath=0;largest_states=1
    for step in range(STEPS):
        nxt=defaultdict(F)
        for (a,up,previous),mass in states.items():
            request=2-gain*previous;r=request%D
            carry,new_a=divmod(a+request,D)
            if a+r<D:prob=F(1) if up else F(r,D-a)
            else:prob=F(a+r-D,a) if up else F(0)
            assert 0<=prob<=1
            # Independent step rounding is conditionally unbiased at every such request.
            assert (1-F(r,D))*(D*(request//D)-request)+F(r,D)*(D*(request//D+1)-request)==0
            for newup,p in [(0,1-prob),(1,prob)]:
                if not p:continue
                y=carry+newup-up
                assert y in [request//D,request//D+1]
                error=D*newup-new_a;assert abs(error)<D
                maxpath=max(maxpath,abs(error))
                nxt[new_a,newup,y]+=mass*p
        assert sum(nxt.values())==1
        states=nxt;largest_states=max(largest_states,len(states))
        means.append(sum(mass*F(D*up-a,D) for (a,up,prev),mass in states.items()))
    return dict(terminal_mean_error=str(means[-1]),terminal_mean_error_float=float(means[-1]),
        max_absolute_mean_prefix_error=float(max(map(abs,means))),
        mean_prefix_error=[float(v) for v in means],max_path_error=maxpath/D,largest_state_count=largest_states)


if __name__=='__main__':
    rows=[]
    for g in [0,1,2,5,10]:
        a=shared(g);b=fresh(g)
        if g==0:assert a['max_absolute_mean_prefix_error']==b['max_absolute_mean_prefix_error']==0
        rows.append(dict(gain_numerator=g,gain_denominator=D,shared=a,fresh_coin=b))
    print(json.dumps(dict(experiment='adaptive_rounding_feedback',steps=STEPS,rows=rows,
        exact_shared_phases=D,exact_fresh_state_probability_propagation=True,
        independent_step_conditional_mean_error=0,all_assertions_passed=True),indent=2))
