"""Freeze the public schedule, serve live registries, then send each site its assigned tasks."""
import json
import subprocess
import sys
from experiments.distinction_007b import experiment as base
from experiments.distinction_007c.collect import archived
from experiments.distinction_008a.run import PROFILES, draws, encode
from . import issuer
from .edge import dispatch
from .registry import HERE, Registry, inventory
from .wire import CYCLE, contract, parse, sha256

OLD = HERE.parent/"distinction_008a/evidence"


class Fleet:
    def __init__(self):
        self.image = sha256(inventory()).digest()
        self.registry = Registry(self.image)
        design = json.loads((HERE.parent/"distinction_007b/evidence/design.json").read_bytes())
        self.general = sorted(design["target"])
        self.restricted = sorted(r[0] for r in json.loads((OLD/"permit.json").read_bytes())["rows"])

    def visit(self,i,uncached=False):
        epoch = 1+i//128
        registry = self.registry
        self.retired = [0,0]
        if registry.epoch!=epoch:
            self.retired = registry.advance(epoch)
        elif uncached:
            self.retired = registry.retire()
        locked,price = CYCLE[i%4]
        support = (self.restricted if epoch==1 else self.restricted[:-1]) if locked else self.general
        live = contract(epoch,locked,price,support,self.image)
        packet,reply = registry.resolve(live)
        miss = not reply
        steps = 0
        if miss:
            packet = issuer.issue(live)
            steps = registry.publish(live,packet)
            packet,reply = registry.resolve(live)
        return live,packet,reply,miss,steps


def freeze(folder):
    fleet = Fleet()
    packages,visits = {},[]
    for i in range(256):
        live,packet,reply,miss,steps = fleet.visit(i)
        pin = reply.hex()
        if miss:
            packages[pin] = {"contract":live.hex(),"proof":packet.hex(),"checked_steps":steps}
        action,ok = dispatch(live,packet,reply)
        if not ok:
            raise ValueError("invalid published certificate")
        visits.append([pin,miss,action])
    (folder/"image.sha256").write_bytes(inventory())
    (folder/"schedule.json").write_bytes(encode({"packages":packages,"visits":visits}))


def deploy(mode,live,packet,reply,target_line):
    header = len(live).to_bytes(2,"big")+live+reply+packet
    with subprocess.Popen([sys.executable,"-m","experiments.distinction_008b.host",mode],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        try:
            child.stdin.write(header)
            child.stdin.flush()
            launch = json.loads(child.stdout.readline())
            out,_ = child.communicate(target_line.encode())
            if child.returncode:
                raise ValueError("deployment failed")
            return [launch,json.loads(out)]
        finally:
            if child.poll() is None:
                child.kill()


def collect(folder):
    seed = (folder/"seed.txt").read_text().strip()
    if len(bytes.fromhex(seed))!=32:
        raise ValueError("allocation seed")
    _,_,_,weights = base.public()
    shared,fresh = Fleet(),Fleet()
    plan = json.loads((folder/"schedule.json").read_bytes())
    records = []
    for i,(expected,miss,choice) in enumerate(plan["visits"]):
        live,packet,reply,created,steps = shared.visit(i)
        new,pkt,pin,reissued,checked = fresh.visit(i,uncached=True)
        if ((live,packet,reply)!=(new,pkt,pin) or not reissued or (reply.hex(),created)!=(expected,miss)
                or dispatch(new,pkt,pin)!=(choice,True)):
            raise ValueError("deployment differs from freeze or uncached reference")
        profile = PROFILES[(i//4)%len(PROFILES)]
        support = list(parse(live)[-1])
        future = draws(seed,i,{"profile":profile,"h":96,"n":1},support,weights)
        records.append({"shared":deploy("shared",live,packet,reply,future),
                        "price":deploy("price",live,b"",b"",future),
                        "semantic_steps":[steps,checked],"pin":reply.hex(),"published":[created,reissued],
                        "retired":[shared.retired,fresh.retired],"delivered_bytes":len(packet)+len(reply)})
    (folder/"shutdown.json").write_bytes(encode([shared.registry.retire(),fresh.registry.retire()]))
    (folder/"sessions.json.gz").write_bytes(archived(records))
