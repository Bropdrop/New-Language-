"""Offline implementation of the trusted current-version registry and immutable image measurement."""
from pathlib import Path
from .authority import validate
from .wire import parse, sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUTS = sorted([f"experiments/distinction_{s}" for s in (
    "007b/learner.py","007b/world.py","007b/evidence/design.json","007c/governor.py","007c/prices.py",
    "007d/adaptive.py","007d/economics.py","007e/price_only.py","008a/bounds.py","008a/permit.py",
    "008a/THEOREM.md","008a/evidence/permit.json","008b/PROTOCOL.md","008b/wire.py","008b/host.py","008b/registry.py",
    "008b/authority.py","008b/issuer.py","008b/edge.py")])


def inventory():
    return "".join(sha256((ROOT/f).read_bytes()).hexdigest()+"  "+f+"\n" for f in INPUTS).encode()


class Registry:
    def __init__(self,image):
        self.image = image
        self.epoch = 0
        self.entries = {}

    def retire(self):
        retired = [len(self.entries),sum(len(live)+len(packet)+len(reply) for live,packet,reply in self.entries.values())]
        self.entries.clear()
        return retired

    def advance(self,epoch):
        if epoch<=self.epoch:
            raise ValueError("generation rollback")
        retired = self.retire()
        self.epoch = epoch
        return retired

    def publish(self,live,packet):
        epoch,_,_,_,_,image,_ = parse(live)
        if (epoch,image)!=(self.epoch,self.image):
            raise ValueError("inactive contract")
        key = sha256(live).digest()
        if key in self.entries:
            raise ValueError("duplicate publication")
        steps = validate(live,packet)
        self.entries[key] = (live,packet,key+sha256(packet).digest())
        return steps

    def resolve(self,live):
        record = self.entries.get(sha256(live).digest())
        return record[1:] if record is not None and record[0]==live else (b"",b"")
