from itertools import combinations
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from time import perf_counter_ns
import json
from statistics import mean

ROOT=Path(__file__).parent
P=json.loads((ROOT/'protocol.json').read_text())
ROWS=json.loads((ROOT/'fixture.json').read_text())['rows']
# 3840 divisible by 3, 20 and 2**7: accuracy utilities, costs and
# weighted observation outcomes are integer throughout.
S=3840
BASE=S*10//3
C=S//20

def table(k):
    hist=[1,0,0]; out=[]
    for n in range(k+1):
        out.append((S>>n)*max(hist))
        hist=[hist[(i-1)%3]+hist[(i-2)%3] for i in range(3)]
    return out

class Problem:
    def __init__(self,row):
        self.k=row['k']; self.depth=self.k+1
        self.gs=tuple(sum(1<<i for i in g) for g in row['groups'])
        self.weights=tuple(7 if i in row['decoy_group_indices'] else 10 for i in range(len(self.gs)))
        self.hot=sorted(set(i for g in row['groups'] for i in g))
        self.T=table(self.k)
        self.cache={}
    def score(self,a):
        if a in self.cache: return self.cache[a]
        # Masks without a complete group leave each possible terminal action
        # uniform. Use exact ternary frequencies for each binary transcript
        # on the union of observed facts relevant to complete groups.
        full=[(g,w) for g,w in zip(self.gs,self.weights) if g&a==g]
        union=0
        for g,w in full: union|=g
        acc=0; no=union
        while True:
            win=max([BASE]+[BASE+w*(self.T[(no&g).bit_count()]-S//3) for g,w in full])
            acc+=win*2**no.bit_count()
            if not no: break
            no=(no-1)&union
        z=Fraction(acc,3**union.bit_count())-C*a.bit_count()
        self.cache[a]=z
        return z
    def group(self,cap):
        # Explicit structure-aware macro search, all single groups and the
        # unions that fit the cap/horizon.
        best=self.score(0)
        a=set(self.gs)
        a|={g|h for g,h in combinations(self.gs,2) if (g|h).bit_count()<=self.depth}
        for x in sorted(a):
            if len(self.cache)>=cap: break
            best=max(best,self.score(x))
        return best
    def beam(self,width,cap):
        best=self.score(0); front=[0]
        for d in range(1,self.depth+1):
            cand={a|1<<i for a in front for i in self.hot if a>>i&1==0}
            # Identical map, exact score, and irrelevant-fact pruning.
            # Order budget-limited evaluations by a group-completion heuristic.
            def hint(a):
                missing=min((g&~a).bit_count() for g in self.gs)
                w=max(w for g,w in zip(self.gs,self.weights) if (g&~a).bit_count()==missing)
                return (missing,-w,a)
            scored=[]
            for a in sorted(cand,key=hint):
                if len(self.cache)>=cap:return best
                val=self.score(a); best=max(best,val)
                scored.append((-val,hint(a),a))
            front=[a for _,_,a in sorted(scored)[:width]]
        return best

def run(row,method,param,cap):
    t=perf_counter_ns(); p=Problem(row)
    v=p.group(cap) if method=='macro' else p.beam(param,cap)
    return float(v/S),len(p.cache),perf_counter_ns()-t

if __name__=="__main__":
    tuning=[r for r in ROWS if int(r['map'].split('-')[-1])<3]
    checking=[r for r in ROWS if int(r['map'].split('-')[-1])>=3]
    report={}
    for cap in P['caps']:
        tune={w:[run(r,'beam',w,cap) for r in tuning] for w in P['beam_widths']}
        width=max(tune,key=lambda w:(mean(x[0] for x in tune[w]),-mean(x[1] for x in tune[w]),-w))
        bymap=defaultdict(list); 
        for r in checking:
            m=run(r,'macro',0,cap); b=run(r,'beam',width,cap)
            bymap[r['map']].append([*m,*b])
        flat=[x for y in bymap.values() for x in y]
        mr=mean(x[0] for x in flat); br=mean(x[3] for x in flat)
        report[cap]={'width':width,'maps':len(bymap),'variants':len(flat),'macro_reward':mr,'beam_reward':br,
                     'mean_diff':mr-br,'beam_exact_ties':sum(x[0]==x[3] for x in flat),'macro_evals':mean(x[1] for x in flat),
                     'beam_evals':mean(x[4] for x in flat),'macro_ms':mean(x[2] for x in flat)/1e6,'beam_ms':mean(x[5] for x in flat)/1e6,
                     'maps_raw':bymap,'tune':{w:[mean(x[i] for x in rs) for i in (0,1)] for w,rs in tune.items()}}
    (ROOT/'results.json').write_text(json.dumps(report,indent=2))
    for cap,d in report.items(): print(cap,{k:v for k,v in d.items() if k!='maps_raw'})
