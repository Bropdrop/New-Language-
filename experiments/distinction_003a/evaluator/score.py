"""Post-freeze, bit-packed evaluation. Shared work across matched arms is explicit."""
import argparse
from hashlib import sha256
from pathlib import Path
import resource
import time

from world import nonlinear_step, rotate, spectrum, text_state
from ..wire import ROOT, Invalid, decode, digest, pack, read, save, validate
from .worlds import pilot_worlds, population

F2 = ((2,"1000"), (-4,"11000"), (2,"11?00"), (-1,"1?00"), (2,"1?000"))


def measurements(word, n, patterns):
    phi = spectrum(word, n)
    full = (1 << n)-1
    shifts = [rotate(word, n, j) for j in range(5)]
    counts = {}
    for s in patterns:
        bits = full
        for j, c in enumerate(s):
            if c != "?":
                bits &= shifts[j] if c == "1" else ~shifts[j]
        counts[s] = bits.bit_count()
    t = (shifts[0] & shifts[1] & shifts[2]).bit_count()
    f = sum(k*counts[s] for k, s in F2)
    sig = (*phi, t, f)
    values = {"one":1, "n":n, "W":phi[0], "T111":t, "f2":f}
    for d in range(1,9):
        k = min(d%n, (-d)%n)
        delta = phi[k] if k else 0
        values[f"D{d}"] = delta
        values[f"C{d}"] = phi[0] - delta//2
    return sig, values, counts


def evaluate_terms(p, values, counts):
    g = sum(k*counts[s] for k,s in p["feature"])
    prediction = sum(k*(g if s == "g" else values[s]) for k,s in p["prediction"])
    return g, prediction


def target_batch(worlds, word, n, counts):
    out = {}
    for key, world in worlds.items():
        if world["kind"] == "identity":
            y = word.bit_count()
        elif world["kind"] == "two_step":
            y = nonlinear_step(nonlinear_step(word,n), n).bit_count()
        else:
            y = sum(counts[format(i,"04b")[::-1]] for i in range(16) if world["table"] >> i & 1)
        out[key] = y
    return out


def term_set(proposals):
    return {s for _,s in F2} | {format(j,"04b") for j in range(16)} | {
        s for p in proposals if p is not None for _,s in p["feature"]}


def decision(record):
    event = record["events"][-1]
    msg = event["request"]
    if "frozen_sha256" in event["response"] and event["response"]["frozen_sha256"] != digest(pack(msg)):
        raise Invalid("terminal digest mismatch")
    if "error" in event["response"] or "frozen_sha256" not in event["response"]:
        return None, event["response"].get("error", "resource_exhausted")
    if "stop" in msg:
        return None, msg["stop"]
    validate(msg["submit"])
    return msg["submit"], None


def generations(events):
    return [(e["request"]["observe"], e["response"]["population"]) for e in events if "population" in e["response"]]


def certificate(world, p, observations):
    if p is None or p["witness"] is None:
        return None
    rows = []
    for s, claimed in p["witness"]:
        sig, values, counts = measurements(int(s[::-1],2),len(s),term_set([p]))
        g, predicted = evaluate_terms(p,values,counts)
        rows.append({"state":s, "claimed":claimed, "true":population(world,s), "R2":list(sig),
                     "g":g, "predicted":predicted, "observed":(s,claimed) in observations})
    a,b = rows
    same = a["R2"] == b["R2"]
    valid = all(r["claimed"] == r["true"] and r["observed"] for r in rows)
    return {"rows":rows, "obstruction":valid and same and a["true"] != b["true"],
            "information_added":same and a["g"] != b["g"] and
                                all(r["state"] in dict(observations) for r in rows)}


def run(worlds, records):
    decisions = [decision(r) for r in records]
    proposals = [p for p,_ in decisions]
    patterns = term_set(proposals)
    diagnostics = {key:None for key in worlds}
    trials = []
    for record,(p,stop) in zip(records,decisions):
        obs = generations(record["events"])
        seen = {}
        first_witness = None
        for i,(s,y) in enumerate(obs,1):
            sig = measurements(int(s[::-1],2),len(s),patterns)[0]
            if population(worlds[record["trial"]],s) != y:
                raise Invalid("false observation")
            if seen.setdefault(sig,y) != y and first_witness is None:
                first_witness = i
        size = None if p is None else {k:len(pack(p[k])) for k in ("feature","prediction")}
        trials.append({"trial":record["trial"],"arm":record["arm"],"status":stop,"queries":len(obs),
                       "witness_at":first_witness, "certificate":certificate(worlds[record["trial"]],p,obs),
                       "bytes":size, "splits":{s:{"checked":0,"errors":0,"first":None}
                                               for s in ("development","reserved")}})
    domains = []
    for n in range(1,17):
        diff = sha256()
        reps = {key:{} for key in worlds if diagnostics[key] is None}
        split = "development" if n <= 12 else "reserved"
        for word in range(1 << n):
            sig, values, counts = measurements(word,n,patterns)
            ys = target_batch(worlds,word,n,counts)
            for key,bucket in reps.items():
                if diagnostics[key] is None:
                    other,old = bucket.setdefault(sig,(word,ys[key]))
                    if old != ys[key]:
                        diagnostics[key] = {"R2":list(sig), "states":[text_state(other,n),text_state(word,n)],
                                            "targets":[old,ys[key]]}
            predictions = []
            for t,p in zip(trials,proposals):
                if p is None:
                    predictions.append(None)
                    continue
                g,pred = evaluate_terms(p,values,counts)
                predictions.append([g,pred])
                sub = t["splits"][split]
                sub["checked"] += 1
                y = ys[t["trial"]]
                if y != pred:
                    sub["errors"] += 1
                    if sub["first"] is None:
                        sub["first"] = [text_state(word,n),y,pred]
            diff.update(pack([sig, [ys[k] for k in sorted(worlds)],predictions])+b"\n")
        domains.append({"n":n,"states":1<<n,"rows_sha256":diff.hexdigest()})
    for t,p in zip(trials,proposals):
        if p is None:
            continue
        if any(v["errors"] for v in t["splits"].values()):
            t["status"] = "refuted_prediction"
        elif not p["feature"]:
            t["status"] = "old_only_exact"
        elif t["certificate"] and all(t["certificate"][k] for k in ("obstruction","information_added")):
            t["status"] = "certified_extension"
        elif p["witness"] is None and t["queries"] == 32:
            t["status"] = "missing_witness_at_query_cap"
        else:
            t["status"] = "uncertified_exact_prediction"
    return {"trials":trials,"domains":domains,"evaluator_only_obstructions":diagnostics}


def pinned(directory):
    raw = (directory/"frozen.jsonl").read_bytes()
    frozen = [decode(line) for line in raw.splitlines()]
    anchor = read(ROOT/"evidence/freeze.json")
    actual = {"protocol_sha256":digest((ROOT/"PROTOCOL.md").read_bytes()),
              "transcripts_sha256":digest(raw),
              "terminal_sha256":[r["events"][-1]["response"]["frozen_sha256"] for r in frozen]}
    if actual != anchor or read(directory/"freeze.json") != anchor:
        raise Invalid("frozen pilot digest mismatch")
    return frozen


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    directory = parser.parse_args().directory
    records = pinned(directory)
    worlds = pilot_worlds()
    started = time.monotonic()
    save(directory/"worlds.json",worlds)
    save(directory/"evaluation.json",run(worlds,records))
    save(directory/"evaluation_runtime.json",{"wall_seconds":time.monotonic()-started,
         "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"scope":"Linux evaluator process"})
