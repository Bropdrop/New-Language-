"""Trusted planning phase. No measurement function or private state enters this phase."""
from .model import compile_model, REQUESTS, PERMISSIONS, CONDITIONS
from .planner import panel
from .wire import HERE, read, put, stamp


def freeze(folder):
    source=read(HERE.parent/"distinction_011b"/"evidence","submissions.json")["observations"]
    model=compile_model(source)
    put(folder,"model.json",model)
    for depth in (1,3):
        result={}
        for request in REQUESTS:
            for perm in PERMISSIONS:
                for state in CONDITIONS:
                    key="/".join((request,perm,state))
                    result[key]=panel(model,request,perm,state,depth)
        put(folder,f"plans{depth}.json",result)
    put(folder,"freeze.json",stamp(folder))
