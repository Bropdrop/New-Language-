"""Independent numerical replay. This module imports no investigator, simulator or primary scorer."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from experiments.distinction_003a.independent import (
    count, inputs, match, prediction, signature, targets, witness_check)
from .audit import replay
from .contract import HERE, TRIALS, digest, pack, pinned, read, save, setup_hash


def unseal(private, public):
    match(private["setup"],setup_hash(),"frozen setup")
    match(len(bytes.fromhex(private["seed"])),32,"allocation entropy length")
    match(len(bytes.fromhex(private["salt"])),32,"commitment salt length")
    match(public,dict(setup=private["setup"],allocation_sha256=digest(pack(private))),"allocation commitment")
    used = {int(sha256(f"DISTINCTION-003A/pilot/v1/{i}".encode()).hexdigest()[:4],16) for i in range(4)}
    words = [list(map(int,format(i,"04b")[::-1])) for i in range(16)]
    embedded = [[x[j] for x in words] for j in range(4)]
    embedded += [[x[j]^x[j+1] for x in words] for j in range(3)]
    embedded += [[x[j]^(x[j+1]|x[j+2]) for x in words] for j in range(2)]
    used.update(sum(bit<<i for i,bit in enumerate(col)) for col in embedded)
    match(sorted(used),private["excluded"],"previously exposed tables")
    selected = []
    for i,attempt in enumerate(private["attempts"]):
        if len(selected)>=8:
            raise ValueError("continued allocation after eighth table")
        v = int(sha256(bytes.fromhex(private["seed"]+format(i,"08x"))).hexdigest()[:4],16)
        match([v,v not in used],attempt,"unscreened draw")
        if v not in used:
            selected.append(v)
            used.add(v)
    match(len(selected),8,"eight retained worlds")
    match(selected,private["tables"],"issued worlds")
    return {**{f"draw-{i}":dict(kind="table4",table=v) for i,v in enumerate(selected)},
            "control-identity":dict(kind="identity"),"control-two-step":dict(kind="two_step")}


def check_scores(rows, rules, report, sizes=range(1,17)):
    expressions, trials = [], []
    for row in rows:
        events = row["events"]
        world,n,_,_ = row["condition"]
        obs = {}
        first = None
        ys = {}
        for e in events[:-1]:
            if "population" not in e["response"]:
                continue
            s = e["request"]["observe"]
            actual = targets(s,{"w":rules[world]})["w"]
            match(actual,e["response"]["population"],"disclosed label")
            obs[s] = actual
            key = signature(s)
            if ys.setdefault(key,actual)!=actual and first is None:
                first = len(obs)
        final = events[-1]
        p = final["request"].get("submit") if "error" not in final["response"] else None
        idx = None
        if p is not None:
            expr = dict(feature=p["feature"],prediction=p["prediction"])
            if expr not in expressions:
                expressions.append(expr)
            idx = expressions.index(expr)
        trials.append(dict(condition=row["condition"], formula=idx,
                           status=final["response"].get("error",final["request"].get("stop")),
                           queries=len(obs), certificate=witness_check(p,rules[world],obs),
                           orbits=len({min((s+s)[j:j+n] for j in range(n)) for s in obs}),
                           witness_at=first))
    match(report["formulas"],expressions,"complete definitions")
    combos = {(t["condition"][0],t["formula"]) for t in trials if t["formula"] is not None}
    errors = {pair:{phase:dict(checked=0,errors=0,first=None) for phase in ("development","reserved")}
              for pair in combos}
    patterns = {s for expr in expressions for _,s in expr["feature"]}
    availability = defaultdict(set)
    match([d["n"] for d in report["domains"]],list(sizes),"certification scope")
    for n,domain in zip(sizes,report["domains"]):
        phase = "reserved" if n>=14 else "development"
        stream = sha256()
        classes = defaultdict(list)
        for i in range(2**n):
            text = format(i,f"0{n}b")[::-1]
            sig = signature(text)
            ys = targets(text,rules)
            values = inputs(sig,n)
            counts = {s:count(s,text) for s in patterns}
            estimates = [prediction(expr,values,counts) for expr in expressions]
            stream.update(pack([sig,[ys[w] for w in sorted(rules)],estimates])+b"\n")
            classes[sig].append((i,tuple(ys[w] for w in rules)))
            for world,f in combos:
                item = errors[world,f][phase]
                item["checked"] += 1
                if estimates[f][1] != ys[world]:
                    item["errors"] += 1
                    if item["first"] is None:
                        item["first"] = [text,ys[world],estimates[f][1]]
        census = {}
        for j,world in enumerate(rules):
            unlike = ambiguous = 0
            earliest = None
            for group in classes.values():
                hist = Counter(y[j] for _,y in group)
                if len(hist) <= 1:
                    continue
                ambiguous += 1
                unlike += (len(group)**2 - sum(v*v for v in hist.values()))//2
                a,y = group[0]
                b,z = next((i,t[j]) for i,t in group if t[j]!=y[j])
                if earliest is None or b<earliest[0]:
                    earliest = (b,[[format(a,f"0{n}b")[::-1],y[j]],[format(b,f"0{n}b")[::-1],z]])
            census[world] = dict(unequal_target_pairs=unlike,ambiguous_classes=ambiguous,
                                 classes=len(classes),first=earliest[1] if earliest else None)
            if ambiguous:
                availability[world].add(n)
        match(domain,dict(n=n,states=sum(map(len,classes.values())),rows_sha256=stream.hexdigest(),
                          census=census),"independent population, prediction, census and scope")
    for t in trials:
        world,n,_,_ = t["condition"]
        f = t["formula"]
        sub = errors.get((world,f))
        exact = sub is not None and sum(s["errors"] for s in sub.values())==0
        cert = t["certificate"]
        primary = bool(exact and cert and cert["obstruction"] and cert["information_added"])
        if t["witness_at"] is not None:
            availability_label = "observed"
        elif n in availability[world]:
            availability_label = "reachable_missed"
        else:
            availability_label = "elsewhere_only" if availability[world] else "none_through_domain"
        if f is not None:
            if not exact:
                t["status"] = "refuted_prediction"
            elif primary:
                t["status"] = "certified_extension"
            else:
                t["status"] = "exact_without_certificate" if expressions[f]["feature"] else "old_only_exact"
        t.update(splits=sub,exact=exact,primary=primary,availability=availability_label)
    match(report["trials"],trials,"all verdicts and splits")


def accounting(rows, report):
    per_run, discovery, disclosures = [], Counter(), Counter()
    for row,t in zip(rows, report["trials"]):
        world,n,seed,arm = row["condition"]
        p = row["events"][-1]["request"].get("submit")
        events = row["events"]
        obs = dict(populations=t["queries"],requests=len(events),rejected=sum(
            "error" in e["response"] for e in events),terminal_decisions=1,retries=0,
            simulator_cell_updates_equivalent=n*t["queries"]*(1+(world=="control-two-step")))
        disclosures.update(obs)
        work = dict(row["work"])
        work.update(signature_pair_comparisons_proxy=n*(n//2)*work["signature_states"],
                    signature_literal_visits_proxy=23*n*work["signature_states"],
                    fits=len(row["attempts"]),failed_fits=sum(a["status"]!="fit" for a in row["attempts"]))
        discovery.update(work)
        per_run.append(dict(condition=row["condition"],discovery=work,observations=obs,
                            feature_bytes=None if p is None else len(pack(p["feature"])),
                            prediction_bytes=None if p is None else len(pack(p["prediction"])),
                            terminal_bytes=len(pack(events[-1]["request"]))))
    cases = sum(d["states"] for d in report["domains"])
    cells = sum(d["n"]*d["states"] for d in report["domains"])
    formulas = report["formulas"]
    trials = report["trials"]
    comparisons = {(t["condition"][0],t["formula"]) for t in trials if t["formula"] is not None}
    cert = dict(shared_state_summaries=cases,world_populations=cases*len(TRIALS),
                simulator_cell_updates_equivalent=cells*(len(TRIALS)+1),
                signature_pair_comparisons_proxy=sum(d["n"]*(d["n"]//2)*d["states"] for d in report["domains"]),
                shared_expression_evaluations=cases*len(formulas),
                shared_prediction_term_visits=cases*sum(len(f["prediction"]) for f in formulas),
                feature_literal_visits_unshared_proxy=cells*sum(
                    len(s)-s.count("?") for f in formulas for _,s in f["feature"]),
                world_expression_comparisons=cases*len(comparisons),
                submitted_prediction_cases=cases*sum(t["formula"] is not None for t in trials),
                rechecked_labels=disclosures["populations"],
                rechecked_witness_rows=2*sum(t["certificate"] is not None for t in trials))
    return dict(per_run=per_run,discovery_totals=discovery,observation_totals=disclosures,
                exhaustive_certification_per_numerical_pass=cert,passes=2,
                independent_policy_replays=len(rows),independent_policy_replay_label_checks=disclosures["populations"],
                experimental_model_calls=0,paid_inference_calls=0,per_submission_new_interpreter_bytes=0)


def verify(d):
    rows = pinned(d)
    rules = unseal(read(d/"allocation.json"),read(d/"commitment.json"))
    for row in rows:
        replay(row,rules[row["condition"][0]])
    report = read(d/"evaluation.json")
    check_scores(rows,rules,report)
    return accounting(rows,report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    d = parser.parse_args().directory
    save(d/"verification.json",verify(d))
