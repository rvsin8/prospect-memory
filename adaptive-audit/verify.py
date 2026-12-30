"""Independent exhaustive world-likelihood verifier; imports no simulator code."""
import csv
from fractions import Fraction as F
from functools import cache
from itertools import combinations, product
import hashlib
import json
from pathlib import Path
import random
from statistics import mean
import sys

if not __debug__:
    raise RuntimeError("Run with assertions enabled.")
ROOT=Path(__file__).resolve().parent
PROTOCOL=json.loads((ROOT/"protocol.json").read_text())
G=PROTOCOL["task_generation"]


def verify_map(m, records):
    routes=m["routes"]; p=list(map(F,m["prior"])); q=list(map(F,m["failure"])); costs=list(map(F,m["cost"]))
    n=len(p); budget=G["budget"]
    worlds=[]
    for bits in product((0,1),repeat=n):
        weight=F(1)
        for i,b in enumerate(bits): weight*=p[i] if b else 1-p[i]
        worlds.append((bits,weight))
    @cache
    def posterior(s):
        viable=[(w,mass) for w,mass in worlds if all(v not in (0,1) or w[i]==v for i,v in enumerate(s))]
        normal=sum(mass for _,mass in viable)
        return [(w,mass/normal) for w,mass in viable if mass] if normal else []
    @cache
    def terminal(s):
        # Enumerate all consistent hidden worlds rather than factorizing route probabilities.
        candidates=[(F(0),-1)]
        for j,r in enumerate(routes):
            v=sum(prob*(1 if all(w[i] for i in r) else -1) for w,prob in posterior(s))
            candidates.append((v,j))
        return max(candidates,key=lambda x:(x[0],-x[1]))
    def replies(s,i):
        for value in (0,1,2):
            mass=q[i] if value==2 else (1-q[i])*sum(prob for w,prob in posterior(s) if w[i]==value)
            if mass:
                child=list(s); child[i]=value
                yield mass,tuple(child)
    @cache
    def oracle(s,remaining):
        value,_=terminal(s); choices=[(value,-1)]
        if remaining:
            for i,v in enumerate(s):
                if v==-1:
                    expectation=sum(mass*oracle(child,remaining-1)[0] for mass,child in replies(s,i))
                    choices.append((expectation-costs[i],i))
        return max(choices,key=lambda x:(x[0],-x[1]))
    @cache
    def fixed(s,seq):
        if not seq:return terminal(s)[0]
        return sum(mass*fixed(child,seq[1:]) for mass,child in replies(s,seq[0]))-costs[seq[0]]
    empty=(-1,)*n
    options=[(fixed(empty,c),c) for k in range(budget+1) for c in combinations(range(n),k)]
    best=max(options,key=lambda x:(x[0],-len(x[1]),tuple(-i for i in x[1])))
    average=max(((mean(v for v,c in options if len(c)==k),k) for k in range(budget+1)),key=lambda x:(x[0],-x[1]))
    true_oracle=sum(mass for w,mass in worlds if any(all(w[i] for i in r) for r in routes))
    exact=[oracle(empty,budget)[0],best[0],average[0],terminal(empty)[0],true_oracle]
    assert [F(m["expected"][k]) for k in PROTOCOL["policies"]]==exact
    assert tuple(m["fixed"])==best[1] and m["random_size"]==average[1]
    assert len(records)==G["episodes_per_map"]*len(PROTOCOL["policies"])
    seen=set()
    for row in records:
        ep=int(row["episode"]); policy=row["policy"]; eseed=int(row["episode_seed"])
        assert 0<=ep<G["episodes_per_map"] and policy in PROTOCOL["policies"]
        assert (ep,policy) not in seen; seen.add((ep,policy))
        assert eseed==G["episode_seed_offset"]+m["seed"]*1000+ep
        rng=random.Random(eseed)
        w=tuple(int(rng.random()<x) for x in p)
        fails=tuple(int(rng.random()<x) for x in q)
        assert row["hidden"]=="".join(map(str,w)) and row["failures"]=="".join(map(str,fails))
        s=list(empty); cost=F(0); trace=json.loads(row["trace"])
        assert len(trace)<=budget and int(row["checks"])==len(trace)
        if policy=="fixed-optimal": assert tuple(i for i,v in trace)==best[1]
        if policy=="fixed-random": assert [i for i,v in trace]==sorted(random.Random(eseed+100000000).sample(range(n),average[1]))
        if policy in ("clairvoyant","no-check"): assert not trace
        for j,(i,value) in enumerate(trace):
            assert 0<=i<n and s[i]==-1
            if policy=="adaptive": assert i==oracle(tuple(s),budget-j)[1]
            v=2 if fails[i] else w[i]
            assert value==["closed","open","failed"][v]
            s[i]=v; cost+=costs[i]
        if policy=="adaptive": assert oracle(tuple(s),budget-len(trace))[1]==-1
        j=terminal(w if policy=="clairvoyant" else tuple(s))[1]
        win=j>=0 and all(w[i] for i in routes[j])
        result="success" if win else "failure" if j>=0 else "abstain"
        utility=1 if win else -1 if j>=0 else 0
        assert int(row["route"])==j and row["result"]==result
        assert F(row["cost"])==cost and F(row["net"])==utility-cost
    return len(records)


def main(folder):
    for line in (folder/"SHA256SUMS").read_text().splitlines():
        digest,name=line.split()
        assert name in {"episodes.csv","maps.json","summary.json"}
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest
    with (folder/"episodes.csv").open(newline="") as f: rows=list(csv.DictReader(f))
    maps=json.loads((folder/"maps.json").read_text())
    assert [m["seed"] for m in maps]==G["held_out_map_seeds"]
    total=sum(verify_map(m,[r for r in rows if int(r["map_seed"])==m["seed"]]) for m in maps)
    assert total==len(rows)
    summary=json.loads((folder/"summary.json").read_text())
    for p in PROTOCOL["policies"]:
        records=[r for r in rows if r["policy"]==p]
        assert abs(float(mean(F(r["net"]) for r in records))-summary["metrics"][p]["net"])<1e-12
        assert abs(float(mean(F(m["expected"][p]) for m in maps))-summary["metrics"][p]["exact_net"])<1e-12
    print(f"Independent world enumeration: {len(maps)} maps, {total} policy episodes, expected utilities, actions, costs, failures and checks verified.")


if __name__=="__main__": main(Path(sys.argv[1]))
