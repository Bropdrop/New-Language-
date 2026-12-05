"""Stage source learning, sealed installation, and then downstream concept searches."""
from .device import Device
from .discover import learn
from .install import activate, install
from .matched import rotate
from .search import synthesize
from .wire import EVIDENCE, HERE, digest, encode, need, read, save, stamp

ARMS = ("original","learned","shift1","shift2","shift3","catalogue","learned_catalogue")


def freeze(folder):
    source = []
    for lab in range(4):
        port = Device(lab).observe
        rows = [[port(a,s) for s in range(6)] for a in range(4)]
        training = learn(rows)
        rules = training["proposals"]
        artifacts = [install(rows,rules)] + [install(rows,rotate(rules,i)) for i in (1,2,3)]
        source.append({"observations":rows,"discovery":training,"artifacts":artifacts})
    save(folder,"source.json",source)
    save(folder,"freeze.json",{"source":digest(encode(source)), "design":digest((HERE/"DESIGN.sha256").read_bytes())})


def run(folder):
    source = read(folder,"source.json")
    need(read(folder,"freeze.json")=={"source":digest(encode(source)),
         "design":digest((HERE/"DESIGN.sha256").read_bytes())},"broken source freeze")
    sessions = []
    catalogues = []
    for lab,record in enumerate(source):
        rows = record["observations"]
        goals = list(Device(lab).requests(lab))
        installed = [activate(rows,a) for a in record["artifacts"]]
        arms = {}
        tables = {}
        for arm,allowed in zip(ARMS,[None,*installed,None,installed[0]]):
            receipts = []
            if "catalogue" in arm:
                index,work = synthesize(rows,allowed=allowed)
                tables[arm] = {"index":[[list(k),v] for k,v in index.items()],"work":work}
                for g in goals:
                    receipts.append([index.get(tuple(g)),{"lookup":1}])
            else:
                for g in goals:
                    word,work = synthesize(rows,tuple(g),allowed)
                    receipts.append([word,work])
            arms[arm] = receipts
        sessions.append({"goals":goals,"arms":arms})
        catalogues.append(tables)
    save(folder,"sessions.json",sessions)
    save(folder,"catalogues.json",catalogues)
    save(folder,"seal.json",stamp(folder,("catalogues.json","sessions.json","source.json","freeze.json")))


if __name__=="__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("stage",choices=("source","targets"))
    args = p.parse_args()
    (freeze if args.stage=="source" else run)(EVIDENCE)
