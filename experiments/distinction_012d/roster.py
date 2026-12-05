"""Verify every allocation draw directly against its public address and the starting census."""
from hashlib import sha256
from .wire import HERE,read,need
from .reference import execute


def verify_roster(cohort):
    prefix = b"012D-v1/6d34638af4c3e12c10988359514335a5f9681f2b/"
    def key(fields):
        msg = "/".join(map(str,fields)).encode()
        return int.from_bytes(sha256(prefix+msg).digest(),"big")

    old = read(HERE.parent/"distinction_012a/evidence","source.json")
    devices = {tuple(map(tuple,d["observations"])) for d in old}
    need(set(cohort)=={"source","target"},"cohort names")
    for name, count in (("source",8),("target",12)):
        need(len(cohort[name])==count,"roster size")
        for i,d in enumerate(cohort[name]):
            rows = d["rows"]
            need(i==d["id"] and len(rows)==4,"device reorder")
            for a,row in enumerate(rows):
                values = [key((name,i,"cell",a,s)) for s in range(6)]
                expected = ([s for _,s in sorted(zip(values,range(6)))] if i%2==0 else [x%6 for x in values])
                need(row==expected,"allocation cells")
            table = tuple(map(tuple,rows))
            need(table not in devices,"reused device")
            devices.add(table)
            seen = set()
            spec = [["cal",3]] + ([["train",6]] if name=="source" else [["val",3],["test",6]])
            need(set(d)=={"id","rows",*(s for s,_ in spec)},"split roster")
            for split,k in spec:
                batch = d[split]
                need(len(batch["goals"])==len(batch["draws"])==k+k//3,"goal roster")
                repeats = 0
                for j,(goal,attempts) in enumerate(zip(batch["goals"],batch["draws"])):
                    word = j<k
                    need(1<=attempts<=256,"draw cap")
                    for t in range(attempts):
                        fields = (name,i,split,"word" if word else "raw",j if word else j-k,t)
                        cells = [key((*fields,c)) for c in range(6)]
                        v = (execute(rows,"".join(str(x%4) for x in cells)) if word else tuple(x%6 for x in cells))
                        if t+1<attempts:
                            need(v in seen,"discarded unscreened draw")
                    need(list(v)==goal and (v not in seen or attempts==256),"changed or repeated goal")
                    repeats += v in seen
                    seen.add(v)
                need(repeats==batch["repeats"],"unreported repeat")
