"""Registered endpoints, with devices as the paired units."""
from collections import Counter
from .allocation import read
from .verify import ARMS, GROUPS


def summarize(folder):
    training = read(folder,"training.json")
    choices = read(folder,"selections.json")
    rows = read(folder,"assessment.json")
    summary = {}
    for group in ("all", *GROUPS):
        selected = [r for r in rows if group=="all" or group==r["group"]]
        reports = {}
        for arm in ARMS:
            values = [r["scores"][arm] for r in selected]
            bills = Counter()
            stops = Counter()
            for row in choices:
                if group=="all" or row["group"]==group:
                    entry = row["arms"][arm]
                    bills.update(entry["service"])
                    bills.update(entry["outer"])
                    stops[entry["stop"]] += 1
            record = {k:sum(v[k] for v in values) for k in
                      ("acquisition","reserved","validation_gain","reserved_gain","captured")}
            if arm in ("learned","one","shuffled"):
                record["absolute_centihits"] = sum(v["absolute_centihits"] for v in values)
            record.update(total={h:sum(v["total"][h] for v in values) for h in ("1","16","256")},
                          bills=dict(bills),stops=dict(stops))
            reports[arm] = record
        fixed = reports["fixed"]
        for record in reports.values():
            record["validation_regret"] = fixed["validation_gain"] - record["validation_gain"]
        summary[group] = dict(devices=len(selected), suffixes=sum(len(r["rules"]) for r in selected),
                              available_mass=sum(r["maximum_mass"] for r in selected), arms=reports)
    results = summary["all"]["arms"]
    learned = results["learned"]
    comparisons = {}
    for arm in ("fixed","one","shuffled","parent"):
        other = results[arm]
        paired = Counter()
        for r in rows:
            delta = r["scores"]["learned"]["total"]["1"] - r["scores"][arm]["total"]["1"]
            paired["cheaper" if delta<0 else "more_expensive" if delta else "tie"] += 1
        def enough(key):
            floor = other[key]
            return 10*learned[key]>=9*floor if floor>0 else learned[key]>=floor
        comparisons[arm] = dict(lower_complete_cost=learned["total"]["1"]<other["total"]["1"],
            validation_quality=enough("validation_gain"),reserved_quality=enough("reserved_gain"),
            complete_difference=learned["total"]["1"]-other["total"]["1"],paired=dict(paired))
    def passes(name):
        c = comparisons[name]
        return c["lower_complete_cost"] and c["validation_quality"] and c["reserved_quality"]
    completed = all(r["stops"]=={"complete":24} for r in results.values())
    return dict(groups=summary, comparisons=comparisons, completed=completed,
                economical_approximation=completed and passes("fixed"),
                attributed_economic_improvement=completed and all(passes(n) for n in ("fixed","one","shuffled")),
                source_cost={k:v["cost"] for k,v in training["models"].items()})
