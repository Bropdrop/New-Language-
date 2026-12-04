"""Author-supplied identifiability counterexample; enumerate and independently check its whole support."""
from collections import Counter
from itertools import combinations, product, zip_longest

from experiments.distinction_009b.layout import learner
from experiments.distinction_009b.layout.execute import matrix as forward_matrix
from .audit import MAX_WORK, WORDS, Support, classify, require
from .score import encoded


def target(w):
    half=len(w)//2
    return int(w=="0"*half+"1"*half)


def word_execution(program, word):
    n=len(word)
    anchors=(0,n)
    root=tuple(anchors[i] for i in program["starts"])
    seen={root}
    pending=[root]
    for config in pending:
        refs=anchors+config
        goal=program["goal"]
        if goal=="true" or (type(goal) is list and refs[goal[0]]==refs[goal[1]]):
            return 1
        for move in program["moves"]:
            dest=[]
            for x,d in zip(config,move):
                if d==0:
                    dest.append(x)
                elif d<=4 and x<n and int(word[x])==d-1:
                    dest.append(x+1)
                elif d>=5 and x>0 and int(word[x-1])==d-5:
                    dest.append(x-1)
                else:
                    break
            else:
                q=tuple(dest)
                if q not in seen:
                    seen.add(q)
                    pending.append(q)
    return 0


def brute(labels):
    # Direct forward word execution; uses no bit-profile masks from the source filter.
    yes=[r for r in labels if r[1]]
    no=[r for r in labels if not r[1]]
    examples=[r for pair in zip_longest(yes,no) for r in pair if r]
    work=Counter()
    fits=[]
    for k in range(3):
        moves=learner.instructions(k)
        for size in range(3):
            for starts in product((0,1),repeat=k):
                for gi,goal in enumerate(learner.goals(k)):
                    for ids in combinations(range(len(moves)),size):
                        work["systems"]+=1
                        for w,z in examples:
                            work["word_tests"]+=1
                            if learner.run(w,k,starts,gi,ids,work)!=z:
                                break
                        else:
                            fits.append(dict(arity=k,starts=list(starts),goal=list(goal) if isinstance(goal,tuple) else goal,
                                             moves=[list(moves[j]) for j in ids]))
    return fits,dict(work)


def decision_tree(matrices, work):
    if len(matrices)==1:
        return dict(matrix=list(matrices[0])),[0]
    choices=[]
    n=len(matrices[0])
    for i,j in product(range(n),repeat=2):
        ones=sum((m[i]>>j)&1 for m in matrices)
        work["predicted_bits_inspected"]+=len(matrices)
        if 0<ones<len(matrices):
            choices.append((-min(ones,len(matrices)-ones),i,j))
    _,i,j=min(choices)
    branches,depths=[],[]
    for answer in (0,1):
        subset=[m for m in matrices if (m[i]>>j)&1==answer]
        tree,below=decision_tree(subset,work)
        branches.append(tree)
        depths.extend(d+1 for d in below)
    return dict(probe=[i,j],branches=branches),depths


def run():
    labels=[[w,target(w)] for w in WORDS]
    g=dict(n=3,edges=[[1,0,1],[0,1,2]])
    common=dict(arity=2,starts=[0,1],goal=[2,3])
    p=dict(common,moves=[[1,6]])
    q=dict(common,moves=[[1,6],[5,2]])
    support=Support(labels)
    report,mats=classify(support,g,enumerate_all=True)
    fits,work=brute(labels)
    require({encoded(b) for b in fits}=={encoded(b) for b in support.programs()},"source census disagreement")
    require(all(b in fits for b in (p,q)),"published bodies missing")
    actual={forward_matrix(g,b)[0] for b in fits}
    require(report["full_coverage"] and set(mats)==actual,"graph census disagreement")
    pm,qm=(forward_matrix(g,b)[0] for b in (p,q))
    require(((pm[2]&1),(qm[2]&1))==(0,1),"missing separating graph bit")
    counts=[]
    for n in range(8):
        checked=0
        for letters in product("0123",repeat=n):
            word="".join(letters)
            require(word_execution(p,word)==word_execution(q,word)==target(word),"false all-word example")
            checked+=1
        counts.append(checked)
    work_plan=Counter()
    tree,depths=decision_tree(sorted(actual),work_plan)
    for m in actual:
        node=tree
        while "probe" in node:
            i,j=node["probe"]
            node=node["branches"][(m[i]>>j)&1]
        require(tuple(node["matrix"])==m,"incorrect conditional probe tree")
    base=tuple(1<<i for i in range(g["n"]))
    flips=[]
    for alternative in sorted(actual-{base}):
        changed=[(i,j) for i,j in product(range(g["n"]),repeat=2) if ((base[i]^alternative[i])>>j)&1]
        require(len(changed)==1,"single-coordinate lower bound fails")
        flips.extend(changed)
    require(base in actual and len(set(flips))==len(flips)==max(depths),"probe lower and upper bounds disagree")
    return dict(source_language="0^k 1^k for k >= 0",graph=g,all_word_pair=[p,q],pair_matrices=[pm,qm],
                separating_anchor=[2,0],exact_match_ceiling_on_balanced_pair="1/2",finite_word_checks=counts,
                audit=report,forward_census=work,complete_matrices=sorted(actual),probe_tree=tree,
                hypothetical_leaf_depths=depths,indispensable_bits_on_identity_branch=flips,
                planning_work=dict(work_plan),target_observations_purchased=0)
