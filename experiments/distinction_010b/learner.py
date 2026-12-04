"""Observation-only investigator. Standalone executable accepting a 341-bit JSON list."""
from collections import Counter
from itertools import combinations, product
import json
import sys


def words():
    return ["".join(w) for n in range(5) for w in product("0123",repeat=n)]


def rulebook():
    lhs=list("01234")+["".join(pair) for pair in product("01234",repeat=2)]
    return [(s,r) for s in lhs for r in ([""] if len(s)==1 else ["",*"01234"])]


def width(rules):
    return 5+sum(1+3*len(left)+(1+3*len(right) if len(left)==2 else 0) for left,right in rules)


def reduce_word(text,rules,work):
    while True:
        first=None
        for left,right in rules:
            work["substring_calls"]+=1
            pos=text.find(left)
            if pos>=0 and (first is None or pos<first[0]):
                first=(pos,left,right)
        if first is None:
            return text
        i,left,right=first
        work["rewrites"]+=1
        text=text[:i]+right+text[i+len(left):]


def readmask(word):
    out=2
    if not word:
        return out+4
    if len(word)==1:
        out|=1<<(3+int(word))
    return out


def rewrite_fit(xs,ys):
    book=rulebook()
    work=Counter()
    best=None
    compatible=0
    for n in range(3):
        for ids in combinations(range(len(book)),n):
            rules=[book[i] for i in ids]
            if n==2 and rules[0][0]==rules[1][0]:
                continue
            work["rule_sets"]+=1
            live=255
            for x,y in zip(xs,ys):
                outcome=readmask(reduce_word(x,rules,work))
                live&=outcome if y else 255^outcome
                work["label_masks"]+=1
                if not live:
                    break
            compatible+=live.bit_count()
            if live:
                read=(live&-live).bit_length()-1
                key=(width(rules),ids,read)
                if best is None or key<best:
                    best=key
    prog=None if best is None else dict(bits=best[0],rules=[list(book[i]) for i in best[1]],read=best[2])
    return dict(program=prog,compatible=compatible,admissible=8*work["rule_sets"],work=dict(work))


def dfa_fit(xs,ys):
    best=None
    compatible=0
    work=Counter()
    for transitions in range(256):
        live=15
        for x,y in zip(xs,ys):
            q=0
            for symbol in x:
                q=(transitions>>(4*q+int(symbol)))&1
            work["transition_steps"]+=len(x)
            work["label_masks"]+=1
            accept=10 if q==0 else 12
            live&=accept if y else 15^accept
            if not live:
                break
        compatible+=live.bit_count()
        if live and best is None:
            best=[transitions,(live&-live).bit_length()-1]
    return dict(program=best,compatible=compatible,admissible=1024,work=dict(work))


def fit(labels):
    xs=words()
    if len(labels)!=len(xs) or any(type(y)!=int or y not in (0,1) for y in labels):
        raise ValueError("expected complete ordered binary observations")
    seen={}
    witness=None
    checks=0
    for i,(x,y) in enumerate(zip(xs,labels)):
        key="".join(sorted(x))
        checks+=1
        if (key,1-y) in seen:
            witness=[seen[key,1-y],i]
            break
        seen.setdefault((key,y),i)
    return dict(witness=witness,diagnostic_keys=checks,rewrite=rewrite_fit(xs,labels),dfa=dfa_fit(xs,labels))


if __name__=="__main__":
    print(json.dumps(fit(json.load(sys.stdin)),sort_keys=True))
