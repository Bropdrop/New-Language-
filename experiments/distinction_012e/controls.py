"""Falsify the measurements, payer, authority, workload identity and evaluation boundary."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from . import run
from .verify import check_device, fresh, relearn
from .allocation import digest, enc, need, read


def controls(folder, store):
    devices = run.roster(folder)
    training = read(folder,"training.json")
    choices = read(folder,"selections.json")
    scores = read(folder,"assessment.json")
    results = {}
    def reject(label, action):
        try:
            action()
        except ValueError as exc:
            results[label] = str(exc)
        else:
            raise AssertionError("accepted corruption: "+label)

    i = next(i for i,r in enumerate(choices) if r["arms"]["learned"]["certificate"])
    good = choices[i]
    group = good["group"]
    rec = devices[group][good["id"]]
    def mutated(label, change):
        row, scored = deepcopy(good), deepcopy(scores[i])
        change(row["arms"]["learned"],scored["scores"]["learned"])
        reject(label,lambda:check_device(rec,group,i,row,scored,training["models"]))
    mutated("omitted_source_charge",lambda a,s:a["outer"].update(source_share=0))
    mutated("free_full_validation",lambda a,s:a["service"].update(certificates=0))
    mutated("fabricated_probe",lambda a,s:a["probe"].__setitem__(0,a["probe"][0]+1))
    mutated("altered_forecast",lambda a,s:a["forecast"].pop())
    mutated("uncertified_solver",lambda a,s:a["certificate"].update(table="0"*64))
    mutated("privileged_target_gain",lambda a,s:s.update(reserved_gain=s["reserved_gain"]+1))
    changed = deepcopy(devices)
    prior = changed["source"][0]["rows"]
    changed["ordinary"][0]["rows"] = [[5-row[5-s] for s in range(6)] for row in prior[::-1]]
    reject("renamed_source_device",lambda:fresh(changed))
    rotated = relearn(training["panels"],True)
    reject("sham_substitution",lambda:need(rotated==training["models"]["learned"]["model"],"different fitted prior"))

    # Mask all actual reserved goals. Keep their already-billed fixed-width storage and draw counts.
    masked = deepcopy(devices)
    for group in run.GROUPS:
        for device in masked[group]:
            device["test"]["goals"] = [[0]*6 for _ in device["test"]["goals"]]
    with TemporaryDirectory() as path:
        tmp = Path(path)
        for n in ("model-seal.json","allocation.json","training.json"):
            (tmp/n).write_bytes((folder/n).read_bytes())
        with patch.object(run,"roster",return_value=masked):
            run.select(tmp,store)
        need((tmp/"selections.json").read_bytes()==(folder/"selections.json").read_bytes(),"reserved selection leak")
    results["masked_all_reserved_goals"] = "120 byte-identical decisions"
    correction = read(run.HERE,"scoring_correction.json")
    need(correction["selections_sha256"]==digest(enc(choices)),"reselected after scoring error")
    reject("registered_parent_scoring_failure",lambda:run.assess(folder,store))
    return results
