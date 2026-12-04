"""Verify the archive, regenerate both proposal freezes, and independently replay all certificates."""
import argparse
import json
import resource
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from . import accounts, collect, controls, execute, verify as v

ROOT=v.HERE.parents[1]


def vm_checks(folder):
    records=[(r["submission"]["wire"],2,None) for r in v.read(folder,"source.json")]
    memories=v.read(folder,"memory.json")
    for i,block in enumerate(v.read(folder,"target.json")["blocks"]):
        for task in block:
            records.extend((r["wire"],3,memories[i]["arms"].get(arm)) for arm,r in task["arms"].items())
    cells=readouts=programs=0
    for wire,a,mem in records:
        if wire is None:
            continue
        rows,mask=v.decode(wire,a,mem)
        machine=execute.Program(wire,a,mem)
        v.check(machine.run("")==(0,mask&1),"initial configuration")
        for q,row in enumerate(rows):
            v.check((machine.mask>>q)&1==(mask>>q)&1,"executable readout")
            readouts+=1
            for letter,t in enumerate(row):
                v.check(machine.step(q,letter)==t,"executable update")
                cells+=1
        programs+=1
    return dict(programs=programs,state_letter_steps=cells,state_readouts=readouts)


def replay(runtime=None):
    archive=v.HERE/"evidence"
    for f in ("baseline.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        v.manifest(ROOT,v.HERE/f)
    timings={}
    def timed(key,fn):
        start=time.perf_counter()
        try:
            return fn()
        finally:
            timings[key]=round(time.perf_counter()-start,6)
    def assert_record(folder,name,value):
        v.check(collect.encode(value)==(folder/name).read_bytes(),name+" did not replay")
    archived=timed("independent_archive",lambda:v.audit(archive))
    assert_record(archive,"verification.json",archived)
    seed=(archive/"seed.txt").read_text().strip()
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for f in ("commitment.txt","seed.txt"):
            (folder/f).write_bytes((archive/f).read_bytes())
        timed("investigator_and_memory",lambda:collect.source_phase(seed,folder))
        collect.freeze(folder,("source.json","memory.json"),"SOURCE_FREEZE.sha256")
        timed("transfer_and_prior",lambda:collect.target_phase(seed,folder))
        collect.freeze(folder,("target.json",),"TARGET_FREEZE.sha256")
        for f in ("source.json","memory.json","target.json","SOURCE_FREEZE.sha256","TARGET_FREEZE.sha256"):
            v.check((folder/f).read_bytes()==(archive/f).read_bytes(),"changed staged result "+f)
        regenerated=timed("independent_regeneration",lambda:v.audit(folder))
        assert_record(archive,"verification.json",regenerated)
        assert_record(archive,"controls.json",controls.controls(folder))
        assert_record(archive,"costs.json",accounts.accounts(folder,regenerated))
        assert_record(archive,"vm.json",vm_checks(folder))
    if runtime is not None:
        store=dict(seconds=timings,python=sys.version,peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        runtime.write_bytes(collect.encode(store))
    print("009A verified source diagnoses, executable state programs, every target arm, refutations and both freezes.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--runtime",type=Path)
    replay(parser.parse_args().runtime)
