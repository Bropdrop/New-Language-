"""Execute an issued layout on any finite four-colour graph, with per-query cost accounting."""
from collections import Counter
from itertools import product


def matrix(graph, program):
    n=graph["n"]
    k=program["arity"]
    starts,goal,moves=program["starts"],program["goal"],program["moves"]
    if (type(k) is not int or k not in range(3) or len(starts)!=k or any(i not in (0,1) for i in starts)
            or len(moves)>2 or len({tuple(m) for m in moves})!=len(moves)
            or any(len(m)!=k or not any(m) or any(type(d) is not int or not 0<=d<=8 for d in m) for m in moves)):
        raise ValueError("invalid layout")
    if goal not in ("false","true") and not (isinstance(goal,(tuple,list)) and len(goal)==2 and 0<=goal[0]<goal[1]<k+2):
        raise ValueError("invalid equality")
    adj=[[set() for _ in range(n)] for _ in range(9)]
    for i in range(n):
        adj[0][i].add(i)
    for a,i,j in graph["edges"]:
        adj[1+a][i].add(j)
        adj[5+a][j].add(i)
    def success(configuration,anchors):
        if goal in ("false","true"):
            return goal=="true"
        refs=anchors+configuration
        return refs[goal[0]]==refs[goal[1]]
    work=Counter()
    rows=[0]*n
    for u,v in product(range(n),repeat=2):
        anchors=u,v
        initial=tuple(anchors[s] for s in starts)
        seen={initial}
        queue=[initial]
        for q in queue:
            work["configuration_tests"]+=1
            if success(q,anchors):
                rows[u]|=1<<v
                break
            for move in moves:
                work["instruction_tests"]+=1
                for dst in product(*(sorted(adj[d][q[i]]) for i,d in enumerate(move))):
                    work["destinations"]+=1
                    if dst not in seen:
                        seen.add(dst)
                        queue.append(dst)
    return tuple(rows),work

