"""Counterexamples and deliberate corruption checks, restricted to development data."""
from copy import deepcopy
from .discover import learn
from .install import activate,install
from .verify import behavior,check_lab,language
from .wire import need,read


def controls(folder):
    src = read(folder,"source.json")[0]
    sessions = read(folder,"sessions.json")[0]
    catalogs = read(folder,"catalogues.json")[0]
    rows = src["observations"]
    log = {}
    def reject(name,fn):
        try:
            fn()
        except ValueError as e:
            log[name] = str(e)
            return
        raise ValueError("control passed: "+name)
    reject("wrong_orientation",lambda:install(rows,[["","00"]]))
    reject("outside_language",lambda:install(rows,[["x",""]]))
    reject("changed_apparatus",lambda:activate(rows[::-1],src["artifacts"][0]))
    words = language(2)
    x,y = next((x,y) for i,x in enumerate(words) for y in words[:i] if
               behavior(rows,x)[0]==behavior(rows,y)[0] and behavior(rows,x)!=behavior(rows,y))
    bad = install(rows,[[x,y]])
    need(not bad["rules"] and bad["proof"][0]["counterexample"] is not None,"partial equality accepted")
    log["partial_fit_refused"] = dict(proposal=[x,y],**bad["proof"][0])
    rec = deepcopy(src)
    rec["artifacts"][0]["allowed"][""] = ""
    reject("unsafe_filter",lambda:check_lab(0,rec,sessions,catalogs))
    rec = deepcopy(src)
    rec["artifacts"][0]["work"]["check_steps"] = 0
    reject("missing_certificate_cost",lambda:check_lab(0,rec,sessions,catalogs))
    for name,change in [("fabricated_solution",lambda rs:rs[0].__setitem__(0,"")),
                        ("false_exclusion",lambda rs:rs[0].__setitem__(0,None)),
                        ("hidden_search_cost",lambda rs:rs[0][1].update(index=0)),
                        ("omitted_goal",lambda rs:rs.pop())]:
        altered = deepcopy(sessions)
        change(altered["arms"]["learned"])
        reject(name,lambda:check_lab(0,src,altered,catalogs))
    no_equalities = [[(4*s+a)%67 for s in range(67)] for a in range(4)]
    result = learn(no_equalities)
    need(len(set(result["trace"].values()))==85 and result["proposals"]==[] and
         install(no_equalities,[])["allowed"] is None,"unnecessary installation")
    log["no_short_identity"] = {"profiles":85,"installed":False}
    return log
