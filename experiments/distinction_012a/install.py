"""Verify equations against all input states before compiling a search restriction."""
from itertools import product
from .wire import digest, encode, need


def install(rows, proposals):
    n = len(rows[0])
    need(len(rows)==4 and n>0 and all(len(row)==n and all(type(i) is int and 0<=i<n for i in row)
         for row in rows),"invalid action observations")
    rules = []
    proof = []
    work = {"check_steps":0,"equality_cells":0,"suffix_tests":0}
    for lhs,rhs in proposals:
        need(all(isinstance(w,str) and len(w)<=3 and all(c in "0123" for c in w) for w in (lhs,rhs))
             and (len(rhs),rhs)<(len(lhs),lhs),"invalid orientation or grammar")
        sides = []
        for word in (lhs,rhs):
            values = list(range(n))
            for a in word:
                values = [rows[int(a)][s] for s in values]
                work["check_steps"] += n
            sides.append(values)
        work["equality_cells"] += n
        counter = next((s for s in range(n) if sides[0][s]!=sides[1][s]),None)
        proof.append({"sides":sides,"counterexample":counter})
        if counter is None:
            rules.append([lhs,rhs])
    allowed = None
    if rules:
        allowed = {}
        for k in range(3):
            for letters in product("0123",repeat=k):
                prefix = "".join(letters)
                choices = []
                for c in "0123":
                    for lhs,_ in rules:
                        work["suffix_tests"] += 1
                        if (prefix+c).endswith(lhs):
                            break
                    else:
                        choices.append(c)
                allowed[prefix] = "".join(choices)
    return {"domain":digest(encode(rows)),"proposals":proposals,"proof":proof,"rules":rules,"allowed":allowed,"work":work}


def activate(rows, artifact):
    need(artifact["domain"]==digest(encode(rows)), "stale apparatus")
    return artifact["allowed"]
