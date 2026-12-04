"""Execute each distinct frozen submission once per world with the bit-parallel interpreter."""
import json
from pathlib import Path
from struct import Struct
import sys

from experiments.distinction_005a.investigator import inherited
from experiments.distinction_005a.plan import key
from experiments.distinction_005b.execute import compile_expr, run


def forecast(journal,out):
    programs = []
    for line in journal.read_text().splitlines()[2::3]:
        terminal = json.loads(line)
        seen = set()
        for name in ("base40","extended40","base256","reference"):
            entry = terminal[name]
            if entry and entry["wire"] not in seen:
                seen.add(entry["wire"])
                programs.append(compile_expr(entry["expression"]))
    packet = Struct("<"+"q"*len(programs))
    with out.open("xb") as f:
        for n in range(1,17):
            for i in range(1<<n):
                old = inherited(key(format(i,f"0{n}b")))
                f.write(packet.pack(*(run(p,i,n,old) for p in programs)))


if __name__=="__main__":
    forecast(*map(Path,sys.argv[1:]))
