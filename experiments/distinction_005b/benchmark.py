"""Five matched execution timings per correct submission, after the deterministic replay."""
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter_ns

from experiments.distinction_005a.investigator import inherited
from experiments.distinction_005a.plan import key
from experiments.distinction_005a.audit import check
from .execute import compile_expr, run
from .verify import archive, read


def benchmark(d):
    tables,records = archive(d)
    report = read(d/"verification.json")
    sample = [(j*73)%32768 for j in range(1024)]
    inputs = [(i,inherited(key(format(i,"015b")))) for i in sample]
    results = []
    for i,t in enumerate(tables):
        programs = []
        expected = None
        for a,arm in enumerate(("base","extended")):
            terminal = records[2*i+a][2]
            for role in ("reference","bounded"):
                if report["reports"][i][arm][role].get("exact"):
                    programs.append((arm,role,compile_expr(terminal[role]["expression"])))
        if not programs:
            results.append(dict(table=t,checksum=None,entries=[]))
            continue
        times = {(a,r):[] for a,r,_ in programs}
        # Rotate execution order each round. Compile and obtain K outside the timed loop.
        for k in range(5):
            for a,r,p in programs[k%len(programs):]+programs[:k%len(programs)]:
                start = perf_counter_ns()
                checksum = sum(run(p,x,15,old)//p[-1] for x,old in inputs)
                times[a,r].append(perf_counter_ns()-start)
                if expected is None:
                    expected = checksum
                check(checksum==expected,"paired benchmark checksum")
        results.append(dict(table=t,checksum=expected,entries=[dict(arm=a,role=r,elapsed_ns=ts,median_ns=median(ts))
                                                               for (a,r),ts in times.items()]))
    return dict(platform=platform.platform(),python=platform.python_version(),length=15,states=1024,
                rounds=5,results=results)


if __name__=="__main__":
    print(json.dumps(benchmark(Path(sys.argv[1])),indent=2))
