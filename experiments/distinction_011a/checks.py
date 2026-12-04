"""Tamper tests for the finite release contract and empirical execution of each service."""
from collections import Counter
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
from . import portfolio, raw
from .certifier import independent_library, check
from .verify import ORDER, read, verify_seal


def exercise(folder, report):
    lib = independent_library()
    full = read(folder,"sessions64.json")
    partial = read(folder,"sessions32.json")
    tasks = read(folder,"opening.json")
    full_reports = [x for x in report["outcomes"] if x["cap"]==64]
    results = {}
    def reject(name, action):
        try:
            action()
        except ValueError as exc:
            results[name] = str(exc)
        else:
            raise ValueError("control escaped: "+name)

    exact = next(s for s in full if s["submission"]["program"] and s["submission"]["old_collision"])
    excluded = next(s for s in full if s["submission"]["program"] is None)
    def mutate(name,trial,field,value):
        sample = deepcopy(trial)
        sample["submission"][field] = value
        reject(name,lambda:check(lib,sample["rows"],sample["submission"],len(sample["rows"]),ORDER))
    mutate("early release",partial[0],"disposition","proposed")
    mutate("hidden uncertainty",partial[0],"ambiguity",None)
    mutate("false collision",exact,"old_collision",[0,0])
    mutate("inherited measure claimed sufficient",exact,"measurement",[0,0])
    mutate("wrong prediction with retained witness",exact,"forecast",exact["submission"]["forecast"]^1)
    mutate("forbidden mechanism",exact,"program",[4,0,0])
    mutate("fabricated executable",excluded,"program",[0,0,0])
    covers = deepcopy(excluded["submission"]["families"])
    covers[1]["exclusion"] = []
    mutate("truncated exclusion",excluded,"families",covers)
    reject("omitted row",lambda:check(lib,exact["rows"][:-1],exact["submission"],64,ORDER))
    reject("partial raw cache",lambda:raw.release(partial[0]["rows"]))
    damaged = deepcopy(exact["rows"])
    damaged[0][1] ^= 1
    reject("changed observed label",lambda:check(lib,damaged,exact["submission"],64,ORDER))
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for n in ("full.sha256","design.json","sessions64.json"):
            (root/n).write_bytes((folder/n).read_bytes())
        with (root/"sessions64.json").open("ab") as f:
            f.write(b" ")
        reject("changed frozen session",lambda:verify_seal(root,"full.sha256",["design.json","sessions64.json"]))

    fleets = {}
    for key,start,end in (("fresh",0,16),("control",16,20)):
        fleet = {}
        for arm in ("raw","portfolio","fallback"):
            calls = 0
            operation_ticks = 0
            for i in range(start,end):
                receipt = full_reports[i]
                program = receipt["program"]
                table = tasks[i]["table"]
                use_raw = arm=="raw" or (arm=="fallback" and receipt["withheld"])
                if not use_raw and not receipt["exact_program"]:
                    continue
                if use_raw:
                    cache = raw.release(full[i]["rows"])
                work = Counter()
                for _ in range(4):
                    for x in range(64):
                        if use_raw:
                            predicted = cache[x]
                        else:
                            f,m,r = portfolio.valid(program)
                            predicted = portfolio.readout(f,r,portfolio.measure(f,m,x,work))
                        if predicted != (table>>x & 1):
                            raise ValueError("service mismatch")
                        calls += 1
                        operation_ticks += 8
                operation_ticks += sum(work.values())
            invoice = report["invoices"][key][arm]
            if (calls,operation_ticks)!=(invoice["service_calls"],invoice["components"]["service"]):
                raise ValueError("execution invoice")
            fleet[arm] = {"correct_calls":calls,"execution_ticks":operation_ticks}
        fleets[key] = fleet
    return dict(rejections=results,services=fleets)
