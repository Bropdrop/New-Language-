from .wire import EVID,SEED,digest,enc,save


def number(*args):
    return int(digest("/".join(map(str,(SEED,*args))).encode()),16)


def allocate(folder):
    cohort={}
    for stage,size in (("source",8),("target",12)):
        devices=[]
        for i in range(size):
            rows=[]
            for a in range(4):
                cells=[number(stage,i,"cell",a,s) for s in range(6)]
                rows.append(sorted(range(6),key=cells.__getitem__) if i%2==0 else [c%6 for c in cells])
            rec={"id":i,"rows":rows}
            seen=set()
            batches=[("cal",3),("train",6)] if stage=="source" else [("cal",3),("val",3),("test",6)]
            for split,count in batches:
                goals=[]
                draws=[]
                repeats=0
                for kind,n in (("word",count),("raw",count//3)):
                    for slot in range(n):
                        for retry in range(256):
                            v=[number(stage,i,split,kind,slot,retry,k) for k in range(6)]
                            if kind=="word":
                                goal=list(range(6))
                                for a in v:
                                    goal=[rows[a%4][s] for s in goal]
                            else:
                                goal=[x%6 for x in v]
                            if tuple(goal) not in seen or retry==255:
                                break
                        repeats+=int(tuple(goal) in seen)
                        seen.add(tuple(goal))
                        goals.append(goal)
                        draws.append(retry+1)
                rec[split]=dict(goals=goals,draws=draws,repeats=repeats)
            devices.append(rec)
        cohort[stage]=devices
    save(folder,"cohort.json",cohort)
    save(folder,"allocation.json",{"devices":[8,12],"sha256":digest(enc(cohort))})


if __name__=="__main__":
    allocate(EVID)
