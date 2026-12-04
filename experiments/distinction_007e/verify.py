"""Independent release, chronology, admission and economic audit. No deployment imports."""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from math import isqrt
from pathlib import Path
from experiments.distinction_007c import verify as c
from experiments.distinction_007d import audit as d
from experiments.distinction_007d import economics

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "distinction_007d/evidence"
PRICES = (128,8192)
require = d.require


def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()


def read_gzip(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def packet_margins(old):
    """Recompute both source measurements from actual verified query sessions."""
    site_panels = {p:[[0,0],[0,0]] for p in d.PROFILES}
    source_data = read_gzip(PREVIOUS/"sessions.json.gz")
    design,pool,weights,paths,lengths,fees = old
    spread = max(max(row)-min(row) for row in fees.values())
    setups = {a:economics.setup(a,design,paths,fees) for a in d.ARMS}
    sums = {}
    for i,stream in enumerate(source_data["streams"]):
        profile = d.PROFILES[i//8]
        initial,truth = d.allocation(source_data["seed"],profile,i%8,pool,weights)
        require((stream["profile"],stream["initial"],stream["i"])==(profile,initial,i%8),"historical assignment")
        snaps,*_ = d.audit_stream(stream,truth,paths,lengths,fees,spread)
        cohort = "primary" if i//8<4 else "stress"
        meters = snaps[512]
        for a,m in meters.items():
            sums.setdefault((cohort,a),Counter()).update(m)
        e,a = meters["eager"],meters["adaptive"]
        moves = e["installs"]-a["installs"]
        benefit = (150*(e["target_queries"]-a["target_queries"]) + moves*141
                   + e["target_terms"]-a["target_terms"]
                   - 1024-32*10-16*512-16*31-a["fit_work"])
        v = site_panels[profile][i%2]
        v[0] += benefit
        v[1] += moves
    invoices = {}
    for (cohort,a),m in sums.items():
        size = 32 if cohort=="primary" else 16
        inv = economics.bill(a,m,setups[a],size,512)
        dest = invoices.setdefault(a,Counter())
        dest.update(ticks=inv["total_ticks"],queries=m["target_queries"],releases=m["target_releases"])
    return site_panels,invoices


def projections(panels,price):
    return [8*(saving+(price-128)*installs) for saving,installs in panels]


def qualify(plan,old):
    values, historical = packet_margins(old)
    raw = (PREVIOUS/"report.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest()==plan["history"],"historical digest")
    n = len(raw)
    qualification = (8*((HERE/"receipts.py").stat().st_size+n) + 2*n
                     + 64*((n+72)//64) + 32*48 + 64*6)
    charge = (qualification+5)//6 + 8*(HERE/"controller.py").stat().st_size + 769+192
    require((charge,qualification)==(plan["gate_cost"],plan["provisioning"]),"underpriced gate")
    require(plan["prices"]==list(PRICES) and plan["price_only"]==[False,True] and len(plan["sites"])==6,"decision scope")
    records = []
    for i,profile in enumerate(d.PROFILES):
        panels = values[profile]
        other = values[d.PROFILES[(i+1)%6]]
        pin = plan["sites"][i]
        blob = b"".join(x.to_bytes(8,"big",signed=True) for v in panels for x in v)
        require(blob.hex()==pin["receipt"] and hashlib.sha256(blob).hexdigest()==pin["pin"],
                "receipt not earned by certified history")
        floor = 96295+charge
        choices = [min(projections(panels,p))>floor for p in PRICES]
        matched = [min(projections(other,p))>floor for p in PRICES]
        require((choices,matched)==(pin["choices"],pin["matched"]),"unearned admission")
        records.append({"profile":profile,"four_stream_panels":panels,"required_savings":floor,
                        "forecasts":[projections(panels,p) for p in PRICES],
                        "admit":choices,"matched":matched})
    return records, historical


def stream_invoice(stream,truth,adaptive,paths,lens,fees):
    tasks,blocks = stream["tasks"],stream["blocks"]
    require(len(tasks)==512 and len(blocks)==(32 if adaptive else 0),"incomplete deployment stream")
    actual = eager = proposal = 8
    debt = 0
    measurements = Counter()
    examples = []
    option = None
    previous_winner = None
    latched = False
    for t,(recorded,table,log) in enumerate(tasks):
        old_eager = eager
        if t%16 == 0:
            if t:
                history = truth[t-16:t]  # all of these tasks have already passed certification
                sums = [sum(lens[x][j] for x in history) for j in range(9)]
                winner = sums.index(min(sums))
                if sums[eager]>sums[winner]:
                    eager = winner
                if adaptive:
                    if option is not None:
                        group,g,old,new = option
                        examples.append((group,g,141+sum(fees[x][new]-fees[x][old] for x in history)))
                    group = int(previous_winner==winner)
                    previous_winner = winner
                    hist = [(g,v) for cat,g,v in examples if cat==group][-8:]
                    h = d.best_threshold(hist)
                    measurements["fit_work"] += (len({g for g,_ in hist})+1)*(1+len(hist))
                    g = sums[actual]-sums[winner]
                    proposal = winner if g>=h else actual
                    option = (group,g,actual,winner) if g else None
                    block = [h,g,actual,winner,group,proposal]
            else:
                block = [1,0,8,8,0,8]
            if adaptive:
                require(blocks[t//16]==block,"incorrect optional learning history")
            latched = False
        if adaptive:
            if proposal!=eager and debt+141*(actual!=old_eager)>141*(1+isqrt(t)):
                latched = True
            choice = eager if latched else proposal
        else:
            choice = eager
        require(recorded==choice,"invalid backend decision")
        x = truth[t]
        q,terms = c.certify([table,log],x,paths[c.policy_name(choice)][x])
        measurements.update(target_queries=q,target_terms=terms,target_releases=1,
                            installs=int(t==0 or actual!=choice))
        debt += fees[x][choice]-fees[x][eager] + 141*((choice!=actual)-(eager!=old_eager))
        actual = choice
    return measurements


def audit(directory):
    plan = json.loads((directory/"decisions.json").read_bytes())
    seed = (directory/"seed.txt").read_text().strip()
    require(len(bytes.fromhex(seed))==32,"bad target seed")
    old = d.public()
    design,pool,weights,paths,lengths,fees = old
    records,source = qualify(plan,old)
    dispatch = json.loads((directory/"dispatch.json").read_bytes())
    require(len(dispatch)==6,"missing site")
    setups = {a:economics.setup(a,design,paths,fees) for a in ("adaptive","eager")}
    require(setups["adaptive"]["extra_setup_ticks"]==96295,"optional setup price")
    host = (HERE/"worker.py").stat().st_size*8
    flat = (HERE/"price_only.py").stat().st_size*8 + 1+128
    summaries = [Counter(),Counter()]
    for i,site in enumerate(d.PROFILES):
        truths = []
        for group in range(4):
            child = hashlib.sha256(f"{seed}/{group}".encode()).hexdigest()
            truths.extend(d.allocation(child,site,j,pool,weights)[1] for j in range(8))
        bills, digests = {}, {}
        for a in ("eager","adaptive"):
            streams = read_gzip(directory/f"{site}-{a}.json.gz")
            require(len(streams)==32,"missing streams")
            digests[a] = hashlib.sha256(canonical(streams)).hexdigest()
            m = sum((stream_invoice(s,t,a=="adaptive",paths,lengths,fees)
                     for s,t in zip(streams,truths,strict=True)),Counter())
            bills[a] = economics.bill(a,m,setups[a],32,512)
        records[i]["backend_invoices_128"] = bills
        comparisons = []
        require(len(dispatch[i])==2,"missing tariff")
        for j,p in enumerate(PRICES):
            take = records[i]["admit"][j]
            backend = "adaptive" if take else "eager"
            run = dispatch[i][j]
            require(run["launch"]=={"purchased":take,"optional_loaded":take,"service_sheets":int(take)},
                    "optional machinery loaded without admission or missing after purchase")
            require(run["trace_sha256"]==digests[backend] and run["releases"]==16384,
                    "unverified gated releases")
            prices = {a:v["total_ticks"]+host+(p-128)*v["installs"] for a,v in bills.items()}
            matched = "adaptive" if records[i]["matched"][j] else "eager"
            totals = {**prices,"gate":prices[backend]+plan["gate_cost"],
                      "matched":prices[matched]+plan["gate_cost"],
                      "price_only":prices["adaptive" if p==8192 else "eager"]+flat,
                      "hindsight":min(prices.values())}
            worthwhile = prices["adaptive"] < prices["eager"]
            comparisons.append({"install_price":p,"total_ticks":totals,"realized_purchase_profitable":worthwhile,
                                "verdict":("correct" if take==worthwhile else "false_accept" if take else "missed_purchase"),
                                "pays_gate_too":prices["eager"]-prices["adaptive"]>plan["gate_cost"],
                                "gate_minus_eager":totals["gate"]-prices["eager"]})
            summaries[j].update(totals)
        records[i]["actual"] = comparisons
    two_cost = source["adaptive"]["ticks"]+source["eager"]["ticks"]
    return {"sites":records,"panels":[{"install_price":p,"totals":dict(s),
            "gate_minus_eager":s["gate"]-s["eager"],
            "gate_minus_bare_legacy_eager":s["gate"]-s["eager"]+6*host,"gate_minus_always":s["gate"]-s["adaptive"],
            "cold_totals":{k:v+6*setups["eager"]["cold_extra_work"] for k,v in s.items()},
            "gate_with_original_acquisition":s["gate"]+two_cost} for p,s in zip(PRICES,summaries)],
            "gate_ticks_per_site":plan["gate_cost"],"host_bits_per_site":host,"price_only_per_site":flat,
            "qualification_ticks_per_panel":plan["provisioning"],"history_two_backend_cost":two_cost,
            "history_all_six_cost":sum(v["ticks"] for v in source.values()),"historical_invoices":source,
            "fresh_tasks":98304,"independently_reconstructed_anchor_releases":196608,
            "physically_executed_gated_releases":196608,"new_source_queries":0,
            "independent_families":0,"experimental_model_calls":0,"paid_inference_calls":0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",nargs="?",type=Path,default=HERE/"evidence")
    directory = parser.parse_args().directory
    require(canonical(audit(directory))==(directory/"report.json").read_bytes(),"invoice or verdict mismatch")
    print("Verified earned receipts, pre-allocation choices, exact releases and priced abstentions.")


if __name__=="__main__":
    main()
