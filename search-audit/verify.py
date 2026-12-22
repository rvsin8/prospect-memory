from compare import Problem, S
from fractions import Fraction as F
from itertools import product,combinations
from collections import defaultdict,Counter
def literal(g0,g1,checks):
    groups=[g0,g1]; union=sorted(set(g0)|set(g1)|set(checks))
    dist=defaultdict(lambda:[Counter(),Counter()])
    for xs in product(range(3),repeat=len(union)):
        x=dict(zip(union,xs))
        obs=tuple(x[i]==0 for i in checks)
        for j,g in enumerate(groups):
            dist[obs][j][sum(x[i] for i in g)%3]+=1
    e=F(0)
    for counters in dist.values():
        n=counters[0].total()
        e+=max([F(n*10,3)]+[F(n*10,3)+w*(max(count.values())-F(n,3)) for count,w in zip(counters,(10,7))])
    return e/3**len(union)-F(len(checks),20)
n=0
for k in [4,5,6]:
    g0=list(range(k)); g1=[*range(k-1),k]
    p=Problem({'k':k,'groups':[g0,g1],'decoy_group_indices':[1]})
    exact=[]
    for d in range(k+2):
        for checks in combinations(range(k+1),d):
            v=literal(g0,g1,checks)
            exact.append(v)
            assert p.score(sum(1<<i for i in checks))/S==v
            n+=1
    p.cache.clear()
    assert p.group(100)/S==max(exact)
print(f'{n} score and 3 macro-optimality checks passed against direct world enumeration')
