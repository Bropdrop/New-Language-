"""Execute and check requests before returning a numerical fitness to the planner."""
from ..distinction_012a.install import install
from ..distinction_012a.search import synthesize
from .reference import certify
from .wire import encode,require
from .cost import CERTSLOT


def trial(rows,pool,ids,goals,least):
    require(ids==sorted(set(ids)) and len(ids)<=6 and all(type(i) is int and 0<=i<len(pool) for i in ids),
            "invalid policy")
    rules=[pool[i] for i in ids]
    artifact=install(rows,rules)
    require(artifact["rules"]==rules,"invalid equation")
    answers=[]
    work=retained=0
    for goal in goals:
        word,c=synthesize(rows,tuple(goal),artifact["allowed"])
        answers.append(word)
        work+=sum(c.values())
        retained+=c["retained"]
    result={"ids":ids,"words":answers,"work":work,"retained":retained,"proof":sum(artifact["work"].values())}
    require(result==certify(rows,pool,ids,goals,least),"independent certification failed")
    require(len(encode(result))<=CERTSLOT,"certificate capacity")
    return result
