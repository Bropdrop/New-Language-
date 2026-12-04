"""Stage certified work in the commissioned tree between two separate protected commits."""
import json
import subprocess
import sys
from experiments.distinction_008a.run import encode
from experiments.distinction_008c.statements import ZERO,digest
from .receipt import consume


def execute(root,live,packet,targets,active):
    header = len(live).to_bytes(2,"big")+live+digest(live)+digest(packet)+packet
    with subprocess.Popen([sys.executable,"-E","-s","-B","-m","experiments.distinction_008b.host","shared"],
                          cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        try:
            child.stdin.write(header)
            child.stdin.flush()
            launch = json.loads(child.stdout.readline())
            if launch!=dict(accepted=True,adaptive=active,optional_loaded=active,derivation_loaded=False):
                raise ValueError("incorrect protected backend")
            out,_ = child.communicate(encode(targets))
            if child.returncode:
                raise ValueError("backend interrupted")
            return json.loads(out)
        finally:
            if child.poll() is None:
                child.kill()


def serve(gate,job,live,packet,grant,stage):
    opened = gate.protect(job,live,packet,grant)
    active = consume(opened,gate.compact,gate.receipt_public,job,1,grant)
    trace = stage(active)
    result = digest(encode(trace))
    closed = gate.protect(job,live,packet,grant,result)
    if consume(closed,gate.compact,gate.receipt_public,job,2,grant,result)!=active:
        raise ValueError("inconsistent release")
    return opened,closed,trace
