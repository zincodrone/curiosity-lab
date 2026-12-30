# Count how repeating and summing rolls changes pairwise dice preferences.
import json
from collections import Counter
from fractions import Fraction
from itertools import product

DICE={'A':[2,2,4,4,9,9], 'B':[1,1,6,6,8,8], 'C':[3,3,5,5,7,7]}
PAIRS=[('A','B'),('B','C'),('C','A')]

def extend(counts,faces):
    result=Counter()
    for total,count in counts.items():
        for face in faces:
            result[total+face]+=count
    return result

def count_match(left,right):
    win=tie=loss=0
    for a,na in left.items():
        for b,nb in right.items():
            if a>b:win+=na*nb
            elif a==b:tie+=na*nb
            else:loss+=na*nb
    return win,tie,loss

def main():
    distributions={name:Counter({0:1}) for name in DICE}
    rows=[]
    for k in range(1,21):
        distributions={name:extend(distributions[name],faces) for name,faces in DICE.items()}
        denominator=6**(2*k)
        for counts in distributions.values():
            assert sum(counts.values())==6**k
            assert Fraction(sum(s*c for s,c in counts.items()),6**k)==5*k
        for a,b in PAIRS:
            w,t,l=count_match(distributions[a],distributions[b])
            assert w+t+l==denominator
            if k<=3:
                left=[sum(v) for v in product(DICE[a],repeat=k)]
                right=[sum(v) for v in product(DICE[b],repeat=k)]
                brute=[0,0,0]
                for u in left:
                    for v in right:
                        brute[0 if u>v else 1 if u==v else 2]+=1
                assert (w,t,l)==tuple(brute)
            score=Fraction(2*w+t,2*denominator)
            rows.append(dict(rolls=k,pair=a+' vs '+b,win=str(Fraction(w,denominator)),
                             tie=str(Fraction(t,denominator)),loss=str(Fraction(l,denominator)),
                             half_tie_score=str(score),score_decimal=float(score)))
    assert all(r['win']=='5/9' for r in rows if r['rolls']==1)
    two=next(r for r in rows if r['rolls']==2 and r['pair']=='A vs B')
    assert two['win']=='37/81' and two['loss']=='44/81' and two['tie']=='0'
    print(json.dumps(dict(dice=DICE,rows=rows,method='exact integer convolution; brute-force checked k=1,2,3'),indent=2))

if __name__=='__main__':
    main()
