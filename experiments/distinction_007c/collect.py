"""Offline allocation and deployment. Only the broker/scorer knows the drift schedule."""
import gzip
import hashlib
import json
from pathlib import Path
from experiments.distinction_007b import experiment as base
from experiments.distinction_007b.learner import infer_context
from experiments.distinction_007b.world import catalogue, restricted_session
from .governor import Governor, compile_prices

HERE = Path(__file__).resolve().parent
DESIGN = base.HERE / "evidence/design.json"
PROFILES = ("stable", "single", "returning", "volatile")
ARMS = ("never", "always", "matched", "refresh", "governed", "eager", "relabelled", "oracle")
ONLINE = ("governed", "eager", "relabelled")


def context(profile, initial, t):
    if profile == "single":
        flip = t >= 177
    elif profile == "returning":
        flip = 177 <= t < 353
    elif profile == "volatile":
        flip = (t // 47) % 2
    else:
        flip = False
    return initial ^ (4 if flip else 0)


def wire(session):
    transcript, release = session
    if release["status"] != "exact_given_monotonicity":
        raise ValueError("unresolved session")
    return [release["table"], [2*q + y for q, y in transcript]]


def collect(seed):
    if len(bytes.fromhex(seed)) != 32:
        raise ValueError("invalid seed")
    programs = catalogue()
    _, source, target, weights = base.public()
    public_policies = base.read(DESIGN)["policies"]
    trees = [public_policies[k]["tree"] for k in [*map(str, range(8)), "mixture", "minimax"]]
    prices = compile_prices(programs, trees[:9])
    totals = [sum(w[t] for t in source) for w in weights]
    streams = []
    for profile in PROFILES:
        order_seed = hashlib.sha256(f"{seed}/{profile}".encode()).hexdigest()
        starts = base.order(order_seed)
        batches = []
        for i, start in enumerate(starts):
            purchases = []
            for t in range(0, 512, 128):
                z = context(profile, start, t)
                rng = base.Stream(seed, f"{profile}/{i}/s/{t}")
                sample = base.draws(source, weights[z], 16, rng)
                sessions = [wire(restricted_session(programs[r], trees[9])) for r in sample]
                memory = infer_context([s[0] for s in sessions], weights, totals)
                purchases.append({"sessions": sessions, "memory": memory})
            batches.append(purchases)
        for i, start in enumerate(starts):
            learners = {a: Governor(prices, hurdle=1 if a == "eager" else 6,
                                    relabel=a == "relabelled") for a in ONLINE}
            steps = []
            for t in range(512):
                z = context(profile, start, t)
                # Bind every action before opening this target. Only the oracle receives z.
                decisions = {"never": 8, "always": batches[i][0]["memory"],
                             "matched": batches[(i+1)%8][0]["memory"],
                             "refresh": batches[i][t//128]["memory"], "oracle": z}
                for arm, learner in learners.items():
                    decisions[arm] = learner.choose()
                rng = base.Stream(seed, f"{profile}/{i}/t/{t}")
                target_rule, = base.draws(target, weights[z], 1, rng)
                entries = []
                for arm in ARMS:
                    key = decisions[arm]
                    session = restricted_session(programs[target_rule], trees[key])
                    table, trace = wire(session)
                    if arm in learners:
                        learners[arm].finish(session[1])
                    entries.append([key, table, trace])
                steps.append(entries)
            streams.append({"profile": profile, "stream": i, "initial": start,
                            "batches": batches[i], "tasks": steps})
    return {"seed": seed, "arms": ARMS, "streams": streams}


def archived(data):
    # Fix the gzip timestamp and OS byte for portable deterministic archives.
    import io
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0, filename="") as out:
        out.write((json.dumps(data, separators=(",",":")) + "\n").encode())
    return buffer.getvalue()
