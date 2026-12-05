"""Separate source acquisition, target proposals and reserved evaluation."""
import argparse
from pathlib import Path

from benchmarks.validation_optimizer import fixed_validation_optimizer
from ..distinction_012d.experiment import lookup
from ..distinction_012d.market import Denied, Services, TARGET_CAP, Wallet, prepare
from ..distinction_012d.wire import ROOT, digest, enc, need, read, save
from .allocation import EVID, HERE
from .instrument import profile, raw_counts
from .meter import deployment_extras, fitting_fee, source_extras

ARMS = ("fixed", "learned", "one", "shuffled", "parent")
GROUPS = ("ordinary", "reset", "product")


def roster(folder):
    obj = read(folder, "roster.json")
    need(digest(enc(obj)) == read(folder, "allocation.json")["sha256"], "workload commitment")
    return obj


def seal(folder, names):
    return {n: digest((folder/n).read_bytes()) for n in names}


def learn(folder, store):
    from .learner import fit
    sources = roster(folder)["source"]
    acquisitions, panels = [], []
    for rec in sources:
        svc = Services(rec["rows"], store)
        p = prepare(rec, svc, TARGET_CAP)
        wallet = Wallet(TARGET_CAP, p["common_bill"])
        _, rules = svc.indexed(wallet, 4)
        goals = rec["val"]["goals"]
        one = profile(svc, store, p["empty"], wallet, rules, [goals[rec["id"]%4]], "one_profile")
        full = profile(svc, store, p["empty"], wallet, rules, goals, "full_profile")
        panels.append(dict(rules=rules, probe=one, labels=full))
        bill = dict(wallet.bill, **source_extras(rec, rules))
        bill["source_receipt_io"] = 2*len(enc(p))
        acquisitions.append(dict(parent=p, bill=bill))
    models = {}
    for arm in ("learned", "shuffled"):
        model = fit(panels, arm == "shuffled")
        fee = fitting_fee(panels, model, arm == "shuffled")
        source_cost = sum(sum(a["bill"].values()) for a in acquisitions) + sum(fee.values())
        models[arm] = dict(model=model, fitting=fee, cost=source_cost)
    save(folder, "training.json", dict(panels=panels, acquisitions=acquisitions, models=models))
    save(folder, "model-seal.json", dict(design=digest((HERE/"DESIGN.sha256").read_bytes()),
                                          **seal(folder, ["allocation.json", "training.json"])))


def proposed(arm, rules, probe, model=None):
    """Pure prediction interface. The device, other goals and authority are inaccessible as inputs."""
    if arm == "one":
        estimate = [400*n for n in probe]
    else:
        from .learner import estimate as predict
        estimate = predict(rules, probe, model)
    order = sorted(zip(estimate, rules, strict=True), key=lambda x: (-x[0], x[1]))
    positive = [pair for score, pair in order if score > 0]
    return estimate, sorted(positive[:6])


def alternative(arm, p, svc, store, goals, slot, model):
    wallet = Wallet(TARGET_CAP, p["common_bill"])
    base = lookup(store, p["root"], goals)
    rules, probe, forecast, offer = [], [], [], []
    cert, winner, selected = None, [], base
    stop = "complete"
    try:
        if arm != "parent":
            _, rules = svc.indexed(wallet, 4)
            probe = profile(svc, store, p["empty"], wallet, rules, [goals[slot]], "one_profile")
            forecast, offer = proposed(arm, rules, probe, model)
            wallet.reserve(256, "proposal")
            if offer:
                cert = svc.certified(wallet, p["root"]["rules"]+offer, goals, p["empty"])
                if cert["work"] < base:
                    winner, selected = offer, cert["work"]
    except Denied as err:
        stop = str(err)
    return dict(probe=probe, forecast=forecast, offer=offer, certificate=cert,
                winner=winner, val_work=selected, stop=stop, service=dict(wallet.bill)), len(rules)


