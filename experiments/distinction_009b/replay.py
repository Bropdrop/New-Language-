"""Verify immutable files; regenerate both stages and compare every numerical record."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from . import broker, controls, verify

HERE=verify.HERE
ROOT=HERE.parents[1]


def unpack_frozen(destination):
    """Reconstruct the committed acquisition packages independently of the current Python files."""
    fixed = {}
    for manifest in (HERE/"DESIGN.sha256", HERE/"layout/DESIGN.sha256"):
        for line in manifest.read_text().splitlines():
            digest, name = line.split("  ",1)
            fixed[name] = digest
    with ZipFile(HERE/"frozen-design.zip") as archive:
        verify.require(sorted(archive.namelist())==sorted(fixed),"incorrect frozen package contents")
        for name, digest in fixed.items():
            raw=archive.read(name)
            verify.require(sha256(raw).hexdigest()==digest,"changed frozen bytes "+name)
            active=(ROOT/name).read_bytes()
            display=raw.rstrip(b"\n")+b"\n" if name.endswith(".py") else raw
            verify.require(active==display,"readable source differs from frozen code "+name)
            target=destination/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)


def replay(runtime=None):
    stored=HERE/"evidence"
    for name in ("baseline.sha256","PACKET.sha256","SOURCE.sha256","EVIDENCE.sha256"):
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
        snapshot=folder/"snapshot"
        unpack_frozen(snapshot)
        def frozen(module,*args):
            subprocess.run([sys.executable,"-E","-s","-S","-B","-m","experiments.distinction_009b."+module,*args],
                           cwd=snapshot,env={},check=True,timeout=240)
        timed("source_construction",lambda:frozen("broker","source",folder))
        timed("graph_fitting",lambda:frozen("broker","target",folder,"--seed",folder/"seed.txt"))
        timed("layout_selection",lambda:frozen("layout.stage",folder))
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
