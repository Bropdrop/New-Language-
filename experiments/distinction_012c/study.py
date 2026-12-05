"""All selections are sealed before any reserved score is computed."""
from .cost import capital,service
from .planner import PRIMARY,FORKS,columns,search
from .reference import census
from .service import trial
from .wire import HERE,EVIDENCE,encode,digest,require,read,save,source


def workloads(folder):
    blocks=read(folder,"workloads.json")
    expected=read(folder,"workload-commitment.json")
    require(expected=={"blocks":36,"sha256":digest(encode(blocks))},"workload commitment")
    return blocks


def seal(folder):
    files=("workload-commitment.json","selections.json")
    return {**{name:digest((folder/name).read_bytes()) for name in files},
            "design":digest((HERE/"DESIGN.sha256").read_bytes())}


def select(folder):
    selections=[]
    sources=source()
    for block in workloads(folder):
        d,g=block["device"],block["g"]
        if g==1:
            roots={a:[[],[]] for a in PRIMARY}
        if block["rep"]==0 and g==1:
            rec=sources[d]
            rows=rec["observations"]
            pool=rec["discovery"]["proposals"]
            least=census(rows)
            features=columns(pool)
        goals=block["val"]["goals"]
        def evaluate(ids):
            return trial(rows,pool,ids,goals,least)
        base=evaluate([])
        funds=capital(rec,block,base)
        inherited=roots["mutable"]
        seeds=dict(roots)
        if g>1:
            seeds.update(reset_meta=[inherited[0],[]],reset_task=[[],inherited[1]],reset_both=[[],[]])
        arms={a:search(a,state,pool,features,funds["learning"],funds["reservation"],evaluate)
              for a,state in seeds.items()}
        selections.append({"key":[d,block["rep"],g],"validation":block["val"]["sha256"],
                           "funds":funds,"base":base,"arms":arms})
        roots={a:arms[a]["winner"] for a in PRIMARY}
    save(folder,"selections.json",selections)
    save(folder,"selection-seal.json",seal(folder))


def assess(folder):
    require(read(folder,"selection-seal.json")==seal(folder),"selection freeze")
    results=[]
    src=source()
    for block,record in zip(workloads(folder),read(folder,"selections.json"),strict=True):
        d=block["device"]
        spec=src[d]
        rows=spec["observations"]
        pool=spec["discovery"]["proposals"]
        if block["rep"]==0 and block["g"]==1:
            least=census(rows)
        goals=block["test"]["goals"]
        arms={}
        for a,s in record["arms"].items():
            vals=[trial(rows,pool,ids,goals,least) for ids in ([],s["root"][0],s["winner"][0])]
            assessment=4096+sum(service(v) for v in vals)
            funds=record["funds"]
            total=sum(funds["common"].values())+funds["learning"]+funds["assessment"]
            spent=sum(funds["common"].values())+s["spent"]+assessment
            require(assessment<=funds["assessment"] and spent<=total,"assessment exceeds budget")
            arms[a]={"empty":vals[0],"parent":vals[1],"child":vals[2],"gain":vals[1]["work"]-vals[2]["work"],
                     "assessment":assessment,"budget":total,"spent":spent,"unspent":total-spent}
        results.append({"key":record["key"],"reserved":block["test"]["sha256"],"arms":arms})
    save(folder,"assessments.json",results)


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["select","assess"])
    args=p.parse_args()
    (select if args.phase=="select" else assess)(EVIDENCE)
