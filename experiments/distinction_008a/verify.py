"""Independent pre-allocation certificate, chronological release and invoice checker."""
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from math import isqrt
from pathlib import Path
from experiments.distinction_007b import audit as sampler
from experiments.distinction_007c import verify as c
from experiments.distinction_007d import audit as d, economics
from experiments.distinction_007e import verify as historical

HERE = Path(__file__).resolve().parent
HISTORY = HERE.parent / "distinction_007e/evidence"
PRICES = (128,8192)
QUOTES = (1,161803,48504194)
require = d.require
encode = historical.canonical
read_gzip = historical.read_gzip


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def load(directory, filename):
    return json.loads((directory / filename).read_bytes())


def interval(n,h,p,locked):
    revisions = len(range(16,h,16))
    later = len(range(32,h,16))
    remaining = len(range(32,h))
    overhead = 96295 + n*(1024 + 10*(1+revisions) + 16*h + 17*revisions)
    if locked or not remaining:
        upper = lower = -overhead
        gross = 0
    else:
        spread = 16*156-150
        gross = n*(remaining*spread+later*(p+13))
        root = isqrt(h)
        max_loss = min(remaining*spread+2*later*(p+13),
                       spread+282+141*(root+int(root*root<h))+2*later*(p-128))
        upper = gross-overhead
        lower = -overhead-n*(max_loss+80*revisions)
    return dict(low=lower,high=upper,gross_ceiling=gross,minimum_extra_cost=overhead)


def classify(interval, fallback, fee):
    low,high = interval["low"],interval["high"]
    choice = fallback and high>0
    regret = max(0,-low if choice else high)
    return {"adaptive":choice,"backend_verdict":("open" if high>0 else "weak" if high==0 else "no_buy"),
            "information_ceiling":regret,"information_verdict":("open" if regret>fee else "tie" if regret==fee else "no_pay")}


def check_public(directory, public):
    design,pool,weights,paths,lengths,fees = public
    classes = defaultdict(list)
    for table in pool:
        row = lengths[table]
        minimum = tuple(i for i,x in enumerate(row) if all(x<=y for y in row))
        classes[minimum].append([table,row])
    best = min(classes,key=lambda key:(-len(classes[key]),key))
    permit = {"rows":classes[best],"minimum":list(best),"candidates":len(pool),
              "path_steps":sum(sum(lengths[t]) for t in pool)}
    require(load(directory,"permit.json")==permit,"invalid common-minimum permit")
    require(all(1<=x<=16 for v in lengths.values() for x in v),"query depth assumptions")
    require(all(150*q<=v<=156*q for t,row in fees.items() for q,v in zip(lengths[t],row,strict=True)),
            "out-of-contract conjunction tariff")
    grid = read_gzip(directory/"grid.json.gz")
    index = 0
    counts,limits,info = Counter(),{},Counter()
    for locked in (False,True):
        for n in (1,8,32):
            for h in range(1,513):
                for p in PRICES:
                    cert = interval(n,h,p,locked)
                    actions = [classify(cert,p==8192,k) for k in QUOTES]
                    a = actions[0]
                    labels = [x["information_verdict"] for x in actions]
                    require(grid[index]==[locked,n,h,p,cert,a["backend_verdict"],a["adaptive"],
                                          a["information_ceiling"],labels],"false grid value")
                    group = "locked" if locked else "general"
                    counts[f"{group}/{a['backend_verdict']}"] += 1
                    if not locked and cert["high"]<0:
                        key = f"{n}/{p}"
                        require(limits.get(key,0)+1==h,"noncontiguous veto")
                        limits[key] = h
                    for k,v in zip(QUOTES,labels):
                        info[f"{k}/{v}"] += 1
                    if 0 < a["information_ceiling"] < QUOTES[1]:
                        info["positive_below_service_quote"] += 1
                    index += 1
    require(index==len(grid),"grid coverage")
    sites = [(p,32,512,False) for p in d.PROFILES]
    sites.extend(("stable",n,h,False) for n,h in ((1,16),(1,32),(1,48),(1,64),(1,96),(8,64),(32,128)))
    sites.extend(("stable",n,h,True) for n,h in ((1,32),(1,96),(32,512)))
    plan = load(directory,"plan.json")
    source, costs = historical.qualify(load(HISTORY,"decisions.json"),public)
    require(len(plan)==len(sites),"deployment scope")
    for i,((profile,n,h,locked),row) in enumerate(zip(sites,plan,strict=True)):
        expected = []
        for j,p in enumerate(PRICES):
            cert = interval(n,h,p,locked)
            a = classify(cert,p==8192,QUOTES[1])
            buy = i<6 and a["information_ceiling"]>QUOTES[1]
            expected.append(dict(price=p,certificate=cert,decision=a,study=buy,
                                 researched=source[i]["admit"][j] if buy else a["adaptive"]))
        require(row==dict(profile=profile,n=n,h=h,locked=locked,options=expected),"invalid pre-allocation choice")
    return permit,plan,{"contracts":index,"backend":counts,"general_veto_through":limits,
                        "information":info,"public_measured_max_spread":max(max(v)-min(v) for v in fees.values())},costs


