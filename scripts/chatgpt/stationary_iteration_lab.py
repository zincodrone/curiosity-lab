# Compare periodic probability iteration with lazy and reset modifications.
import json
from fractions import Fraction as F

P=[[F(0),F(1),F(0)],[F(1,2),F(0),F(1,2)],[F(0),F(1),F(0)]]

def update(distribution,matrix):
    return [sum(distribution[i]*matrix[i][j] for i in range(3)) for j in range(3)]

def stationary(matrix):
    # Solve two independent stationarity equations plus normalization exactly.
    augmented=[[matrix[j][i]-F(i==j) for j in range(3)]+[F(0)] for i in range(2)]
    augmented.append([F(1),F(1),F(1),F(1)])
    for column in range(3):
        pivot=next(row for row in range(column,3) if augmented[row][column]!=0)
        augmented[column],augmented[pivot]=augmented[pivot],augmented[column]
        scale=augmented[column][column]
        augmented[column]=[v/scale for v in augmented[column]]
        for row in range(3):
            if row!=column:
                scale=augmented[row][column]
                augmented[row]=[v-scale*w for v,w in zip(augmented[row],augmented[column])]
    answer=[row[-1] for row in augmented]
    assert update(answer,matrix)==answer and sum(answer)==1
    return answer

def tv(a,b):return sum(abs(x-y) for x,y in zip(a,b))/2

def main():
    lazy=[[(P[i][j]+F(i==j))/2 for j in range(3)] for i in range(3)]
    reset=[[F(17,20)*P[i][j]+F(1,20) for j in range(3)] for i in range(3)]
    cases={}
    expected={'original':[F(1,4),F(1,2),F(1,4)],
              'lazy':[F(1,4),F(1,2),F(1,4)],
              'reset':[F(19,74),F(18,37),F(19,74)]}
    for name,matrix in [('original',P),('lazy',lazy),('reset',reset)]:
        assert all(sum(row)==1 and min(row)>=0 for row in matrix)
        pi=stationary(matrix)
        assert pi==expected[name]
        states=[[F(1),F(0),F(0)]]
        for _ in range(200):
            states.append(update(states[-1],matrix))
            assert sum(states[-1])==1 and min(states[-1])>=0
        errors=[tv(state,pi) for state in states]
        below=[i for i,e in enumerate(errors) if e<F(1,10**10)]
        if name=='original':
            assert all(e==F(1,2) for e in errors[1:])
            average=[sum(s[j] for s in states[:200])/200 for j in range(3)]
            assert average==[F(101,400),F(1,2),F(99,400)]
        cases[name]=dict(matrix=[[str(v) for v in row] for row in matrix],
                         stationary=[str(v) for v in pi],
                         first_below_1e_10=below[0] if below else None,
                         states=[[float(v) for v in state] for state in states],
                         total_variation=[float(e) for e in errors])
    print(json.dumps(dict(cases=cases,original_200_iterate_average=[str(v) for v in average],
                          average_total_variation=str(tv(average,expected['original'])),
                          reset_target_change_tv=str(tv(expected['reset'],expected['original']))),indent=2))

if __name__=='__main__':
    main()
