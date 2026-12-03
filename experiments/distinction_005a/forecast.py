"""Execute the actual frozen expression on initial states, without private table access."""
import json
from pathlib import Path
from struct import Struct
import sys

from .investigator import OLD, count_program, inherited
from .plan import key


def forecast(journal,path):
    proposals = [json.loads(line)["submission"] for line in journal.read_text().splitlines()[2::3]]
    expressions = []
    for p in proposals:
        if p["status"]=="submitted":
            expressions.append(([(w,OLD.index(k)) for w,k in p["inherited"]],
                                [(w,(k,p["operator_table"])) for w,k in p["feature"]],p["divisor"]))
    programs = sorted({(k,t) for _,feature,_ in expressions for _,(k,t) in feature},
                      key=lambda kt:(kt[0],-1 if kt[1] is None else kt[1]))
    packet = Struct("<"+"q"*len(expressions))
    with path.open("xb") as out:
        for n in range(1,17):
            for index in range(1<<n):
                s = format(index,f"0{n}b")
                old = inherited(key(s))
                features = {(k,t):count_program(s,k,t) for k,t in programs}
                nums = [sum(w*old[j] for w,j in terms)+sum(w*features[k] for w,k in new)
                        for terms,new,_ in expressions]
                # Preserve numerators even for refuted expressions with noninteger predictions.
                out.write(packet.pack(*nums))


if __name__=="__main__":
    forecast(*map(Path,sys.argv[1:]))
