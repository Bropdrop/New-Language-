"""Verify immutable files; regenerate both stages and compare every numerical record."""
import argparse
import json
from pathlib import Path
import resource
import time
from tempfile import TemporaryDirectory

from . import broker, controls, verify
from .layout import stage

HERE=verify.HERE
ROOT=HERE.parents[1]


def replay(runtime=None):
    stored=HERE/"evidence"
    for name in ("baseline.sha256","DESIGN.sha256","layout/DESIGN.sha256","PACKET.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        verify.manifest(ROOT,HERE/name)
    times={}
    def timed(name,fn):
        start=time.perf_counter()
        try:
            return fn()
        finally:
            times[name]=round(time.perf_counter()-start,6)
    def cases(folder):
        data=verify.audit(folder)
        data["controls.json"]=controls.run(folder)
        for name,value in data.items():
            verify.require(broker.encode(value)==(stored/name).read_bytes(),"incorrect "+name)
    timed("archived_certificates",lambda:cases(stored))
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        for f in ("seed.txt","commitment.txt","layout-seed.txt","layout-commitment.txt"):
            (folder/f).write_bytes((stored/f).read_bytes())
        timed("source_construction",lambda:broker.source_phase(folder))
        timed("graph_fitting",lambda:broker.target_phase(folder,(folder/"seed.txt").read_text().strip()))
        timed("layout_selection",lambda:stage.phase(folder))
        for f in ("sources.json","memory.json","source.sha256","graphs.json","target.sha256","layouts.json","layout.sha256"):
            verify.require((folder/f).read_bytes()==(stored/f).read_bytes(),"regeneration mismatch "+f)
        timed("regenerated_certificates",lambda:cases(folder))
    if runtime:
        report=dict(seconds=times,parent_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    largest_child_peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        runtime.write_text(json.dumps(report,indent=2)+"\n")
    print("009B passed both source censuses, every frozen graph arm, fresh layout transfer and adverse controls.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--runtime",type=Path)
    replay(parser.parse_args().runtime)

