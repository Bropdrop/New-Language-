"""Frozen 007C invoice plus the explicit cost of adaptive threshold learning."""
from pathlib import Path
from experiments.distinction_007c import prices as old

LEARNERS = ("adaptive", "unguarded", "masked")


def setup(arm, design, paths, service):
    baseline = {"mixture":"never", "six":"governed"}.get(arm,"eager")
    fixed = old.startup(baseline, design, paths)
    fixed["extra_setup_ticks"] = 0
    if arm in LEARNERS:
        fixed["learner_bits"] = (Path(__file__).parent/"adaptive.py").stat().st_size * 8
        fixed["price_bits"] = len(service)*9*12
        terms_and_steps = 0
        for t, row in service.items():
            for j, price in enumerate(row):
                key = "mixture" if j == 8 else str(j)
                length = len(paths[key][t])
                terms_and_steps += price - 150*length + length + 1
        fixed["extra_preparation"] = terms_and_steps + 18*len(service)
        fixed["extra_setup_ticks"] = fixed["learner_bits"] + fixed["price_bits"] + fixed["extra_preparation"]
    return fixed


def bill(arm, meters, fixed, streams, horizon):
    key = "never" if arm == "mixture" else "eager"
    b = old.invoice(key,meters,fixed,streams,horizon)
    extra = 0
    if arm in LEARNERS:
        blocks = (horizon+15)//16
        b["bits"]["adaptive_code_and_prices"] = fixed["learner_bits"] + fixed["price_bits"]
        b["bits"]["adaptive_state_and_log"] = streams*(1024 + 10*blocks)
        b["work"]["adaptive_preparation"] = fixed["extra_preparation"]
        b["work"]["adaptive_online"] = streams*(16*horizon+16*(blocks-1)) + meters["fit_work"]
        extra = sum(b[g][k] for g in ("bits","work") for k in b[g] if k.startswith("adaptive_"))
        b["total_ticks"] += extra
        b["cold_total_ticks"] += extra
    b["incremental_learning_ticks"] = extra
    return b
