"""Costed sequential stale-fact acquisition; pure standard library, synthetic."""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import argparse
import csv
import hashlib
import json
import random
from statistics import mean

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / "protocol.json").read_text())
G = P["task_generation"]
UNKNOWN, CLOSED, OPEN, FAILED = range(4)
REPLY = {CLOSED: "closed", OPEN: "open", FAILED: "failed"}
POLICIES = P["policies"]


@dataclass(frozen=True)
class Map:
    routes: tuple
    prior: tuple
    fail: tuple
    cost: tuple
    budget: int

    def __post_init__(self):
        n = len(self.prior)
        if not n or len(self.fail) != n or len(self.cost) != n or not 0 <= self.budget <= n:
            raise ValueError("invalid dimensions/budget")
        if any(not 0 <= x <= 1 for x in self.prior + self.fail) or any(c < 0 for c in self.cost):
            raise ValueError("invalid probability or negative cost")
        if not self.routes or any(not r or len(set(r)) != len(r) or not all(0 <= i < n for i in r) for r in self.routes):
            raise ValueError("invalid route")


def task(seed):
    rng = random.Random(seed)
    routes = []
    for size in G["route_sizes"]:
        choices = [r for r in combinations(range(G["facts"]), size) if r not in routes]
        routes.append(rng.choice(choices))
    def vector(key):
        return tuple(F(str(rng.choice(G[key]))) for _ in range(G["facts"]))
    return Map(tuple(routes), vector("remembered_open_probability"),
               vector("check_failure_probability"), vector("check_cost"), G["budget"])


class Planner:
    def __init__(self, m):
        self.m = m
        self.empty = (UNKNOWN,) * len(m.prior)

    def terminal(self, s):
        best, action = F(0), -1
        for j, route in enumerate(self.m.routes):
            p = F(1)
            for i in route:
                p *= 1 if s[i] == OPEN else 0 if s[i] == CLOSED else self.m.prior[i]
            reward = 2 * p - 1
            if reward > best:
                best, action = reward, j
        return best, action

    def branches(self, s, i):
        assert s[i] == UNKNOWN
        p, f = self.m.prior[i], self.m.fail[i]
        for reply, mass in ((CLOSED, (1-f)*(1-p)), (OPEN, (1-f)*p), (FAILED, f)):
            if mass:
                yield mass, s[:i] + (reply,) + s[i+1:]

    @lru_cache(maxsize=None)
    def adaptive(self, s):
        best, _ = self.terminal(s)
        action = -1
        if sum(v != UNKNOWN for v in s) < self.m.budget:
            for i, v in enumerate(s):
                if v == UNKNOWN:
                    score = sum(p*self.adaptive(t)[0] for p,t in self.branches(s,i)) - self.m.cost[i]
                    if score > best:
                        best, action = score, i
        return best, action

    @lru_cache(maxsize=None)
    def fixed_value(self, s, remaining):
        if not remaining:
            return self.terminal(s)[0]
        i, *rest = remaining
        return sum(p*self.fixed_value(t,tuple(rest)) for p,t in self.branches(s,i)) - self.m.cost[i]

    def fixed_options(self):
        return [(self.fixed_value(self.empty,c), c)
                for k in range(self.m.budget+1) for c in combinations(range(len(self.empty)),k)]

    def optimal_fixed(self):
        return max(self.fixed_options(), key=lambda x: (x[0], -len(x[1]), tuple(-i for i in x[1])))

    def random_fixed(self):
        options = self.fixed_options()
        return max(((mean(v for v,c in options if len(c)==k),k) for k in range(self.m.budget+1)),
                   key=lambda x:(x[0],-x[1]))

    def clairvoyant_value(self):
        # True states are used only for oracle ceiling, not achievable policies.
        out=F(0)
        for bits in product((CLOSED,OPEN), repeat=len(self.empty)):
            mass=F(1)
            for p,b in zip(self.m.prior,bits):
                mass *= p if b==OPEN else 1-p
            out += mass*self.terminal(bits)[0]
        return out

    def simulate(self, policy, bits, fails, random_set=(), fixed=()):
        # Do not pass actual bits/fails to policy functions; only reveal selected replies.
        s = self.empty
        trace = []
        predetermined = iter(fixed if policy=="fixed-optimal" else random_set)
        while True:
            if policy == "adaptive": _, i = self.adaptive(s)
            elif policy in ("fixed-optimal","fixed-random"): i=next(predetermined,-1)
            else: i=-1
            if i < 0: break
            assert s[i]==UNKNOWN and len(trace)<self.m.budget
            reply = FAILED if fails[i] else bits[i]
            s=s[:i]+(reply,)+s[i+1:]
            trace.append((i, REPLY[reply]))
        _, action=self.terminal(bits if policy=="clairvoyant" else s)
        success=action>=0 and all(bits[i]==OPEN for i in self.m.routes[action])
        reward=1 if success else -1 if action>=0 else 0
        cost=sum((self.m.cost[i] for i,_ in trace), F(0))
        return {"route":action,"result":"success" if success else "failure" if action>=0 else "abstain",
                "checks":len(trace),"cost":str(cost),"net":str(F(reward)-cost),
                "trace":json.dumps(trace,separators=(",",":"))}


