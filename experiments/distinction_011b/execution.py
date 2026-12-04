"""Live symbolic deployment and finite batch evaluation with a shared-prefix cache."""
from . import adapters, catalogue, machine


def scalar(memory,width,word):
    kind,arg = memory
    if kind=="fold":
        return machine.fold(arg,width,word)
    if kind=="macro":
        return catalogue.scalar(arg,width,word)
    if kind=="cache":
        return arg[(word&15)|1]
    raise ValueError("unknown memory")


def profile(memory,task,width):
    # Integer address j is a low-first word. At layer k, j+2**k appends a one.
    limit = width//2 if task=="queues" else width
    kind,arg = memory
    vals = bytes([arg[0]]) if kind=="fold" else bytes([0])
    legal = bytes([1])
    work = 0
    for k in range(1,limit+1):
        if kind=="fold":
            tables = [bytes(machine.step(arg[1:],v,b) for v in range(32))+bytes(224) for b in (0,1)]
            vals = vals.translate(tables[0]) + vals.translate(tables[1])
            work += 64 + len(vals)
        else:
            vals = bytes(scalar(memory,k,x) for x in range(1<<k))
            work += len(vals)
        if task=="brackets":
            threshold = bytes(int(2*v==k if k==width else 2*v>=k) for v in range(256))
            level = vals.translate(threshold)
            legal = bytes(a & b for a,b in zip(legal*2,level))
            work += 256 + 2*len(vals)
    if task=="brackets":
        return legal,work
    bank = bytes(int(v<=width//4) for v in vals)
    empty = bytes(len(bank))
    return b"".join(bank if y else empty for y in bank),work+len(bank)+(1<<width)


def service(memory,task,width,x):
    # Word operations are proxy units. Count every scalar evaluation and pin scan.
    work = 4 if task=="queues" else 1
    def counted(k,word):
        nonlocal work
        if task == "brackets":
            work += 3
        kind,arg = memory
        work += 1 + (k*(1+(arg[1]!=-1)) if kind=="fold" else
                     min(4,k)+1 if kind=="cache" else k)
        return scalar(memory,k,word)
    y = adapters.predict(task,width,x,counted)
    return y,work
