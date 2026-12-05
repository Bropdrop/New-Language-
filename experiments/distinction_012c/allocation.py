"""Allocate all three workloads without importing any policy, fitness or meta evaluator."""
from .wire import EVIDENCE,digest,encode,save,source


def allocate(folder):
    blocks=[]
    for d,record in enumerate(source()):
        rows=record["observations"]
        seen=set()
        for rep in range(3):
            for g in (1,2,3):
                item={"device":d,"rep":rep,"g":g}
                for split,counts in (("val",(3,1)),("test",(6,2))):
                    goals=[]
                    tries=[]
                    for kind,n in zip(("word","raw"),counts):
                        for slot in range(n):
                            for retry in range(1024):
                                prefix=f"012C-v1/{d}/{rep}/{g}/{split}/{kind}/{slot}/{retry}/"
                                mod=4 if kind=="word" else 6
                                xs=[int(digest((prefix+str(j)).encode()),16)%mod for j in range(6)]
                                if kind=="word":
                                    target=list(range(6))
                                    for a in xs:
                                        target=[rows[a][s] for s in target]
                                else:
                                    target=xs
                                if tuple(target) not in seen:
                                    seen.add(tuple(target))
                                    goals.append(target)
                                    tries.append(retry+1)
                                    break
                            else:
                                raise ValueError("allocation limit")
                    item[split]={"goals":goals,"draws":tries,"sha256":digest(encode(goals))}
                blocks.append(item)
    save(folder,"workloads.json",blocks)
    save(folder,"workload-commitment.json",{"sha256":digest(encode(blocks)),"blocks":len(blocks)})


if __name__=="__main__":
    allocate(EVIDENCE)
