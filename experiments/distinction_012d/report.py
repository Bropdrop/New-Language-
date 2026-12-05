"""Paired, right-censored discovery and acquisition accounts on the frozen roster."""
from collections import Counter
from .audit import ARMS,CAP
from .wire import EVID, read, save


def compare(folder):
    choices, scores = (read(folder,f) for f in ("selections.json","assessment.json"))
    memory = read(folder,"source.json")
    cohort = read(folder,"cohort.json")
    per_device, compound = [], []
    for d,(choices_d,scores_d) in enumerate(zip(choices,scores,strict=True)):
        row = {}
        for arm in ARMS:
            x,y = choices_d[arm],scores_d[arm]
            material, positive, jumps = [], [], []
            for idx,(t,s) in enumerate(zip(x["trials"],y["stream"],strict=True)):
                if s["positive"]:
                    positive.append(t["time"])
                if s["material"]:
                    material.append((t["time"],[a for a,b in t["added"]]))
                    delta = sorted(set(material[-1][1])-set(t["from_lhs"]))
                    if len(delta)>1:
                        jumps.append(idx)
                        compound.append(dict(device=d,arm=arm,trial=idx,origin=t["origin"],delta=delta,
                                             before=t["from_lhs"],proposal=t["receipt"]["rules"],
                                             time=t["time"],val_saving=x["root_val"]-t["receipt"]["work"],
                                             reserved_saving=s["gain"]))
            row[arm] = dict(first=material[0][0] if material else None,
                post_parent=material[0][0]-x["start"] if material else None,
                first_positive=positive[0] if positive else None,
                material_sets=[s for _,s in material],compound=len(jumps),purchases=len(x["trials"]),
                stop=x["stop"],start=x["start"],spent=x["spent"],unspent=x["unspent"],
                max_reserved_gain=max([0]+[s["gain"] for s in y["stream"]]),
                parent_work=y["parent"],selected_gain=y["parent"]-y["selected_work"])
        per_device.append(row)
    arms, paired = {}, {}
    for arm in ARMS:
        entries = [r[arm] for r in per_device]
        arms[arm] = dict(material_devices=sum(e["first"] is not None for e in entries),
            positive_devices=sum(e["first_positive"] is not None for e in entries),
            early_time_sum=sum(e["first"] or CAP for e in entries),
            post_parent_sum=sum((e["first"] or CAP)-e["start"] for e in entries),
            material_sets=sum(len(e["material_sets"]) for e in entries),
            direct_compound=sum(e["compound"] for e in entries),
            purchases=sum(e["purchases"] for e in entries),acquisition=sum(e["spent"] for e in entries),
            selected_gain=sum(e["selected_gain"] for e in entries),
            selected_losses=[i for i,e in enumerate(entries) if e["selected_gain"]<0],
            stops=dict(Counter(e["stop"] for e in entries)),
            no_material=[i for i,e in enumerate(entries) if e["first"] is None],
            invoice=dict(sum((Counter(d[arm]["bill"]) for d in choices),Counter())))
        if arm!="carry":
            counts=Counter(dict(faster=0,slower=0,both_found_tie=0,both_missed=0))
            extra,other=[],[]
            for i,row in enumerate(per_device):
                a,b=row["carry"],row[arm]
                ta,tb=a["first"],b["first"]
                if ta is None and tb is None:
                    counts["both_missed"]+=1
                elif ta==tb:
                    counts["both_found_tie"]+=1
                elif tb is None or (ta is not None and ta<tb):
                    counts["faster"]+=1
                else:
                    counts["slower"]+=1
                ka,kb=(set(map(tuple,e["material_sets"])) for e in (a,b))
                extra.append(len(ka-kb))
                other.append(len(kb-ka))
            paired[arm]=dict(times=dict(counts),only_carry_sets=extra,only_control_sets=other)
    return dict(devices=per_device,arms=arms,carry_vs=paired,material_compound_certificates=compound,
        duplicates_retained=sum(v.get("repeats",0) for c in cohort.values() for d in c for v in d.values() if isinstance(v,dict)),
        source_cost=memory["spent"],library=memory["library"],
        source_stops=[d["stop"] for d in memory["devices"]])


def claims(report):
    return dict(milestone="DISTINCTION-012D",scope="two development distributions, twelve paired target devices",
        source=8,targets=12,arms=6,budget=CAP,primary=report["carry_vs"]["reset"]["times"],
        source_cost=report["source_cost"],results={arm:{k:x[k] for k in
            ("material_devices","early_time_sum","direct_compound","acquisition","selected_gain")} for arm,x in report["arms"].items()},
        guarantee="Identical least words and exact bounded exclusions through six actions for every certified policy.",
        external_governance="NOT_RUN",independent_family_CEI="NOT_RUN",
        experimental_model_calls=0,paid_inference_calls=0)
