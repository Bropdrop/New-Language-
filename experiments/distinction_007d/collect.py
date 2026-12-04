"""Allocate fresh public-family workloads. Bind all decisions before the next task draw."""
import hashlib
import json
from pathlib import Path
from experiments.distinction_007b import experiment as base
from experiments.distinction_007b.world import catalogue, restricted_session
from experiments.distinction_007c.collect import context as legacy_context, DESIGN
from experiments.distinction_007c.governor import Governor, compile_prices
from .adaptive import Adaptive, service_sheet

HERE = Path(__file__).resolve().parent
PROFILES = ("stable", "single", "returning", "volatile", "flicker", "mixed")
ARMS = ("adaptive", "unguarded", "masked", "eager", "six", "mixture")


def regime(profile, start, t):
    if profile == "flicker":
        return start ^ (4 if (t//8) % 2 else 0)
    if profile == "mixed":
        opposite = t >= 353 or (t >= 177 and ((t-177)//8) % 2 == 0)
        return start ^ (4 if opposite else 0)
    return legacy_context(profile,start,t)


def resources():
    programs = catalogue()
    policies = json.loads(DESIGN.read_bytes())["policies"]
    trees = [policies[k]["tree"] for k in (*map(str,range(8)), "mixture")]
    return programs, trees, compile_prices(programs, trees), service_sheet(programs, trees)


def collect(seed):
    if len(bytes.fromhex(seed)) != 32:
        raise ValueError("invalid seed")
    programs, trees, lengths, fees = resources()
    _, _, pool, weights = base.public()
    streams = []
    for profile in PROFILES:
        starts = base.order(hashlib.sha256(f"{seed}/{profile}".encode()).hexdigest())
        for i, start in enumerate(starts):
            policies = [Adaptive(lengths, fees, arm) for arm in ARMS[:3]]
            policies.extend((Governor(lengths,hurdle=1), Governor(lengths,hurdle=6)))
            blocks, tasks = [], []
            for t in range(512):
                choices = [p.choose() for p in policies] + [8]
                if t % 16 == 0:
                    blocks.append([p.block.copy() for p in policies[:3]])
                z = regime(profile,start,t)
                stream = base.Stream(seed,f"{profile}/{i}/t/{t}")
                table, = base.draws(pool,weights[z],1,stream)
                entries = []
                for j,key in enumerate(choices):
                    trace, release = restricted_session(programs[table],trees[key])
                    if release.get("status") != "exact_given_monotonicity":
                        raise ValueError("incomplete release")
                    if j < len(policies):
                        policies[j].finish(release)
                    entries.append([key,release["table"],[2*q+y for q,y in trace]])
                tasks.append(entries)
            streams.append({"profile":profile,"i":i,"initial":start,"blocks":blocks,"tasks":tasks})
    return {"seed":seed,"arms":list(ARMS),"streams":streams}
