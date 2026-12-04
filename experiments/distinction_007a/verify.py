"""Rebuild and authenticate every decision before aggregating the development outcomes."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import sys

from experiments.distinction_006b.grid_verify import enumerate_fit
from experiments.distinction_006c.wire import ARMS, digest, read, require, save
from .audit import HERE, STRATEGIES, audit, dictionaries
from .evaluate import evaluate, members, trace


def grid_panel():
    paths,_ = enumerate_fit((),4)
    keys = []
    for values,p in paths.items():
        if len(p)==4 and all(any(values[i]!=values[i^(1<<j)] for i in range(16)) for j in range(4)):
            keys.append(sum(v<<i for i,v in enumerate(values)))
    archived = read(HERE.parent/"distinction_006b"/"evidence"/"grid.json")["tables"]
    require(sorted(keys)==archived and len(keys)==960,"development panel mismatch")
    return members(keys)


def compare(left,right):
    wins = (left & ~right).bit_count()
    losses = (right & ~left).bit_count()
    return dict(wins=wins,losses=losses,ties=960-wins-losses)


def verify(freeze):
    panel = grid_panel()
    previous = read(HERE.parent/"distinction_006c"/"evidence"/"development.json")["families"][0]
    cache = {}
    aggregated = {s:{a:{} for a in ARMS} for s in STRATEGIES}
    paired = {s:Counter() for s in STRATEGIES}
    matched = {s:Counter() for s in STRATEGIES}
    oracle = {s:Counter() for s in STRATEGIES}
    examples = {}
    checkpoints = []
    for i,committed in enumerate(freeze["checkpoints"]):
        libs = dictionaries(i)
        row = {}
        for name in ARMS:
            lib = libs[name]
            row[name] = {}
            for s in STRATEGIES:
                key = (lib,s)
                if key not in cache:
                    model = audit(lib,s)
                    fingerprint = digest(model)
                    require(fingerprint==committed[name][s],"policy freeze mismatch")
                    measured,correct = evaluate(model,panel)
                    cache[key] = fingerprint,measured,correct
                fingerprint,measured,correct = cache[key]
                require(fingerprint==committed[name][s],"checkpoint assignment mismatch")
                row[name][s] = measured
                for domain,stats in measured["cohorts"].items():
                    aggregated[s][name].setdefault(domain,Counter()).update(stats)
                aggregated[s][name].setdefault("planning",Counter()).update(measured["planning"])
                if s=="fixed":
                    old = previous["checkpoints"][i]["arms"][name]
                    for field,prior in (("exact","exact"),("repairs","certified_repairs"),("refuted","refuted"),
                                        ("no_fit","no_fit"),("archive_bits","lossless_bits"),("expanded_ops","expanded_ops")):
                        require(measured["cohorts"]["grid"][field]==old[prior],"006C historical replay mismatch")
        def hits(name,s):
            return cache[(libs[name],s)][2]
        pairs = {}
        for s in STRATEGIES:
            pairs[s] = dict(versus_fixed=compare(hits("learned",s),hits("learned","fixed")),
                            controls={c:compare(hits("learned",s),hits(c,s)) for c in ARMS[2:]})
            paired[s].update(pairs[s]["versus_fixed"])
            for stats in pairs[s]["controls"].values():
                matched[s].update(stats)
            best = min(ARMS[1:],key=lambda a:(-hits(a,s).bit_count(),row[a][s]["cohorts"]["grid"]["archive_bits"],ARMS.index(a)))
            pairs[s]["oracle_dictionary"] = best
            oracle[s].update(repairs=hits(best,s).bit_count(),selection_bits=3,
                             archive_bits=3+row[best][s]["cohorts"]["grid"]["archive_bits"],
                             alternatives_scored=5*960)
        if i==0:
            for label,mask in (("joint_only",hits("learned","joint")&~hits("learned","fixed")),
                               ("fixed_only",hits("learned","fixed")&~hits("learned","joint"))):
                if mask:
                    t = (mask&-mask).bit_length()-1
                    examples[label] = dict(checkpoint=i,table=t,
                        traces={s:trace(audit(libs["learned"],s),t) for s in ("fixed","joint")})
        checkpoints.append(dict(arms=row,paired=pairs))
    require(len(checkpoints)==8 and len(cache)==freeze["distinct_trees"],"freeze coverage")
    diff = paired["joint"]["wins"]-paired["joint"]["losses"]
    return dict(scope="public_development",checkpoints=checkpoints,aggregate=aggregated,
                paired_learned_versus_fixed=paired,paired_learned_versus_four_controls=matched,oracle=oracle,
                primary_difference=str(Fraction(diff,7680)),examples=examples,
                unique_planning={field:sum(r["planning"][field] for _,r,_ in cache.values())
                                 for field in ("nodes","leaves","candidate_queries_scored")},
                independent_families_evaluated=0,experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    save(Path(sys.argv[1]),verify(read(HERE/"evidence"/"freeze.json")))
