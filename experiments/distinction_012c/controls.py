"""Adversarial controls using only copies of sealed development records."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from . import study
from .cost import planning,service
from .planner import columns,search
from .verify import check_blocks,inspect_arm,verify_funds
from .wire import encode,read,require,save,source


def controls(folder):
    blocks=read(folder,"workloads.json")
    all_selections=read(folder,"selections.json")
    s=all_selections[0]
    rec=source()[0]
    pool=rec["discovery"]["proposals"]
    features=columns(pool)
    tr=s["arms"]["mutable"]
    funds=s["funds"]
    lookup={tuple(t["ids"]):t for t in tr["trials"]}
    log={}
    def reject(label,fn):
        try:
            fn()
        except ValueError as error:
            log[label]=str(error)
        else:
            raise ValueError("control accepted: "+label)
    def changed(label,fn):
        trial=deepcopy(tr)
        fn(trial)
        reject(label,lambda:inspect_arm("mutable",[[],[]],trial,pool,features,lambda ids:lookup[tuple(ids)],funds))
    changed("improved_only_relative_to_empty",lambda t:t.update(root=[[0],[]]))
    changed("unpaid_validation",lambda t:t.update(spent=t["spent"]-service(t["trials"][0])))
    changed("fabricated_validation_work",lambda t:t["trials"][0].update(work=0))
    changed("ineligible_winner",lambda t:t.update(winning_trial=999))
    changed("missing_attempt",lambda t:t["events"].pop())
    bad=dict(funds,learning=funds["learning"]+1)
    reject("extra_credit",lambda:verify_funds(bad,rec,blocks[0],s["base"]))
    bad_blocks=deepcopy(blocks)
    bad_blocks[1]["test"]["goals"][0]=bad_blocks[1]["val"]["goals"][0]
    reject("changed_next_generation",lambda:check_blocks(bad_blocks))
    with TemporaryDirectory() as temp:
        place=Path(temp)
        save(place,"workload-commitment.json",read(folder,"workload-commitment.json"))
        save(place,"workloads.json",bad_blocks)
        reject("changed_committed_bytes",lambda:study.workloads(place))
        save(place,"selection-seal.json",read(folder,"selection-seal.json"))
        save(place,"selections.json",[])
        reject("edited_after_selection",lambda:study.assess(place))
    calls=[]
    def root_only(ids):
        calls.append(ids)
        require(ids==[],"unpaid observation")
        return tr["trials"][0]
    quota=service(tr["trials"][0])+planning(pool,1)+funds["reservation"]-1
    denied=search("mutable",[[],[]],pool,features,quota,funds["reservation"],root_only)
    require(calls==[[]] and denied["stop"]=="validation_budget" and denied["remaining"]==funds["reservation"]-1,
            "escrow bypass")
    log["one_tick_short"]="root paid, candidate denied before either evaluator, unused escrow retained"
    # The selector receives a stream of current validation batches. Omit all reserved goals
    # and even their digests; retain only already-paid allocation draw counts for the invoice.
    def redacted(_):
        for b in blocks:
            yield dict(b,test={"draws":b["test"]["draws"]})
    with TemporaryDirectory() as temp,patch.object(study,"workloads",redacted):
        place=Path(temp)
        save(place,"workload-commitment.json",read(folder,"workload-commitment.json"))
        study.select(place)
        require((place/"selections.json").read_bytes()==(folder/"selections.json").read_bytes(),"reserved feedback")
    log["withheld_readings_removed"]="all 180 search sessions byte-identical with only current validation and public funding"
    return log
