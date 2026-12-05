"""A sealed development census; hidden assignment IDs route brokers and never enter planning."""
from .certify import rebuild, check_panel
from .gate import check
from .instrument import Instrument
from .pricing import invoice
from .service import serve
from .wire import need, read, put, stamp


def execute(folder):
    need(stamp(folder)==read(folder,"freeze.json"),"unsealed model or tree")
    model=read(folder,"model.json")
    model_checks=rebuild(model)
    invoices={}
    proofs={}
    for d in (1,3):
        panels=read(folder,f"plans{d}.json")
        need(len(panels)==24,"plan scope")
        checked={k:check_panel(model,k,p,d) for k,p in panels.items()}
        proofs[str(d)]=checked
        records=[]
        for hidden,world in enumerate(model["worlds"]):
            for req in ("bridge","dispatch","zero","order"):
                for perm in ("open","masked"):
                    for anchored in (False,True):
                        broker=Instrument(world,perm,d)
                        receipt=serve(model,panels,req,perm,anchored,broker)
                        entry=[hidden,req,perm,anchored,receipt]
                        records.append([entry,check(model,panels,entry,d)])
        put(folder,f"sessions{d}.json",records)
        for matched in (False,True):
            for count in (1,100):
                key=f"{d}/"+("matched" if matched else "all")+f"/{count}"
                invoices[key]=invoice(model,panels,model_checks,checked,records,d,count,matched)
    put(folder,"proof_work.json",dict(model=model_checks,plans=proofs))
    put(folder,"invoices.json",invoices)
