"""Frozen accounting convention, independent of the collector and the decision policy."""
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "distinction_007b"
BANKS = {"never": [8], "oracle": list(range(8))}
SOURCE = {"always", "matched", "refresh"}
FEEDBACK = {"governed", "eager", "relabelled"}


def startup(arm, design, paths):
    source = arm in SOURCE
    online = arm in FEEDBACK
    keys = BANKS.get(arm, list(range(8)) + [9 if source else 8])
    key_names = [str(k) if k < 8 else ("mixture" if k == 8 else "minimax") for k in keys]
    trees = 1003 * len(keys)
    classes = len(paths["minimax"])
    common = sum((OLD / f).stat().st_size for f in ("learner.py", "world.py")) * 8
    code = (HERE / "governor.py").stat().st_size * 8 if online else 0
    side_data = 0
    preparation = 0
    if online:
        side_data = classes * (16 + 9*4)
        preparation = sum(len(p) + 1 for name in key_names for p in paths[name].values())
    if source:
        side_data = len(design["source"]) * (16 + 8*17) + 8*32
        preparation = 8 * len(design["source"])
    cold_work = sum(sum(design["policies"][k]["work"][field]
                        for field in ("candidate_inputs", "informative_splits")) for k in key_names)
    return {"bank_bits": trees, "side_data_bits": side_data, "common_code_bits": common,
            "online_code_bits": code, "preparation_work": preparation, "cold_extra_work": cold_work}


def invoice(arm, m, fixed, streams, horizon):
    q = m["source_queries"] + m["target_queries"]
    source_batches = m["source_releases"] // 16
    installs = m["installs"]
    bits = {"shipped": sum(fixed[k] for k in ("bank_bits","side_data_bits","common_code_bits","online_code_bits")),
            "observations": 5*q, "releases": 16*(m["source_releases"] + m["target_releases"]),
            "working_memory": streams * (89 if arm in FEEDBACK else 4),
            "source_choices": 3*source_batches, "install_log": 13*installs}
    work = {"branch": q, "closure": 16*q,
            "broker": m["target_terms"] + m["source_terms"],
            "source_selection": 135*source_batches,
            "online_monitoring": (10*horizon + 8*((horizon-1)//16))*streams if arm in FEEDBACK else 0,
            "preparation": fixed["preparation_work"]}
    total = 128*q + 128*installs + sum(bits.values()) + sum(work.values())
    return {"meters": dict(m), "queries": q, "installs": installs, "bits": bits, "work": work,
            "total_ticks": total, "cold_total_ticks": total + fixed["cold_extra_work"]}


def sensitivity(bills):
    rows = []
    for observation in (0,32,128,512):
        for installation in (0,128,1024):
            costs = {a: b["total_ticks"] + (observation-128)*b["queries"]
                     + (installation-128)*b["installs"] for a,b in bills.items()}
            rows.append({"query_price":observation, "install_price":installation, "totals":costs})
    return rows
