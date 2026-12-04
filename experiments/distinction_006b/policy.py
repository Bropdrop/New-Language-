"""Online sender. decide() has no table, current observations, pool, or horizon."""
from experiments.distinction_006a.learner import catalogue, definition_bits, observed, program_bits


class Sender:
    def __init__(self,library):
        self.library = library
        self.base,self.base_edges = catalogue()
        self.ext,self.ext_edges = catalogue(library)
        self.fee = definition_bits(library)-definition_bits(())
        self.installed = False
        self.past_savings = 0
        self.pending = None

    def decide(self):
        if self.pending is not None:
            raise ValueError("pending decision")
        buy = not self.installed and self.past_savings>=self.fee
        if buy:
            self.installed = True
        self.pending = dict(install=buy,active=self.installed,past_savings=self.past_savings)
        return self.pending.copy()

    def submit(self,replies):
        if self.pending is None:
            raise ValueError("decision required before labels")
        target = observed(replies)
        if target not in self.base or target not in self.ext:
            raise ValueError("target outside priced grammar")
        base,ext = self.base[target],self.ext[target]
        base_bits,ext_bits = program_bits(len(base)),program_bits(len(ext))
        self.past_savings += base_bits-ext_bits
        active = self.pending["active"]
        self.pending = None
        return dict(program=list(ext if active else base),base_bits=base_bits,ext_bits=ext_bits,
                    program_bits=ext_bits if active else base_bits)


def serve():
    import json
    import sys
    def send(obj):
        print(json.dumps(obj,separators=(",",":")),flush=True)
    source = json.loads(sys.stdin.readline())
    sender = Sender(source["library"])
    send(dict(base_edges=sender.base_edges,ext_edges=sender.ext_edges))
    for line in sys.stdin:
        msg = json.loads(line)
        if msg=="next":
            send(sender.decide())
        elif isinstance(msg,list):
            send(sender.submit(msg))
        else:
            raise ValueError("unknown message")


if __name__=="__main__":
    serve()