def truths(seed,i,site,pool,weights):
    for j in range(site["n"]):
        key = hashlib.sha256(f"{seed}/{i}/{j//8}".encode()).hexdigest()
        profile = site["profile"]
        salt = hashlib.sha256(f"{key}/{profile}".encode()).hexdigest()
        start = sampler.regimes(salt)[j%8]
        yield [sampler.sample(pool,weights[z],key,f"{profile}/{j%8}/t/{t}",1)[0]
               for t,z in enumerate(d.workload(profile,start)[:site["h"]])]


# 007E independent chronology, generalized to a certified prefix of any allowed length.
def stream_invoice(stream,truth,adaptive,paths,lens,fees):
    tasks,blocks = stream["tasks"],stream["blocks"]
    require(len(tasks)==len(truth) and len(blocks)==((len(truth)+15)//16 if adaptive else 0),"incomplete deployment stream")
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
    public = d.public()
    design,pool,weights,paths,lengths,fees = public
    permit,plan,grid,source = check_public(directory,public)
    support = [r[0] for r in permit["rows"]]
    seed = (directory/"seed.txt").read_text().strip()
    require(len(bytes.fromhex(seed))==32,"invalid deployment seed")
    dispatch = load(directory,"dispatch.json")
    require(len(dispatch)==len(plan),"missing dispatch")
    fixed = {a:economics.setup(a,design,paths,fees) for a in ("eager","adaptive")}
    require(fixed["adaptive"]["extra_setup_ticks"]==96295,"mandatory cost floor")
    host = 8*(HERE/"worker.py").stat().st_size
    price = 8*(HISTORY.parent/"price_only.py").stat().st_size + 129
    proof = 8*(HERE/"bounds.py").stat().st_size + 1024
    db = d.DESIGN.stat().st_size
    qualification = {"compiler_bits":8*(HERE/"permit.py").stat().st_size,"design_bits":8*db,
                     "permit_bits":8*len(encode(permit)),"read_parse":2*db,"tree_steps":permit["path_steps"],
                     "writes":9*len(pool),"comparisons":18*len(pool)}
    require(price==905,"price-only costs")
    panels = [Counter(),Counter()]
    sites = []
    counts = Counter()
    for i,site in enumerate(plan):
        n,h = site["n"],site["h"]
        rules = list(truths(seed,i,site,support if site["locked"] else pool,weights))
        counts["distinct_task_assignments"] += n*h
        digests,bills = {},{}
        for a in ("eager","adaptive"):
            data = read_gzip(directory/f"site-{i:02}-{a}.json.gz")
            require(len(data)==n,"lost stream")
            meters = sum((stream_invoice(stream,targets,a=="adaptive",paths,lengths,fees)
                          for stream,targets in zip(data,rules,strict=True)),Counter())
            bills[a] = economics.bill(a,meters,fixed[a],n,h)
            digests[a] = digest(data)
            counts["independently_replayed_anchor_releases"] += n*h
            counts["independently_replayed_anchor_queries"] += meters["target_queries"]
        comparisons = []
        permit_fee = sum(qualification.values())+n*h if site["locked"] else 0
        require(len(dispatch[i])==2,"missing paired price")
        for j,option in enumerate(site["options"]):
            p,cert,a = option["price"],option["certificate"],option["decision"]
            costs = {name:b["total_ticks"]+host+(p-128)*b["installs"] for name,b in bills.items()}
            delta = costs["eager"]-costs["adaptive"]
            require(cert["low"]<=delta<=cert["high"],"certified interval violated")
            buyer = option["study"]
            selected = {"price":p==8192,"proof":a["adaptive"]}
            if i<6:
                selected["investigate"] = option["researched"]
            logs = dispatch[i][j]
            require(logs.keys()==selected.keys(),"deployment arms")
            possible = costs["adaptive" if a["adaptive"] else "eager"]-min(costs.values())
            require(possible<=a["information_ceiling"],"realizable information above ceiling")
            for name,take in selected.items():
                study = name=="investigate" and buyer
                chosen = "adaptive" if take else "eager"
                require(logs[name]=={"digest":digests[chosen],"releases":n*h,"launch":{
                    "adaptive":take,"optional_loaded":take,"study":study,"monitor_loaded":study}},
                    "early purchase, misreported release or different transcript")
                costs[name] = costs[chosen]+price+((proof+permit_fee) if name!="price" else 0)+(161803 if study else 0)
                counts[f"{name}_releases"] += n*h
                counts[f"{name}_queries"] += bills[chosen]["queries"]
            if i<6:
                panels[j].update(costs)
            comparisons.append({"price":p,"D":delta,"verdict":a["backend_verdict"],
                                "backend_upper":cert["high"],"information_upper":a["information_ceiling"],
                                "perfect_signal_realized_gross":possible,"proof_minus_price":costs["proof"]-costs["price"],
                                "investigation_minus_proof":costs["investigate"]-costs["proof"] if i<6 else None,
                                "receipt_bought":buyer,"total":costs})
        sites.append({"id":i,"profile":site["profile"],"streams":n,"horizon":h,"locked":site["locked"],
                      "different_deployed_rules":len({x for s in rules for x in s}),"backend_invoices_128":bills,
                      "permit_charge":permit_fee,"tariffs":comparisons})
    historical_cost = sum(source[a]["ticks"] for a in ("eager","adaptive"))
    require(historical_cost==QUOTES[2],"history acquisition underbilled")
    totals = []
    for j,prices in enumerate(panels):
        buys = sum(int(site["tariffs"][j]["receipt_bought"]) for site in sites[:6])
        totals.append({"price":PRICES[j],"total":prices,"proof_minus_price":prices["proof"]-prices["price"],
                       "investigation_minus_price":prices["investigate"]-prices["price"],
                       "cold_total":{k:v+6*fixed["eager"]["cold_extra_work"] for k,v in prices.items()},
                       "actual_receipt_purchases":buys,
                       "greenfield_investigation":prices["investigate"]+(historical_cost if buys else 0)})
    return {"grid":grid,"sites":sites,"primary":totals,"counts":counts,"tariffs":{
        "host_bits":host,"price_only_ticks":price,"proof_increment":proof,"permit_qualification":qualification,
        "permit_lookup_per_task":1,"cold_tree_work_per_site":fixed["eager"]["cold_extra_work"],
        "receipt_fee":161803,"original_two_anchor_acquisition":historical_cost,
        "historical_anchor_queries":sum(source[a]["queries"] for a in ("eager","adaptive")),
        "complete_historical_study":sum(s["ticks"] for s in source.values())},
        "new_decision_source_queries":0,"experimental_model_calls":0,"paid_inference_calls":0,
        "independently_withheld_families":0}


if __name__=="__main__":
    directory = HERE/"evidence"
    require(encode(audit(directory))==(directory/"report.json").read_bytes(),"unearned deployment result")
    print("Verified pathwise contracts, release histories, dispositions and invoices.")
