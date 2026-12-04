"""Independent adaptive, resource, release and transfer audit. No learner or world imports."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from . import proof as p, tariff

HERE=Path(__file__).resolve().parent
ARMS=("learner","permuted","catalogue","raw_full","raw_matched","source_free")
KINDS=("constraints","dynamics")


def read(folder,n):
    return json.loads((folder/n).read_bytes())


def encode(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()


def check(a,b,msg):
    p.require(a==b,msg)


def inventory(root,manifest):
    for line in manifest.read_text().splitlines():
        h,n=line.split("  ",1)
        check(sha256((root/n).read_bytes()).hexdigest(),h,"hash "+n)


def compatible(t,log):
    return all((t>>x)&1==y for x,y in log)


def constraint_flags(log):
    collision=any(i%4==j%4 and a!=b for i,a in log for j,b in log)
    linear=any(all(((1+2*x)&m).bit_count()%2==y for x,y in log) for m in range(32))
    return collision,not linear


def trace_check(report,library,truth,catalogue=False):
    log,trace=report["log"],report["trace"]
    check([i for i,_ in log[:4]],list(range(4)),"initial observation schedule")
    p.require(4<=len(log)<=16 and len(dict(log))==len(log),"query budget")
    for x,y in log:
        p.require(type(x) is int and 0<=x<16 and type(y) is int and y in (0,1) and y==truth>>x&1,"source answer")
    check(len(trace),len(log)-3,"missing adaptive state")
    work=Counter()
    for i in range(4):
        work["filter_tests"]+=sum(compatible(t,log[:i]) for t,_,_ in library)
    for i,step in enumerate(trace,4):
        prefix=log[:i]
        live=[entry for entry in library if compatible(entry[0],prefix)]
        totals=[sum(a[2][j] for a in live) for j in range(4)]
        check((step["functions"],step["descriptions"]),(len(live),totals),"finite exclusion scope")
        work["class_additions"]+=4*len(live)
        if not catalogue:
            col,nonlin=constraint_flags(prefix)
            check((step["collision"] is not None,step["dependency"] is not None),(col,nonlin),"missing or false evidence")
            if col:
                p.collision(prefix,step["collision"])
            if nonlin:
                p.dependency(prefix,step["dependency"])
            work["collision_tests"]+=i*(i-1)//2
            pivots={}
            for x,_ in prefix:
                value=(x<<1)|1
                while value:
                    top=value.bit_length()
                    work["linear_pivots"]+=1
                    if top not in pivots:
                        pivots[top]=value
                        break
                    value^=pivots[top]
        else:
            check((step["collision"],step["dependency"]),(None,None),"catalogue isolation")
        if not live:
            status="bounded exclusion"
        elif len(live)>1:
            status="insufficient observations"
            a,b,x=step["ambiguity"]
            check((a,b),(live[0][1],live[1][1]),"ambiguity origins")
            p.require(x not in dict(prefix) and 0<=x<16,"ambiguity row")
            for entry,desc in zip(live[:2],(a,b),strict=True):
                if not catalogue:
                    check(sum(p.evaluate(desc,z)<<z for z in range(16)),entry[0],"executable ambiguity")
            p.require(((live[0][0]^live[1][0])>>x)&1,"false ambiguity")
        else:
            pg=live[0][1]
            ok=catalogue or ((not pg[0] or col) and (pg[2]<0 or nonlin))
            status="identified under class assumption" if ok else "missing installation proof"
        check(step["status"],status,"decision or certificate")
        if i<len(log):
            p.require(status in ("insufficient observations","missing installation proof"),"extra observation")
            unseen=set(range(16))-dict(prefix).keys()
            def imbalance(x):
                return abs(sum(1-2*((t>>x)&1) for t,_,_ in live)),x
            q=min(unseen,key=imbalance)
            check((step["next"],log[i][0]),(q,q),"adaptive split")
            work["split_tests"]+=len(unseen)*len(live)
            work["filter_tests"]+=len(live)
        else:
            p.require(status in ("identified under class assumption","bounded exclusion"),"premature installation")
            check((report["table"],report["program"]),tuple(live[0][:2]) if live else (None,None),"wrong submitted program")
    check(report["work"],dict(work),"acquisition cost")


def full_analysis(t,library):
    log=[[x,t>>x&1] for x in range(16)]
    collision,nonlinear=constraint_flags(log)
    fits=[entry[2] for entry in library if entry[0]==t]
    probes=[]
    for s in range(4):
        buckets={}
        for x,y in log:
            buckets.setdefault(p.measure(s,x),set()).add(y)
        if all(len(v)==1 for v in buckets.values()):
            probes.append(s)
    return dict(old_representation_sufficient=not collision,raw_affine_sufficient=not nonlinear,
                sufficient_hidden_masks=probes,compatible_descriptions=fits[0] if fits else [0]*4)


def prices(kind):
    return (2+1)*6*64*4 if kind=="constraints" else 6*32*(5*3+4)


def decision_partition(library):
    """Supplementary exhaustive audit by disjoint cylinders of complete local tables."""
    totals=Counter()
    depths=Counter()
    example=None
    def visit(log,live):
        nonlocal example
        q=len(log)
        stop=False
        if not live:
            stop=True
            status="excluded by observations"
        elif len(live)==1:
            pg=live[0][1]
            collision,nonlinear=constraint_flags(log)
            if (not pg[0] or collision) and (pg[2]<0 or nonlinear):
                stop=True
                status="conditional proposal"
        if stop:
            represented=2**(16-q)
            totals[status]+=represented
            totals["terminal transcripts"]+=1
            depths[str(q)]+=represented
            if live:
                totals["passes complete gate"]+=1
                totals["refuted by complete gate"]+=represented-1
            elif example is None:
                example=dict(observations=log,remaining_full_tables=represented)
            return
        unseen=set(range(16))-dict(log).keys()
        p.require(bool(unseen),"unresolved full-input path")
        def rank(x):
            return abs(sum(1-2*(t>>x&1) for t,_,_ in live)),x
        row=min(unseen,key=rank)
        for y in (0,1):
            visit(log+[[row,y]],[e for e in live if e[0]>>row&1==y])
    for prefix in range(16):
        log=[[x,(prefix>>x)&1] for x in range(4)]
        visit(log,[e for e in library if compatible(e[0],log)])
    check(sum(depths.values()),65536,"complete unrestricted decision partition")
    check(totals["passes complete gate"],len(library),"no admissible target lost")
    return dict(counts=dict(totals),tables_by_query_depth=dict(depths),first_exclusion=example)


def source_gate(proposed,actual):
    if proposed is None:
        return dict(status="no proposal",first_counterexample=None,certified_table=None)
    for x in range(16):
        y,z=(proposed>>x)&1,(actual>>x)&1
        if y!=z:
            return dict(status="refuted",first_counterexample=[x,y,z],certified_table=None)
    return dict(status="released",first_counterexample=None,certified_table=proposed)


def cheap_reference(opened, invoices):
    # Secondary after opening. A constant vector buys no source observations or prior census.
    exact=Counter()
    for task in opened[:16]:
        for kind in KINDS:
            for cond,ref in task["target"][kind].items():
                exact[kind+"/"+cond]+=all(value==0 for value in ref["profile"])
    common=invoices["source_free"]["items"]
    items={k:common[k] for k in ("code_bytes","public_panel_compilation","independent_panel_check","publication_bits")}
    items.update(install_bits=1,output_writes=16*2*6,correction=(64-sum(exact.values()))*256)
    return dict(policy="always forecast six zero counts",exact=exact,items=items,total=sum(items.values()))


def audit(folder):
    inventory(folder,folder/"freeze.sha256")
    seed=(folder/"seed.txt").read_text().strip()
    check(sha256(bytes.fromhex(seed)).hexdigest(),(folder/"commitment.txt").read_text().strip(),"allocation commitment")
    library=p.census()
    pools=p.population()
    mass=Counter()
    for group in pools:
        for t in group:
            mass[t]+=576//len(group)
    cat=[[t,t,[1,0,0,0]] for t in sorted(mass)]
    modal={}
    for kind in KINDS:
        hist=Counter()
        for t,m in mass.items():
            hist[p.profile(t,kind)]+=m
        modal[kind]=list(min(hist,key=lambda out:(-hist[out],out)))
    public=read(folder,"public.json")
    check(public["panels"],p.panel_spec(),"public boards")
    check(public["mode"],modal,"optimal source-free profile")
    check(public["functions"],len(library),"public function count")
    check(public["grammar_classes"],dict(descriptions=sum(sum(z) for _,_,z in library),affine_cell_evaluations=16*(8+48),
          truth_cell_tests=4*16*(64+3*256)),"grammar planning charges")
    check(public["catalogue_descriptions"],sum(map(len,pools)),"catalogue scope")
    check(public["catalogue_functions"],len(cat),"catalogue functions")
    check(public["library_sha256"],sha256(encode(library)).hexdigest(),"compiled grammar")
    check((public["library_bits"],public["catalogue_bits"]),(8*len(encode(library)),8*len(encode(cat))),"library storage")
    cells=6*(64*4+32*5)
    check(public["board_work"],dict(routing_and_signs=5*cells,installed_address_bits=5*cells),"routing work")
    check(sum(public["mode_work"].values()),len(cat)*(sum(map(prices,KINDS))+2),"source-free work")
    subs,opened=read(folder,"submissions.json"),read(folder,"opening.json")
    tasks=[]
    scores={a:Counter() for a in ARMS}
    for i,((group,t,other),s,op) in enumerate(zip(p.allocations(seed),subs,opened,strict=True)):
        check((op["group"],op["source"]),(group,t),"source allocation")
        for name,lib in (("learner",library),("catalogue",cat)):
            trace_check(s[name],lib,t,name=="catalogue")
        expected={k:{cond:dict(table=z,profile=list(p.profile(z,k))) for cond,z in
                     (("shared",t),("redrawn",other[k]))} for k in KINDS}
        check(op["target"],expected,"target allocation or outcomes")
        gates={}
        res={}
        check(set(s["forecasts"]),set(ARMS),"arm scope")
        for a in ARMS:
            f=s["forecasts"][a]
            record=s["catalogue" if a=="catalogue" else "learner"]
            queries=record["log"]
            installed=0
            work=Counter()
            if a=="source_free":
                queries=[]
                tb=None
                forecast=modal
            else:
                if a=="raw_full":
                    queries=[[x,t>>x&1] for x in range(16)]
                if a in ("raw_full","raw_matched"):
                    tb=sum(y<<x for x,y in queries)
                    work["cache_initialization_and_writes"]=16+len(queries)
                    installed=16
                elif a=="catalogue":
                    tb=record["table"]
                    installed=16*int(tb is not None)
                elif record["program"] is None:
                    tb=None
                else:
                    pg=record["program"]
                    tb=sum(p.evaluate(pg,(x*2)%16+x//8 if a=="permuted" else x)<<x for x in range(16))
                    installed=p.width(pg)+16+8*int(a=="permuted")
                    if a=="permuted":
                        work["remap_cells"]=64
                    if pg[0]:
                        work["measurement_bits"]=16*pg[0].bit_count()
                    width=3+bool(pg[0])
                    work["affine_bits"]=16*width
                    if pg[2]>=0:
                        work["call_and_arguments"]=16*(2*width+2)
                forecast=None if tb is None else {k:list(p.profile(tb,k)) for k in KINDS}
                if tb is not None:
                    work.update(predicate_and_sign=2*cells,constraint_tests=6*64*4,
                                state_packing=6*32*5,transition_and_equality=6*32*4)
            check(f,dict(profile=forecast,table=tb,installed_bits=installed,queries=queries,work=dict(work)),
                  "frozen execution, observations or cost "+a)
            gates[a]=source_gate(tb,t)
            res[a]={}
            for k in KINDS:
                for cond,ref in expected[k].items():
                    ok=forecast is not None and forecast[k]==ref["profile"]
                    res[a][k+"/"+cond]=ok
                    if i<16:
                        scores[a][k+"/"+cond]+=ok
        last=s["learner"]["trace"][-1]
        tasks.append(dict(group=group,source=t,analysis=full_analysis(t,library),cap_four=s["learner"]["trace"][0],
                    investigator_status=last["status"],program=s["learner"]["program"],queries=len(s["learner"]["log"]),
                    collision=last["collision"],dependency=last["dependency"],final_class_counts=last["descriptions"],
                    local_gates=gates,provisional_panel_exact=res))
    names=set(tariff.COMMON)|{"learner.py"}
    sizes={n:(HERE/n).stat().st_size for n in names}
    invoices=tariff.invoices(public,subs,opened,sizes)
    for a,bill in invoices.items():
        successes=sum(scores[a].values())
        check(bill["items"]["correction"],256*(64-successes),"panel corrections")
        check(bill["items"]["observations"],37*sum(len(row["forecasts"][a]["queries"]) for row in subs[:16]),"oracle charges")
    return dict(tasks=tasks,supplementary_cheap_reference=cheap_reference(opened,invoices),supplementary_unrestricted_audit=decision_partition(library),fresh_exact_panels=scores,fresh_invoices=invoices,code_bytes=sizes,
        audit=dict(raw_tables=65536,admissible_functions=len(library),descriptions=public["grammar_classes"]["descriptions"],
                   source_tasks=len(tasks),complete_source_rows=16*len(tasks),target_truth_panels=4*len(tasks),
                   distinct_fresh_tables=len({x["source"] for x in tasks[:16]}),frozen_arm_panels=6*2*len(tasks),
                   experimental_model_calls=0,paid_inference_calls=0,independently_withheld_families=0))
