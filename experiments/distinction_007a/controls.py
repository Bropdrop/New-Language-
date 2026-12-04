"""Exercise the actual interactive pipe and verify adverse cases using independent scalar semantics."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_006c.wire import digest, encoded, read, require
from .audit import HERE, audit, catalog, dictionaries
from .evaluate import execute, trace


def leaves(node,facts=()):
    if "ask" not in node:
        yield node,facts
        return
    for y,child in enumerate(node["answers"]):
        yield from leaves(child,facts+((node["ask"],y),))


def checks():
    lib = dictionaries(0)["learned"]
    reference = audit(lib,"joint_stop")
    with TemporaryDirectory() as tmp:
        bundle = Path(tmp)/"bundle"
        subprocess.run([sys.executable,"-m","experiments.distinction_007a.session","--export",str(bundle)],check=True)
        require({p.name for p in bundle.iterdir()}=={"policy.json","runtime.py"},"unexpected exported data")
        require(digest(read(bundle/"policy.json"))==digest(reference),"portable artifact mismatch")
        command = [sys.executable,"-I","-S","-B","runtime.py","policy.json"]
        target = 4  # Existing public 006B worked example. Only the broker has this value.
        with subprocess.Popen(command,cwd=bundle,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
            seen = []
            while True:
                msg = json.loads(child.stdout.readline())
                if "result" in msg:
                    break
                q = msg["ask"]
                require(type(q) is int and 0<=q<16 and q not in [a for a,_ in seen] and len(seen)<8,
                        "invalid observation request")
                y = (target>>q)&1
                seen.append([q,y])
                child.stdin.write(str(y)+"\n")
                child.stdin.flush()
            child.stdin.close()
            require(child.wait(timeout=10)==0,"investigator failed")
        independent = trace(reference,target)
        require(seen==[[r["ask"],r["label"]] for r in independent["observations"]] and msg["transcript"]==seen
                and encoded(msg["result"])==encoded(independent["result"]),"interactive replay differs")
        for invalid in ("", "2\n", '{"table":4}\n'):
            failed = subprocess.run(command,cwd=bundle,input=invalid,text=True,capture_output=True,timeout=10)
            require(failed.returncode!=0 and "expected exactly one binary reply" in failed.stderr,"bad reply accepted")
    # Use the fixed restart grammar for these counterexamples to a certification claim.
    adverse = audit((),"fixed")
    records = list(leaves(adverse["policy"]["root"]))
    single,facts = next((node,facts) for node,facts in records if node["candidates"]==1)
    predicted,_ = execute((),tuple(single["program"]))
    alt = single["unrestricted_alternative"]
    require(alt not in catalog(())[0] and trace(adverse,predicted)==trace(adverse,alt)
            and single["status"]=="conditional_singleton","misspecification control")
    amb,observations = next((node,facts) for node,facts in records if node["candidates"]>1)
    challenger,q = amb["challenger"]
    a,_ = execute((),tuple(amb["program"]))
    b,_ = execute((),tuple(challenger))
    require(trace(adverse,a)==trace(adverse,b) and ((a^b)>>q)&1,"ambiguous claim")
    excluded,observed = next((node,facts) for node,facts in records if not node["candidates"])
    core = excluded["core"]
    def matches(t,statements):
        return all((t>>q)&1==v for q,v in statements)
    funcs = catalog(())[0]
    require(not any(matches(t,core) for t in funcs) and all(any(matches(t,core[:j]+core[j+1:]) for t in funcs)
            for j in range(len(core))),"false exclusion")
    altered = deepcopy(reference)
    altered["policy"]["root"]["ask"] ^= 1
    require(digest(altered)!=read(HERE/"evidence"/"freeze.json")["checkpoints"][0]["learned"]["joint_stop"],
            "altered query accepted")
    return dict(portable_trace=independent,invalid_input_rejections=3,altered_query="freeze mismatch",
                wrong_singleton=dict(program_table=predicted,outside_table=alt,transcript=facts),
                indistinguishable_programs=dict(first=a,second=b,disagreement=q,transcript=observations),
                excluded_grammar=dict(core=core,transcript=observed),
                experimental_model_calls=0,paid_inference_calls=0)
