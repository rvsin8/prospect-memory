"""Post-hoc mechanism control, requested by reviewer after frozen holdout.
Fixed query order, optional reply-dependent stop. Does NOT change primary protocol.
"""
from fractions import Fraction as F
from functools import cache
from itertools import permutations
from statistics import mean
from pathlib import Path
import json
import sys
from study import Map, Planner

ROOT=Path(__file__).resolve().parent


def run():
    rows=[]
    for m in json.loads((ROOT/"evidence/maps.json").read_text()):
        md=Map(tuple(map(tuple,m["routes"])),tuple(map(F,m["prior"])),
               tuple(map(F,m["failure"])),tuple(map(F,m["cost"])),3)
        p=Planner(md)
        @cache
        def optional_stop(s,seq):
            stop=p.terminal(s)[0]
            if not seq:return stop
            i=seq[0]
            proceed=sum(w*optional_stop(child,seq[1:]) for w,child in p.branches(s,i))-md.cost[i]
            return max(stop,proceed)
        scores=[(optional_stop(p.empty,seq),seq) for k in range(md.budget+1)
                for seq in permutations(range(len(md.prior)),k)]
        value,seq=max(scores,key=lambda x:(x[0],-len(x[1]),tuple(-i for i in x[1])))
        adaptive=F(m["expected"]["adaptive"])
        fixed=F(m["expected"]["fixed-optimal"])
        assert adaptive >= value >= fixed
        rows.append({"seed":m["seed"],"fixed_order":seq,"optional_stop_value":str(value),
                     "adaptive_value":str(adaptive),"forced_set_value":str(fixed),
                     "identity_increment":str(adaptive-value)})
    a=mean(F(r["adaptive_value"]) for r in rows)
    s=mean(F(r["optional_stop_value"]) for r in rows)
    f=mean(F(r["forced_set_value"]) for r in rows)
    return {"status":"post-hoc mechanism sensitivity, not frozen primary",
            "adaptive":float(a),"fixed_order_optional_stop":float(s),"forced_fixed_set":float(f),
            "increment_beyond_adaptive_stop":float(a-s),"stop_recovered":float(s-f),
            "maps_positive_identity_increment":sum(F(r["identity_increment"])>0 for r in rows),
            "maps":rows}

if __name__=="__main__":
    output=json.dumps(run(),indent=2)+"\n"
    if len(sys.argv)>1: Path(sys.argv[1]).write_text(output)
    else: print(output,end="")
