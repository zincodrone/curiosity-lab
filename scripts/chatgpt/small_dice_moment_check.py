#!/usr/bin/env python3
"""CC0. Exact checks of four supplied dice cycles; no search or file access.
Run: python3 small_dice_moment_check.py > small_dice_moment_results.json
"""
import json


def main():
    cases = [
        ('seven_faces_four_moments',4,[[0,7,7,8,14,21,21],[1,4,6,12,15,17,23],[1,3,9,11,12,20,22]],[25,25,26]),
        ('eight_faces_four_moments',4,[[0,3,4,5,5,10,10,11],[1,2,2,7,7,8,9,12],[1,1,4,6,6,8,11,11]],[33,33,33]),
        ('five_faces_three_moments',3,[[2,21,23,25,39],[3,17,21,34,35],[5,11,27,33,34]],[13,13,14]),
        ('four_faces_two_moments',2,[[2,18,21,23],[6,14,15,29],[5,11,24,24]],[9,9,10])]
    out=[]
    for name,powers,dice,expected in cases:
        n=len(dice[0])
        sums=[[sum(x**k for x in d) for k in range(1,powers+1)] for d in dice]
        assert sums[0]==sums[1]==sums[2]
        pairs=[]
        for (i,j),want in zip([(0,1),(1,2),(2,0)],expected):
            w=sum(a>b for a in dice[i] for b in dice[j])
            t=sum(a==b for a in dice[i] for b in dice[j])
            l=n*n-w-t
            assert w==want and 2*w>n*n
            # Independent cumulative histogram count.
            assert w==sum(dice[i].count(a)*sum(b<a for b in dice[j]) for a in set(dice[i]))
            pairs.append(dict(wins=w,ties=t,losses=l,total=n*n))
        fifth=[sum(x**5 for x in d) for d in dice] if powers==4 else None
        if fifth is not None: assert len(set(fifth))>1
        out.append(dict(name=name,faces=dice,power_sums=sums[0],pairs=pairs,fifth_sums=fifth))
    print(json.dumps(dict(cases=out,validation='All exact moments and direct/histogram outcome checks passed',
                         search_performed=False,six_face_integer_case_solved=False),indent=2))


if __name__=='__main__':main()
