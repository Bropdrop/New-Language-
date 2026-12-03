"""Post-freeze bit-parallel evaluation. Identical expressions are evaluated once per state."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from experiments.distinction_003a.evaluator.score import (
    certificate, evaluate_terms, measurements, target_batch, term_set)
from experiments.distinction_003a.evaluator.worlds import population
from world import text_state
from .allocate import commitment, worlds
from .contract import HERE, Invalid, digest, pack, pinned, read, save, validate_proposal


def outcomes(records, rules, sizes=range(1,17)):
    trials, formulas = [], []
    for row in records:
        name,n,seed,arm = row["condition"]
        end = row["events"][-1]
        msg = end["request"]
        p = msg.get("submit") if "error" not in end["response"] else None
        reason = end["response"].get("error",msg.get("stop"))
        handle = None
        pair = None
        obs = []
        for event in row["events"][:-1]:
            if "population" in event["response"]:
                s = event["request"]["observe"]
                y = event["response"]["population"]
                if len(s)!=n or population(rules[name],s)!=y:
                    raise Invalid("observation differs from target")
                obs.append((s,y))
        if p is not None:
            validate_proposal(p,n)
            pair = certificate(rules[name],p,obs)
            expr = {k:p[k] for k in ("feature","prediction")}
            if expr not in formulas:
                formulas.append(expr)
            handle = formulas.index(expr)
        first = None
        previous = {}
        for i,(s,y) in enumerate(obs,1):
            sig = measurements(int(s[::-1],2),n,term_set([]))[0]
            if previous.setdefault(sig,y)!=y:
                first = i
                break
        trials.append(dict(condition=row["condition"],formula=handle,certificate=pair,witness_at=first,
                           status=reason,queries=len(obs),orbits=len({min(s[j:]+s[:j] for j in range(n))
                                                                      for s,_ in obs})))
    pairs = sorted({(t["condition"][0],t["formula"]) for t in trials if t["formula"] is not None})
    def empty():
        return dict(checked=0,errors=0,first=None)
    results = {key:{"development":empty(),"reserved":empty()} for key in pairs}
    domains = []
    pats = term_set(formulas)
    for n in sizes:
        phase = "development" if n<=13 else "reserved"
        stream = sha256()
        census = {name:{} for name in rules}
        first = dict.fromkeys(rules)
        bad_pairs = Counter()
        for word in range(1<<n):
            sig,values,counts = measurements(word,n,pats)
            ys = target_batch(rules,word,n,counts)
            estimates = [evaluate_terms(p,values,counts) for p in formulas]
            stream.update(pack([sig,[ys[name] for name in sorted(rules)],estimates])+b"\n")
            for name,y in ys.items():
                hist = census[name].get(sig)
                if hist is None:
                    hist = census[name][sig] = [Counter(),0,word,y]
                frequencies,total,other,old = hist
                bad_pairs[name] += total-frequencies[y]
                frequencies[y] += 1
                hist[1] += 1
                if first[name] is None and old!=y:
                    first[name] = [[text_state(other,n),old],[text_state(word,n),y]]
            for name,f in pairs:
                sub = results[name,f][phase]
                sub["checked"] += 1
                v = estimates[f][1]
                if ys[name]!=v:
                    sub["errors"] += 1
                    if sub["first"] is None:
                        sub["first"] = [text_state(word,n),ys[name],v]
        domains.append(dict(n=n,states=1<<n,rows_sha256=stream.hexdigest(),
                            census={name:dict(unequal_target_pairs=bad_pairs[name],
                                              ambiguous_classes=sum(len(h[0])>1 for h in groups.values()),
                                              classes=len(groups),first=first[name])
                                    for name,groups in census.items()}))
    for t in trials:
        name,n,*_ = t["condition"]
        i = t["formula"]
        splits = None if i is None else results[name,i]
        exact = splits is not None and all(s["errors"]==0 for s in splits.values())
        cert = t["certificate"] or {}
        primary = bool(exact and cert.get("obstruction") and cert.get("information_added"))
        reachable = {d["n"] for d in domains if d["census"][name]["unequal_target_pairs"]}
        stratum = ("observed" if t["witness_at"] else "reachable_missed" if n in reachable else
                   "elsewhere_only" if reachable else "none_through_domain")
        if i is not None:
            t["status"] = ("refuted_prediction" if not exact else "certified_extension" if primary else
                           "old_only_exact" if not formulas[i]["feature"] else "exact_without_certificate")
        t.update(splits=splits, exact=exact, primary=primary, availability=stratum)
    return dict(formulas=formulas,trials=trials,domains=domains)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    d = parser.parse_args().directory
    rows = pinned(d)
    private = read(d/"allocation.json")
    if commitment(private)!=read(d/"commitment.json"):
        raise Invalid("wrong allocation")
    save(d/"evaluation.json", outcomes(rows,worlds(private)))
