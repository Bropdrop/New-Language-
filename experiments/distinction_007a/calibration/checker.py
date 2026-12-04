"""Independent semantics, split, selectors and held-out economic outcomes."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys

from experiments.distinction_006b.grid_verify import enumerate_fit,mock_library
from experiments.distinction_006c.custody import orbit
from experiments.distinction_006c.wire import digest,read,require,save
from ..audit import HERE,audit,dictionaries
from ..evaluate import ALL,evaluate,factors,members
from ..verify import grid_panel

NAMES = ["learned"]+[f"control{i}" for i in range(8)]


def check_allocation(data):
    seed = bytes.fromhex(data["seed"])
    require(len(seed)==32,"bad seed")
    covered = grid_panel()
    old = [t for t in range(65536) if covered & (1<<t)]
    extra = sorted(set(range(65536))-set(old),key=lambda t:(sha256(b"VCE-007A-deployment/"+str(t).encode()).hexdigest(),t))[:64]
    disallowed = set(map(orbit,old+extra))
    bins = {}
    for truth,path in enumerate_fit((),5)[0].items():
        if len(path)==5 and all(any(truth[i]!=truth[i^(1<<j)] for i in range(16)) for j in range(4)):
            t = int("".join(map(str,truth[::-1])),2)
            canon = orbit(t)
            if canon not in disallowed:
                bins.setdefault(canon,set()).add(t)
    keys = sorted(bins,key=lambda k:(sha256(seed+str(k).encode("ascii")).hexdigest(),k))
    require(data["groups"]==len(keys),"incorrect group count")
    if len(keys)<4:
        require(data["status"]=="insufficient_groups","false allocation")
        return
    a = sorted(set.union(*(bins[k] for k in keys[:len(keys)//2])))
    b = sorted(set.union(*(bins[k] for k in keys[len(keys)//2:])))
    require(data["status"]=="allocated" and data["calibration"]==a and data["test"]==b,"leaked or substituted group")


def compare(a,b,n):
    w = (a&~b).bit_count()
    l = (b&~a).bit_count()
    return Counter(wins=w,losses=l,ties=n-w-l)


def score(data,freeze,selection):
    check_allocation(data)
    if data["status"]!="allocated":
        require(selection==data,"discarded exhaustion")
        return data
    require(selection["calibration_sha256"]==digest(data["calibration"])
            and selection["source_labels"]==16*len(data["calibration"]),"incorrect calibration supervision")
    calibration = members(data["calibration"])
    panel = members(data["test"])
    essential = ALL
    for coordinate in range(4):
        essential &= ~factors(15-(1<<coordinate))
    @lru_cache(None)
    def replay(lib):
        model = audit(lib,"joint")
        source,_ = evaluate(model,calibration)
        target,passed = evaluate(model,panel)
        _,favourable = evaluate(model,essential)
        return (digest(model),source["cohorts"]["grid"],target["cohorts"]["grid"],
                passed,favourable.bit_count(),model["policy"]["work"])
    totals = {}
    comparisons = {}
    rows = []
    n = len(data["test"])
    require(len(selection["checkpoints"])==len(freeze["checkpoints"])==8,"incomplete study")
    for i,(entry,hashes) in enumerate(zip(selection["checkpoints"],freeze["checkpoints"],strict=True)):
        learned = dictionaries(i)["learned"]
        libs = [learned]+[mock_library(learned,i+8*j) for j in range(8)]
        scored = [replay(lib) for lib in libs]
        require(hashes==[s[0] for s in scored],"frozen menu mismatch")
        train = [dict(repairs=s[1]["repairs"],archive_bits=s[1]["archive_bits"]) for s in scored]
        def choose(ids):
            return min(ids,key=lambda j:(-train[j]["repairs"],train[j]["archive_bits"],j))
        learned_index = choose(range(9))
        with_word = choose([0,*range(2,9)])
        without_word = choose(range(1,9))
        require(entry==dict(choice=NAMES[learned_index],with_word=NAMES[with_word],
                            without_word=NAMES[without_word],training=train),"changed trained choice")
        picked = dict(selected=learned_index,inherited=0,source_free=max(range(9),key=lambda j:scored[j][4]),
                      with_word=with_word,without_word=without_word,
                      oracle=min(range(9),key=lambda j:(-scored[j][2]["repairs"],scored[j][2]["archive_bits"],j)))
        pairs = {}
        for comparison,others in (("vs_four",list(range(1,5))),("vs_uniform_menu",list(range(9))),
                                  ("vs_inherited",[0]),("vs_source_free",[picked["source_free"]]),
                                  ("word_ablation",[without_word])):
            left = with_word if comparison=="word_ablation" else learned_index
            trial = Counter()
            for j in others:
                trial.update(compare(scored[left][3],scored[j][3],n))
            pairs[comparison] = trial
            comparisons.setdefault(comparison,Counter()).update(trial)
        for name,j in {**picked,**dict(zip(NAMES,range(9)))}.items():
            result = Counter(scored[j][2])
            if name in picked and name!="inherited":
                result.update(archive_bits=4,selection_index_bits=4)
            totals.setdefault(name,Counter()).update(result)
        rows.append(dict(choices={k:NAMES[j] for k,j in picked.items()},paired=pairs,
                         candidates=[dict(name=name,train=s[1],test=s[2],essential_successes=s[4],planning=s[5])
                                     for name,s in zip(NAMES,scored,strict=True)]))
    effects = {key:str(Fraction(v["wins"]-v["losses"],v.total())) for key,v in comparisons.items()}
    require(replay.cache_info().misses==freeze["distinct_trees"],"unreplayed policies")
    return dict(checkpoints=rows,aggregate=totals,paired=comparisons,effects=effects,
                test_tasks=n,calibration_tasks=len(data["calibration"]),groups=data["groups"],
                distinct_policies=replay.cache_info().misses,calibration_labels=16*len(data["calibration"]),
                calibration_candidate_scores=len(data["calibration"])*8*9,shared_test_family="public development",
                independent_families=0,experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    d = HERE/"calibration"/"evidence"
    save(Path(sys.argv[1]),score(read(d/"allocation.json"),read(d/"freeze.json"),read(d/"selection.json")))
