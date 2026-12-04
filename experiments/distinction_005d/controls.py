"""Controls outside the census. In particular, a partial result cannot exclude an expression."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from experiments.distinction_005a.audit import check
from experiments.distinction_005b.learner import count_program
from .audit import Auditor,lower_bounds
from .search import Observations,encode,registry
from .semantics import decode,polynomial
from .verify import certify,check_panel,read,union,verdict


def controls(d):
    panel,data,catalogue = [read(d/(k+".json")) for k in ("panel","observations","catalogue")]
    obs = Observations(data)
    auditor = Auditor(data["states"],[p["table"] for p in panel])
    checks = {}
    def rejects(name,fn):
        try:
            fn()
        except ValueError as exc:
            checks[name] = str(exc)
        else:
            raise ValueError("control accepted: "+name)

    cut = registry(obs,(8,),edge_limit=0)
    check(not cut["complete"],"capped search marked complete")
    bounds,_ = lower_bounds(auditor,(8,),scalar_limit=1)
    check(bounds is None,"partial independent coverage")
    unknown = verdict(None,0,False,None,False)
    impossible = verdict(None,0,True,None,True)
    check(unknown[0]=="unresolved" and union([unknown,impossible])==unknown,"partial subset exclusion")
    checks["capped_search_and_replay"] = unknown[0]
    check(verdict(None,None,True,None,True)==unknown,"unwitnessed exclusion")
    checks["without_contradiction"] = unknown[0]

    j = next(i for i,p in enumerate(panel) if p["table"]==0xa8a8a888)
    r = next(r for r in catalogue["rows"] if r["registry"]==[8,14])
    w = r["wires"][j]
    check(certify(panel[j]["table"],w)["wire"]==w,"two-gate fixture")
    checks["feasible_despite_incomplete_minimum"] = verdict(w,0,False,None,False)[0]
    check(union([verdict(w,0,True,len(w),True),unknown])==("certified_possible",w,None),
          "unearned optimum")
    rejects("omitted_feasible_wire",lambda:verdict(None,0,True,len(w),True))
    rejects("forged_shorter_witness",lambda:verdict(w,0,True,len(w)+1,True))
    rejects("missing_second_definition",lambda:decode(w[:-4]))
    rejects("duplicate_definitions",lambda:decode(w[:-4]+w[1:5]))
    rejects("corrupted_certified_target",lambda:certify(panel[j]["table"]^1,w))
    corrupt = deepcopy(data)
    corrupt["labels"][0][0] += 1
    rejects("corrupt_observation",lambda:check_panel(panel,corrupt))

    # This arithmetic control has a rational measurement as target; it is outside the Boolean panel.
    path = "SSSXSX"
    pops = [count_program(s,path,None) for s in data["states"]]
    sums = [p+s.count("1") for s,p in zip(data["states"],pops)]
    check(all(u%2==0 for u in sums),"half integral fixture")
    rational = dict(states=data["states"],labels=[[u//2 for u in sums]])
    result = registry(Observations(rational),())
    wire = result["wires"][0]
    expected = encode((),2,[("W",1),(path,1)])
    check(result["complete"] and wire and polynomial(wire)[:2]==polynomial(expected)[:2] and
          decode(wire)[1]==2,"rational correction lost")
    checks["rational_multi_term_control"] = dict(wire=wire,bits=len(wire),denominator=2)
    # Check signed inherited corrections against a true Boolean table, the complement of sparse parity.
    t = 0xffffffff^panel[1]["table"]
    complement = dict(states=data["states"],labels=[[len(s)-v for s,v in zip(data["states"],data["labels"][1])]])
    result = registry(Observations(complement),())
    wire = result["wires"][0]
    bounds,_ = lower_bounds(Auditor(data["states"],[t]),())
    check(result["complete"] and wire and bounds==[len(wire)],"signed optimum")
    certify(t,wire)
    checks["signed_scalar_control"] = dict(wire=wire,bits=len(wire))
    return checks


if __name__=="__main__":
    d,out = map(Path,sys.argv[1:])
    out.write_text(json.dumps(controls(d),indent=2)+"\n")
