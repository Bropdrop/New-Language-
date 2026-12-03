"""Execute frozen submissions with a shared bit-parallel interpreter and measured K supplied."""
import json
from pathlib import Path
from struct import Struct
import sys

from experiments.distinction_005a.investigator import OLD, inherited
from experiments.distinction_005a.plan import key


def expressions(journal):
    result = []
    for line in journal.read_text().splitlines()[2::3]:
        fields = json.loads(line)
        for role in ("reference","bounded"):
            t = fields[role]
            if t is not None:
                result.append(t["expression"])
    return result


def compile_expr(p):
    return ([(w,OLD.index(k)) for w,k in p["inherited"]],p["feature"],p["operator_table"],p["divisor"])


def run(compiled,word,n,old):
    terms,features,table,d = compiled
    total = sum(w*old[j] for w,j in terms)
    mask = (1<<n)-1
    for w,path in features:
        a = word
        for op in path:
            if op=="S":
                a = ((a<<1)&mask)|(a>>(n-1))
            elif op=="X":
                a ^= word
            else:
                # Generic bit-sliced four-bit lookup, including the definition dispatch.
                parts = (~a & ~word,a & ~word,~a & word,a & word)
                a = 0
                for i,bits in enumerate(parts):
                    if table>>i&1:
                        a |= bits
                a &= mask
        total += w*a.bit_count()
    return total


def execute(journal,out):
    programs = [compile_expr(p) for p in expressions(journal)]
    record = Struct("<"+"q"*len(programs))
    with out.open("xb") as f:
        for n in range(1,17):
            for i in range(1<<n):
                old = inherited(key(format(i,f"0{n}b")))
                f.write(record.pack(*(run(p,i,n,old) for p in programs)))


if __name__=="__main__":
    execute(*map(Path,sys.argv[1:]))