def select(folder, store):
    freeze = read(folder, "model-seal.json")
    need(freeze == dict(design=digest((HERE/"DESIGN.sha256").read_bytes()),
                         **seal(folder, ["allocation.json","training.json"])), "model freeze")
    models = read(folder, "training.json")["models"]
    cohort = roster(folder)
    results = []
    for group in GROUPS:
        for rec in cohort[group]:
            p, fixed = fixed_validation_optimizer(rec, store)
            svc = Services(rec["rows"], store)
            slot = rec["id"]%4
            goals = rec["val"]["goals"]
            arms = {}
            for arm in ARMS:
                training = models.get(arm, {})
                model = training.get("model")
                if arm == "fixed":
                    trial = next(iter(fixed["trials"]), None)
                    refused = [e[2] for e in fixed["events"] if e[1]=="unfunded_certificate"]
                    entry = dict(probe=None, forecast=None,
                                 offer=trial["added"] if trial else next(iter(refused), []),
                                 certificate=trial["receipt"] if trial else None, winner=fixed["winner"],
                                 val_work=fixed["val_work"], stop=fixed["stop"], service=fixed["bill"])
                    n = 0  # v1 already charges for ranking all indexed rules
                else:
                    entry, n = alternative(arm, p, svc, store, goals, slot, model)
                extras = deployment_extras(rec, arm, n, model)
                extras["decision_io"] = 2*len(enc(entry))
                total_source = training.get("cost", 0)
                q, r = divmod(total_source, 24)
                extras["source_share"] = q + int(len(results)<r)
                entry["outer"] = extras
                arms[arm] = entry
            results.append(dict(group=group, id=rec["id"], slot=slot, parent=p, arms=arms))
    save(folder, "selections.json", results)
    save(folder, "selection-seal.json", seal(folder, ["model-seal.json","selections.json"]))


def assess(folder, store):
    need(read(folder,"selection-seal.json")==seal(folder, ["model-seal.json","selections.json"]),
         "unfrozen target decisions")
    cohort = roster(folder)
    results = []
    for row in read(folder,"selections.json"):
        rec = cohort[row["group"]][row["id"]]
        svc = Services(rec["rows"], store)
        from ..distinction_012d.kernel import index
        _, rules = index(rec["rows"],4)
        gold = raw_counts(svc.least, rec["val"]["goals"])
        truth = [gold[a] for a,b in rules]
        p = row["parent"]["root"]
        goals = rec["test"]["goals"]
        parent = lookup(store, p, goals)
        val_parent = lookup(store, p, rec["val"]["goals"])
        scores = {}
        for arm, entry in row["arms"].items():
            receipt = entry["certificate"] if entry["winner"] else p
            work = lookup(store, receipt, goals)
            acquisition = sum(entry["service"].values())+sum(entry["outer"].values())
            errors = None if entry["forecast"] is None else sum(
                abs(x-100*y) for x,y in zip(entry["forecast"],truth,strict=True))
            scores[arm] = dict(acquisition=acquisition, reserved=work,
                               validation_gain=val_parent-entry["val_work"], reserved_gain=parent-work,
                               captured=sum(gold[a] for a,b in entry["offer"]), absolute_centihits=errors,
                               total={str(h):acquisition+h*work for h in (1,16,256)})
        results.append(dict(group=row["group"], id=row["id"], rules=rules, truth=truth,
                            maximum_mass=sum(sorted(truth, reverse=True)[:6]), scores=scores))
    save(folder,"assessment.json",results)


def check_design():
    for line in (HERE/"DESIGN.sha256").read_text().splitlines():
        expected, path = line.split("  ",1)
        need(digest((ROOT/path).read_bytes())==expected,"design mismatch "+path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("learn","select","assess"))
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    check_design()
    args.cache.mkdir(exist_ok=True)
    try:
        {"learn":learn,"select":select,"assess":assess}[args.phase](EVID,args.cache)
    except Denied as exc:
        save(EVID, "failed-phase.json", dict(phase=args.phase, reason=str(exc)))
        raise
