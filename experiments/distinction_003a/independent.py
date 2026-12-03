"""Reference checker: cell lists, overlapped string matching and direct truth-table lookup."""
from functools import lru_cache
from hashlib import sha256
import re

from .wire import Exhausted, Invalid, digest, pack, state, validate


class Refuted(ValueError):
    pass


def match(actual, expected, label):
    if pack(actual) != pack(expected):
        raise Refuted("mismatch in " + label)


@lru_cache(maxsize=512)
def matcher(s):
    return re.compile("(?="+s.replace("?", "[01]")+")")


def count(s, text):
    return sum(1 for _ in matcher(s).finditer((text*len(s))[:len(text)+len(s)-1]))


def signature(text):
    n = len(text)
    delta = [sum(a != b for a,b in zip(text,text[d:]+text[:d])) for d in range(1,n//2+1)]
    triple = count("111",text)
    f = (2*count("1000",text) - 4*count("11000",text) + 2*count("11?00",text)
         - count("1?00",text) + 2*count("1?000",text))
    return (text.count("1"), *delta, triple, f)


def inputs(sig,n):
    sources = {"W":sig[0],"one":1,"n":n,"T111":sig[-2],"f2":sig[-1]}
    for d in range(1,9):
        k = abs(d)%n
        if k>n//2:
            k=n-k
        delta = 0 if k==0 else sig[k]
        sources["D"+str(d)] = delta
        sources["C"+str(d)] = (2*sig[0]-delta)//2
    return sources


def prediction(p, values, counts):
    new = sum(k*counts[s] for k,s in p["feature"])
    yhat = sum(k*(values[s] if s!="g" else new) for k,s in p["prediction"])
    return [new,yhat]


def targets(text, worlds):
    x = list(map(int,text))
    n = len(x)
    windows = [sum(x[(i+j)%n] << j for j in range(4)) for i in range(n)]
    results = {}
    for key,w in worlds.items():
        if w["kind"] == "table4":
            results[key] = sum((w["table"] >> j) % 2 for j in windows)
        elif w["kind"] == "identity":
            results[key] = sum(x)
        elif w["kind"] == "two_step":
            z = x
            for _ in range(2):
                z = [int(z[i-1] != max(z[i],z[(i+1)%n])) for i in range(n)]
            results[key] = sum(z)
        else:
            raise Invalid("unknown world")
    return results


def inspect_events(events, world):
    if not 1<=len(events)<=40:
        raise Invalid("interaction limit")
    observed = {}
    terminal = None
    status = None
    for i,e in enumerate(events):
        q,a = e["request"],e["response"]
        try:
            if i==39 and not (isinstance(q,dict) and len(q)==1 and ("submit" in q or "stop" in q)):
                terminal = i
                raise Exhausted()
            if not isinstance(q,dict) or len(q)!=1:
                raise Invalid()
            if "observe" in q:
                s = q["observe"]
                if len(observed)>=32:
                    raise Exhausted()
                if not state(s) or s in observed:
                    raise Invalid()
                y = targets(s,{"w":world})["w"]
                expected = {"population":y}
                observed[s] = y
            elif "submit" in q or "stop" in q:
                terminal = i
                if "submit" in q:
                    validate(q["submit"])
                elif q["stop"] not in ("no_fit","resource_exhausted"):
                    raise Invalid()
                expected = {"frozen_sha256":digest(pack(q))}
            elif "invalid_frame_sha256" in q:
                if a not in ({"error":"invalid_input"},{"error":"resource_exhausted"}):
                    raise Refuted("malformed frame disclosed data")
                expected = a
            else:
                raise Invalid()
        except (Invalid,Exhausted) as exc:
            status = "resource_exhausted" if isinstance(exc,Exhausted) else "invalid_input"
            expected = {"error":status}
            if terminal is not None:
                expected["frozen_sha256"] = digest(pack(q))
        match(a,expected,"oracle response / terminal commitment")
        if terminal is not None and i != len(events)-1:
            raise Refuted("events after freeze")
    if terminal is None:
        if len(events)!=40:
            raise Invalid("missing terminal submission")
        return observed,None,"resource_exhausted"
    final = events[-1]
    if "error" in final["response"]:
        return observed,None,status
    return observed,final["request"].get("submit"),final["request"].get("stop")


def witness_check(p, world, observations):
    if p is None or p["witness"] is None:
        return None
    rows = []
    for text,y in p["witness"]:
        sig = signature(text)
        counts = {s:count(s,text) for _,s in p["feature"]}
        new,pred = prediction(p,inputs(sig,len(text)),counts)
        rows.append({"state":text,"claimed":y,"true":targets(text,{0:world})[0],"R2":list(sig),
                     "g":new,"predicted":pred,"observed":observations.get(text)==y})
    valid = rows[0]["R2"]==rows[1]["R2"] and all(r["observed"] and r["claimed"]==r["true"] for r in rows)
    return {"rows":rows,"obstruction":valid and rows[0]["true"]!=rows[1]["true"],
            "information_added":rows[0]["R2"]==rows[1]["R2"] and rows[0]["g"]!=rows[1]["g"]
                                and all(r["state"] in observations for r in rows)}


def replay(worlds, records):
    trials, proposals = [], []
    for r in records:
        w = worlds[r["trial"]]
        obs,p,reason = inspect_events(r["events"],w)
        signatures = {}
        at = None
        for i,(s,y) in enumerate(obs.items(),1):
            key = signature(s)
            if key in signatures and y!=signatures[key] and at is None:
                at = i
            signatures[key]=y
        trials.append({"trial":r["trial"],"arm":r["arm"],"status":reason,
                       "queries":len(obs),"witness_at":at,"certificate":witness_check(p,w,obs),
                       "bytes":None if p is None else {"feature":len(pack(p["feature"])),
                                                      "prediction":len(pack(p["prediction"]))},
                       "splits":{}})
        proposals.append(p)
    motifs = sorted({s for p in proposals if p for _,s in p["feature"]})
    found = dict.fromkeys(worlds)
    domains = []
    for n in range(1,17):
        phase = "development" if n<13 else "reserved"
        histories = {k:{} for k in worlds if found[k] is None}
        stream = sha256()
        checked = 0
        for t in trials:
            t["splits"].setdefault(phase,{"checked":0,"errors":0,"first":None})
        for i in range(2**n):
            text = format(i,f"0{n}b")[::-1]
            sig = signature(text)
            ys = targets(text,worlds)
            values = inputs(sig,n)
            counts = {s:count(s,text) for s in motifs}
            estimates = []
            for t,p in zip(trials,proposals):
                pred = prediction(p,values,counts) if p is not None else None
                estimates.append(pred)
                if pred is not None:
                    result = t["splits"][phase]
                    result["checked"] += 1
                    y = ys[t["trial"]]
                    if y!=pred[1]:
                        result["errors"] += 1
                        if result["first"] is None:
                            result["first"] = [text,y,pred[1]]
            for k,history in histories.items():
                if found[k] is None:
                    if sig not in history:
                        history[sig] = (text,ys[k])
                    elif history[sig][1] != ys[k]:
                        other,old = history[sig]
                        found[k] = {"states":[other,text],"targets":[old,ys[k]],"R2":list(sig)}
            stream.update(pack([list(sig),[ys[k] for k in sorted(ys)],estimates])+b"\n")
            checked += 1
        domains.append({"n":n,"states":checked,"rows_sha256":stream.hexdigest()})
    for p,t in zip(proposals,trials):
        if p is None:
            continue
        if sum(s["errors"] for s in t["splits"].values()):
            status = "refuted_prediction"
        elif p["feature"]==[]:
            status = "old_only_exact"
        elif t["certificate"] and t["certificate"]["obstruction"] and t["certificate"]["information_added"]:
            status = "certified_extension"
        elif not p["witness"] and t["queries"]==32:
            status = "missing_witness_at_query_cap"
        else:
            status = "uncertified_exact_prediction"
        t["status"]=status
    return {"trials":trials,"domains":domains,"evaluator_only_obstructions":found}