def draw(m,seed):
    rng=random.Random(seed)
    bits=tuple(OPEN if rng.random()<p else CLOSED for p in m.prior)
    fails=tuple(rng.random()<f for f in m.fail)
    return bits,fails


def run(seeds, output):
    rows=[]; maps=[]
    for seed in seeds:
        m=task(seed); pl=Planner(m)
        a=pl.adaptive(pl.empty)[0]; b,fixed=pl.optimal_fixed(); z,k=pl.random_fixed()
        n=pl.terminal(pl.empty)[0]; o=pl.clairvoyant_value()
        assert o>=a>=b>=z and b>=n and min(a,b,z,n,o)>=0
        maps.append(dict(seed=seed,routes=m.routes,prior=list(map(str,m.prior)),failure=list(map(str,m.fail)),
                         cost=list(map(str,m.cost)),fixed=fixed,random_size=k,
                         expected=dict(zip(POLICIES,map(str,(a,b,z,n,o))))))
        for ep in range(G["episodes_per_map"]):
            eseed=G["episode_seed_offset"]+seed*1000+ep
            bits,fails=draw(m,eseed)
            random_set=tuple(sorted(random.Random(eseed+100000000).sample(range(len(bits)),k)))
            for policy in POLICIES:
                rec=pl.simulate(policy,bits,fails,random_set,fixed)
                rows.append(dict(map_seed=seed,episode=ep,episode_seed=eseed,policy=policy,
                                 hidden="".join("1" if x==OPEN else "0" for x in bits),
                                 failures="".join("1" if x else "0" for x in fails),**rec))
        # cached planner lives solely on this map
        pl.adaptive.cache_clear(); pl.fixed_value.cache_clear()
    output.mkdir(parents=True,exist_ok=True)
    with (output/"episodes.csv").open("w", newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (output/"maps.json").write_text(json.dumps(maps,indent=2)+"\n")
    summarize(rows,maps,output)


def summarize(rows,maps,out):
    metrics={}
    for p in POLICIES:
        r=[x for x in rows if x["policy"]==p]
        metrics[p]={"net":mean(float(F(x["net"])) for x in r),"cost":mean(float(F(x["cost"])) for x in r),
                    "checks":mean(x["checks"] for x in r),"success":sum(x["result"]=="success" for x in r)/len(r),
                    "failure":sum(x["result"]=="failure" for x in r)/len(r),
                    "abstain":sum(x["result"]=="abstain" for x in r)/len(r),
                    "failed_queries":sum(sum(v=="failed" for _,v in json.loads(x["trace"])) for x in r),
                    "exact_net":mean(float(F(m["expected"][p])) for m in maps)}
    diffs=[]
    for m in maps:
        seed=m["seed"]
        d={p:mean(F(x["net"]) for x in rows if x["map_seed"]==seed and x["policy"]==p)
           for p in ("adaptive","fixed-optimal")}
        diffs.append(float(d["adaptive"]-d["fixed-optimal"]))
    rng=random.Random(6031)
    boot=sorted(mean(rng.choices(diffs,k=len(diffs))) for _ in range(10000))
    exact=metrics["adaptive"]["exact_net"]-metrics["fixed-optimal"]["exact_net"]
    ci=[boot[250],boot[9749]]
    result={"maps":len(maps),"episodes":len(rows)//len(POLICIES),"metrics":metrics,
            "paired_difference":mean(diffs),"exact_difference":exact,"cluster_bootstrap_95":ci,
            "map_differences":diffs,"decision":"scoped synthetic improvement" if ci[0]>0 and exact>=.02 else "inconclusive or below practical threshold"}
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    with (out/"SHA256SUMS").open("w") as f:
        for name in ("episodes.csv","maps.json","summary.json"):
            f.write(hashlib.sha256((out/name).read_bytes()).hexdigest()+"  "+name+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--split",choices=("design","held-out"),required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    run(G["design_map_seeds"] if args.split=="design" else G["held_out_map_seeds"], args.out)
