"""Numerically independent verification from frozen observations and programs."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from .checker_worlds import (IMAGES, PROBES, Sampler, advance, bits, check, count_machine,
                            expand, output, posterior, residual_key, sources, targets, universe)

HERE = Path(__file__).resolve().parent
ARMS = ("learned","empty","shuffled","matched0","matched1","matched2","matched3","mixture")


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def manifest(folder,name):
    for line in (folder/name).read_text().splitlines():
        value,path = line.split("  ",1)
        check(sha256((folder/path).read_bytes()).hexdigest()==value,"digest mismatch "+path)


def decode(wire,arity,mem=None):
    check(isinstance(wire,str) and wire and not set(wire)-{"0","1"},"nonbinary wire")
    pos = 0
    def take(n):
        nonlocal pos
        check(pos+n<=len(wire),"truncated wire")
        chunk = wire[pos:pos+n]
        pos += n
        return int(chunk or "0",2)
    if take(1)==0:
        subset,k = take(arity),1+take(2)
        machine = count_machine(arity,subset,k,take(k))
    elif take(1)==0:
        k = take(2)+1
        check(k<=3,"state budget")
        rows = tuple(tuple(take((k-1).bit_length()) for _ in range(arity)) for _ in range(k))
        check(all(x<k for row in rows for x in row),"invalid destination")
        machine = rows,take(k)
    else:
        check(mem and arity==3,"unauthorized memory call")
        codes = [take(3) for _ in range(arity)]
        check(max(codes)<7,"invalid expansion")
        machine = expand(mem,[IMAGES[i] for i in codes]),take(len(mem))
    check(pos==len(wire),"trailing wire data")
    return machine


def compare(first,second,start=(0,0)):
    """BFS over reachable pairs. Return a shortest separating word or a closed relation."""
    pairs = [(start,"")]
    seen = {start}
    for (q,r),word in pairs:
        if (first[1]>>q & 1)!=(second[1]>>r & 1):
            return {"counterexample":word,"visited":len(seen)}
        for a,(u,v) in enumerate(zip(first[0][q],second[0][r],strict=True)):
            if (u,v) not in seen:
                seen.add((u,v))
                pairs.append(((u,v),word+str(a)))
    return {"closed_relation":[list(pair) for pair,_ in pairs],"visited":len(seen)}


@lru_cache(None)
def base_programs(arity):
    programs = []
    for subset,k in product(range(1<<arity),range(1,5)):
        for mask in range(1<<k):
            wire = "0"+bits(subset,arity)+bits(k-1,2)+bits(mask,k)
            programs.append((wire,count_machine(arity,subset,k,mask)))
    return programs


def observed_check(records,arity,truth,cap):
    labels = {}
    for w,v in records:
        check(isinstance(w,str) and all(c in "012"[:arity] for c in w) and len(w)<=6 and w not in labels,
              "invalid observation state")
        check(type(v) is int and output(truth,w)==v,"false observed target")
        labels[w] = v
    check(len(labels)<=cap,"query budget")
    return labels


def obstruction(witness,labels,arity):
    groups = {}
    for w,y in labels.items():
        key = tuple(w.count(str(a)) for a in range(arity))
        if key in groups and groups[key][1]!=y:
            check(witness==[groups[key][0],w],"wrong or missing observed contradiction")
            return list(key)
        groups.setdefault(key,(w,y))
    check(witness is None,"unobserved witness")
    return None


def count_sufficient(machine):
    # In the reachable minimal quotient all letter permutations agree iff adjacent swaps commute.
    n = len(machine[0][0])
    closed = decode(residual_key(machine),n)[0]
    return all(closed[row[a]][b]==closed[row[b]][a] for row in closed for a,b in product(range(n),repeat=2))


def expected_base(labels,arity):
    winners = []
    tests = 0
    for wire,m in base_programs(arity):
        for word,y in labels.items():
            tests += 1
            if output(m,word)!=y:
                break
        else:
            winners.append(wire)
    result = min(winners,key=lambda w:(len(w),w),default=None)
    return result,dict(base_candidates=len(base_programs(arity)),base_label_tests=tests)


def source_schedule(truth):
    """Audit the permitted query order using evaluator semantics, never solver code."""
    observed = {}
    suffixes = ["", "0", "1", "00", "01", "10", "11"]

    def ask(word):
        if word not in observed:
            observed[word] = output(truth, word)
        return observed[word]

    groups = {}
    collision = False
    for length in range(6):
        for letters in product("01", repeat=length):
            word = "".join(letters)
            label = ask(word)
            counts = (length, word.count("1"))
            if groups.setdefault(counts, label) != label:
                collision = True
                break
        if collision:
            break
    if not collision and expected_base(observed, 2)[0] is not None:
        return observed

    def signature(word):
        return tuple(ask(word + suffix) for suffix in suffixes)

    prefixes = [""]
    seen = {signature("")}
    for prefix in prefixes:
        for letter in "01":
            word = prefix + letter
            sig = signature(word)
            if sig not in seen:
                seen.add(sig)
                prefixes.append(word)
    if not collision:
        for prefix, suffix in product(prefixes, suffixes):
            a, b = prefix + "01" + suffix, prefix + "10" + suffix
            if output(truth, a) != output(truth, b):
                ask(a)
                ask(b)
                break
    return observed


def check_source(record,truth,cap=127):
    check(set(record)=={"submission","observed"},"undeclared broker fields")
    proposal = record["submission"]
    required={"status","wire","work","witness"}
    if proposal["status"] in ("constructed","no_observed_obstruction"):
        required.update(("table","prefixes","distinguishers"))
    check(set(proposal)==required,"out-of-language submission")
    labels = observed_check(record["observed"],2,truth,cap)
    schedule = list(source_schedule(truth))
    check(list(labels) == schedule[:cap], "source query order or coverage")
    pair = proposal["witness"]
    counts = obstruction(pair,labels,2)
    wire = proposal["wire"]
    if wire is None:
        check(proposal["status"]=="resource_exhausted" and len(schedule)>cap,"unjustified resource exhaustion")
        return dict(status="resource_exhausted",queries=len(labels),witness=pair)
    model = decode(wire,2)
    relation = compare(truth,model)
    check("closed_relation" in relation,"false source repair")
    detail = dict(status=proposal["status"],queries=len(labels),observation_symbols=sum(map(len,labels)),
                  witness=pair,equal_counts=counts,exact=True,program_bits=len(wire),certificate=relation,
                  count_sufficient=count_sufficient(truth),minimum_stream_states=len(decode(residual_key(truth),2)[0]))
    if wire.startswith("0"):
        best,work=expected_base(labels,2)
        check(best==wire and pair is None and proposal["status"]=="base" and proposal["work"]==work,"base source claim")
        return detail
    rows,mask = model
    reps = proposal["prefixes"]
    check(proposal["table"]==list(map(list,rows)) and len(reps)==len(rows),"wrong body")
    check([advance(rows,p) for p in reps]==list(range(len(rows))),"unreachable state")
    tests = proposal["distinguishers"]
    check([(i,j) for i,j,_ in tests]==[(i,j) for j in range(len(rows)) for i in range(j)],"missing state pair")
    for i,j,s in tests:
        check(reps[i]+s in labels and reps[j]+s in labels and labels[reps[i]+s]!=labels[reps[j]+s],
              "invalid residual lower bound")
    check(len(rows)==detail["minimum_stream_states"],"wire claimed too many states")
    suffixes=["","0","1","00","01","10","11"]
    before=[]
    for w,y in labels.items():
        before.append((w,y))
        signatures={}
        split=False
        for v,z in before:
            key=(len(v),v.count("1"))
            if key in signatures and signatures[key]!=z:
                split=True
                break
            signatures[key]=z
        if split or len(before)==63:
            break
    expected_work={} if split else expected_base(dict(before),2)[1]
    expected_work["residual_rows"]=1+2*len(rows)
    check(proposal["work"]==expected_work,"source work")
    for q,prefix in enumerate(reps):
        check(labels.get(prefix)==mask>>q&1,"unobserved source readout")
        for letter,dest in enumerate(rows[q]):
            for suffix in suffixes:
                left=prefix+str(letter)+suffix
                right=reps[dest]+suffix
                check(left in labels and right in labels and labels[left]==labels[right],"unsupported transition")
    check(proposal["status"]==("constructed" if pair else "no_observed_obstruction"),"wrong extension status")
    if pair:
        states = [advance(rows,p) for p in pair]
        check(states[0]!=states[1] and not detail["count_sufficient"],"nonseparating feature")
        detail.update(extension_states=states,observed_outputs=[labels[w] for w in pair],
                      excluded_old="all functions of counts")
    else:
        # Absence of a witness among sampled words is insufficient. Report the independent verdict.
        detail["base_syntax_exact"] = any("closed_relation" in compare(truth,m) for _,m in base_programs(2))
    return detail


def expected_memories(seed,records,memories):
    tables = [s["submission"].get("table") if s["submission"]["status"]=="constructed" else None for s in records[:12]]
    for i,(table,row) in enumerate(zip(tables,memories,strict=True)):
        n=len(table or ())
        peers=[k for k,t in enumerate(tables) if len(t or ())==n]
        donor=peers[(peers.index(i)+1)%len(peers)]
        expected=dict(empty=None,learned=table,shuffled=tables[donor])
        for k in range(4):
            sampler=Sampler(seed,f"matched/{i}/{k}")
            pool=universe(n) if n else []
            expected[f"matched{k}"]=list(map(list,pool[sampler.index_in(len(pool))])) if pool else None
        check(row==dict(donor=donor,arms=expected),"unmatched or changed memory")


def expected_call(mem,labels,work):
    if mem:
        for spec in product(range(7),repeat=3):
            work["bindings"]=work.get("bindings",0)+1
            image=[IMAGES[s] for s in spec]
            new=expand(mem,image)
            on,off=set(),set()
            for word,y in labels.items():
                work["fit_steps"]=work.get("fit_steps",0)+sum(len(image[int(c)]) for c in word)
                state=advance(new,word)
                (on if y else off).add(state)
                if on & off:
                    break
            else:
                return "11"+"".join(bits(i,3) for i in spec)+bits(sum(1<<s for s in on),len(mem))
    return None


def score_arm(sub,mem,labels,truth,expected,expected_status,work):
    check(set(sub)=={"wire","work","status","witness"},"undeclared prediction fields")
    check(sub["wire"]==expected and sub["status"]==expected_status and sub["work"]==work,"wrong frozen fitting choice or work")
    counts=obstruction(sub["witness"],labels,3)
    if expected is None:
        return dict(status="abstained",witness=counts is not None,steps=0,bits=0)
    program=decode(expected,3,mem)
    check(all(output(program,w)==y for w,y in labels.items()),"prediction refuted on disclosed input")
    cert=compare(truth,program)
    steps=sum(len(w) for w in labels)
    if expected.startswith("11"):
        images=[IMAGES[int(expected[i:i+3],2)] for i in (2,5,8)]
        steps=sum(len(images[int(c)]) for w in labels for c in w)
    if "closed_relation" in cert:
        status="exact"
    else:
        word=cert["counterexample"]
        check(word not in labels and output(truth,word)!=output(program,word),"invalid refutation")
        cert.update(truth=output(truth,word),prediction=output(program,word))
        status="refuted"
    return dict(status=status,witness=counts is not None,steps=steps,bits=len(expected),certificate=cert)


def audit(folder):
    manifest(folder,"SOURCE_FREEZE.sha256")
    manifest(folder,"TARGET_FREEZE.sha256")
    seed=(folder/"seed.txt").read_text().strip()
    check(sha256(bytes.fromhex(seed)).hexdigest()==(folder/"commitment.txt").read_text().strip(),"allocation commitment")
    source=read(folder,"source.json")
    memories=read(folder,"memory.json")
    held=read(folder,"target.json")
    truths=sources(seed)
    src=[check_source(s,t) for s,t in zip(source,truths,strict=True)]
    expected_memories(seed,source,memories)
    policy,compiler=posterior()
    check(compiler==held["prior"],"incorrect prior compilation")
    all_tasks=[]
    totals={a:Counter() for a in ARMS}
    seen=Counter()
    by_block=[]
    for i,(block,memory) in enumerate(zip(held["blocks"],memories,strict=True)):
        local=Counter()
        for arm,t in memory["arms"].items():
            n=len(t or ())
            totals[arm]["install_bits"]+=1+(2+2*n*(n-1).bit_length() if n else 0)
        for row,(kind,truth) in zip(block,targets(seed,i,truths[i]),strict=True):
            labels=observed_check(row["observed"],3,truth,16)
            check(tuple(labels)==PROBES and set(row["arms"])==set(ARMS),"unmatched probes or arms")
            base,base_work=expected_base(labels,3)
            signature=residual_key(truth)
            seen[signature]+=1
            task=dict(block=i,kind=kind,direct_wire=signature,count_sufficient=count_sufficient(truth),arms={})
            for arm in ARMS:
                mem=memory["arms"].get(arm)
                work=base_work.copy()
                if arm=="mixture":
                    pick=policy.get(tuple(labels.values()))
                    status="posterior" if pick else "abstain"
                    work={"policy_lookups":1}
                elif base:
                    pick,status=base,"base"
                else:
                    pick=expected_call(mem,labels,work)
                    status="call" if pick else "no_consistent_program"
                verdict=score_arm(row["arms"][arm],mem,labels,truth,pick,status,work)
                task["arms"][arm]=verdict
                code=verdict["status"]
                total=totals[arm]
                total[kind+"_"+code]+=1
                total["exact_with_observed_witness"]+=int(code=="exact" and verdict["witness"])
                total["returned_bits"]+=verdict["bits"]
                total["lossless_task_bits"]+=1+(len(pick) if code=="exact" else len(signature))
                total["execution_steps_on_probes"]+=verdict["steps"]
                total["product_states_checked"]+=verdict.get("certificate",{}).get("visited",0)
                total.update(work)
                if kind=="related":
                    local[arm]+=int(code=="exact")
            all_tasks.append(task)
        by_block.append(dict(local))
    check(len(src)==14 and len(by_block)==12 and len(all_tasks)==84,"incomplete trial scope")
    for arm,row in totals.items():
        row["lossless_bits_including_memory"]=row["install_bits"]+row["lossless_task_bits"]
    return dict(source=src,source_distinct=len(set(map(residual_key,truths[:12]))),
                transfer=all_tasks,distinct_transfer_functions=len(seen),by_block=by_block,totals=totals,
                prior=compiler,experimental_model_calls=0,paid_inference_calls=0,independent_families=0)
