"""Posted prices fixed before evaluation. Inputs to the learning quota are public."""
from .wire import HERE,ROOT,encode

PLANSLOT=256
CERTSLOT=512
MAX_PROOF=756


def service(result):
    return CERTSLOT+len(result["words"])+2*(result["work"]+result["proof"])


def limit(work,n):
    return CERTSLOT+n+2*(work+MAX_PROOF)


def planning(pool,nodes):
    return PLANSLOT+2*(1+nodes+8*(len(pool)+1))


def capital(record,block,base):
    lines=(HERE/"DESIGN.sha256").read_text().splitlines()
    image=sum((ROOT/line.split("  ",1)[1]).stat().st_size for line in lines)
    source=HERE.parent/"distinction_012a/evidence/source.json"
    alloc=0
    for split,n in (("val",3),("test",6)):
        draws=block[split]["draws"]
        alloc+=7*sum(draws)+36*sum(draws[:n])
    fixed={"image":image,"archive_and_workload_bytes":source.stat().st_size+(HERE/"evidence/workloads.json").stat().st_size,
           "source_bytes":len(encode(record)),"administration":4096,"source_observations":72,
           "source_trace_and_check":2*sum(record["discovery"]["work"].values()),
           "goal_observations":12*18,"allocation":alloc,"rank_features":87*len(record["discovery"]["proposals"]),
           "independent_census":sum(4**k*(1+6*k) for k in range(7)),"base_certificate":service(base)}
    reservation=limit(base["work"]+base["retained"],4)
    return {"common":fixed,"learning":8*(reservation+2048),"reservation":reservation,
            "assessment":4096+3*limit(8*(7*5460+2*5461+1365),8)}
