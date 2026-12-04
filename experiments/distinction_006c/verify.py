"""Independent evaluation from scalar semantics and committed tables. No investigator imports."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from .wire import ARMS, HERE, encoded, read, require, validate_packet, word
from experiments.distinction_006a.independent import storage
from experiments.distinction_006b.grid_verify import calc, enumerate_fit, mock_library, vocabulary

# Enumerate binary inputs by their wire value. Parity partitions the complete input domain.
QUERIES = (0,3,5,6,9,10,12,15)
INPUTS = tuple(tuple((k//(2**j))%2 for j in range(4)) for k in range(16))


def byte(seq):
    return int("".join(str(seq[j]) for j in reversed(QUERIES)),2)


def witness(key):
    obs = {q:(key//(2**i))%2 for i,q in enumerate(QUERIES)}
    return next(([a,b] for a,b in combinations(QUERIES,2) if a%2==b%2 and obs[a]!=obs[b]),None)


@lru_cache(None)
def policy_for(lib):
    functions, edges = enumerate_fit(lib,3)
    best = [None]*256
    for table,p in functions.items():
        key = byte(table)
        old = best[key]
        if old is None or (len(p),p)<(len(old),old):
            best[key] = p
    return dict(library=lib,programs=best,search_edges=edges,functions_projected=len(functions))


def check_policy(policy):
    histories = read(HERE.parent/"distinction_006a"/"evidence"/"train.json")
    require(policy["probes"]==list(QUERIES) and policy["witnesses"]==[witness(i) for i in range(256)],
            "probe policy mismatch")
    unique = set()
    work = Counter()
    for i,(cp,history) in enumerate(zip(policy["checkpoints"],histories,strict=True)):
        learned = tuple(map(tuple,history["waves"][-1]["library"]))
        work["control_words_screened"] += 4*sum(10**len(body) for body in learned)
        work["source_observations"] += sum(map(len,history["replies"]))
        for w in history["waves"]:
            work["source_library_scores"] += w["libraries_scored"]
            work["source_training_edges"] += w["search_edges"]
        libs = [(),learned]+[mock_library(learned,i+8*j) for j in range(4)]
        require(set(cp)==set(ARMS),"arm coverage")
        for name,lib in zip(ARMS,libs,strict=True):
            verified = policy_for(lib)
            require(encoded(verified)==encoded(cp[name]),"frozen selector mismatch")
            unique.add(lib)
    for lib in unique:
        rec = policy_for(lib)
        work.update(unique_compile_edges=rec["search_edges"],unique_functions_projected=rec["functions_projected"])
    require(dict(work)==policy["work"],"setup work mismatch")


@lru_cache(None)
def execute(lib,path):
    vocab = vocabulary(lib)
    body = sum((vocab[t] for t in path),())
    return tuple(calc(body,xyz) for xyz in INPUTS),len(body)


def price(n,width=6):
    return width*n+2*(n+1).bit_length()-1


def assess(entry, outputs, labels, keys, witnesses):
    lib = tuple(map(tuple,entry["library"]))
    out = Counter(dict(certified_repairs=0,exact=0,no_fit=0,refuted=0,program_bits=0,lossless_bits=storage(lib),
                       installation_bits=storage(lib),macro_calls=0,instructions=0,expanded_ops=0,
                       observed_witnesses=0,lookups=len(labels),tested_patterns=0,search_edges=entry["search_edges"]))
    passed = []
    native_lossless = storage(lib)
    for p,seq,key,pair in zip(outputs,labels,keys,witnesses,strict=True):
        require(encoded(p)==encoded(entry["programs"][key]),"changed submission")
        require(pair==witness(key),"wrong or missing witness")
        if pair is not None:
            a,b = pair
            require(a%2==b%2 and seq[a]!=seq[b],"false witness")
            out["observed_witnesses"] += 1
        exact = False
        if p is None:
            out["no_fit"] += 1
        else:
            predicted,ops = execute(lib,tuple(p))
            require(byte(predicted)==key,"program misses observed labels")
            exact = predicted==seq
            out["exact" if exact else "refuted"] += 1
            out["program_bits"] += price(len(p))
            out["macro_calls"] += 16*sum(t>=13 for t in p)
            out["instructions"] += 16*len(p)
            out["expanded_ops"] += 16*ops
            out["tested_patterns"] += 16
        repair = exact and pair is not None
        out["certified_repairs"] += int(repair)
        passed.append(repair)
        out["lossless_bits"] += 1+(price(len(p)) if exact else 16)
        native_lossless += 1+(price(len(p),4) if exact else 16)
    if not lib:
        out["native_lossless_bits"] = native_lossless
    return dict(out),passed


def score(policy,packet,submissions,tables,final=False):
    validate_packet(packet,final)
    check_policy(policy)
    family_reports = []
    effects = []
    for keys,submission,truths in zip(packet,submissions,tables,strict=True):
        require(len(keys)==len(truths) and all(word(t,65536) for t in truths),"evaluation scope")
        labels = [tuple(map(int,format(t,"016b")[::-1])) for t in truths]
        require([byte(seq) for seq in labels]==keys,"observation mismatch")
        families = []
        aggregate = {name:Counter() for name in (*ARMS,"oracle")}
        margin = 0
        for cp,paths in zip(policy["checkpoints"],submission["checkpoints"],strict=True):
            require(set(paths)==set(ARMS),"oracle or missing investigator arm")
            metrics,passed = {},{}
            for name in ARMS:
                metrics[name],passed[name] = assess(cp[name],paths[name],labels,keys,submission["witnesses"])
                aggregate[name].update(metrics[name])
            comparisons = {}
            for control in ARMS[2:]:
                pairs = list(zip(passed["learned"],passed[control],strict=True))
                wins = sum(a and not b for a,b in pairs)
                losses = sum(b and not a for a,b in pairs)
                comparisons[control] = dict(wins=wins,losses=losses,ties=len(keys)-wins-losses)
                margin += wins-losses
            menu = ARMS[1:]
            winner = min(menu,key=lambda name:(-metrics[name]["certified_repairs"],metrics[name]["lossless_bits"],menu.index(name)))
            reference = dict(metrics[winner])
            reference["selection_index_bits"] = 3
            reference["lossless_bits"] += 3
            reference["menu_task_scores"] = len(menu)*len(keys)
            reference["menu_certification_patterns"] = sum(metrics[n]["tested_patterns"] for n in menu)
            aggregate["oracle"].update(reference)
            families.append(dict(arms=metrics,paired=comparisons,oracle_dictionary=winner,oracle=reference))
        denom = len(keys)*len(policy["checkpoints"])
        effect = Fraction(margin,4*denom)
        effects.append(effect)
        family_reports.append(dict(tasks=len(keys),checkpoint_tasks=denom,paired_difference=str(effect),
                                   aggregate=aggregate,checkpoints=families,literal_only_bits=16*denom))
    require(bool(effects),"no families")
    return dict(scope="externally_committed_interface" if final else "public_development",
                family_count=len(effects),equal_family_difference=str(sum(effects)/len(effects)),
                shared_observed_bits=sum(map(len,packet))*8,reserved_bits=sum(map(len,packet))*8,
                setup=policy["work"],families=family_reports,experimental_model_calls=0,paid_inference_calls=0)
