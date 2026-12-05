"""Prepaid services. A validated complete domain index has no dependence on reserved goals."""
from collections import Counter
from math import perm
from .kernel import binary,catalogue,index,instantiate
from .reference import certify,enumerate_raw
from .wire import HERE,ROOT,digest,enc,need

TARGET_CAP=2_000_000
SOURCE_CAP=1_000_000
INDEX={3:20_000,4:80_000}


class Denied(Exception):
    pass


class Wallet:
    def __init__(self,cap,bill=None):
        self.cap=cap
        self.bill=Counter(bill or {})
        self.spent=sum(self.bill.values())
        need(self.spent<=cap,"unfunded ancestry")

    def reserve(self,n,kind):
        if self.spent+n>self.cap:
            raise Denied(kind)
        self.bill[kind]+=n
        self.spent+=n

    def settle(self,maximum,actual,kind):
        need(0<=actual<=maximum,"service exceeded quote")
        self.bill[kind]-=maximum-actual
        self.spent-=maximum-actual


def common(rec):
    image=sum((ROOT/l[66:]).stat().st_size for l in (HERE/"DESIGN.sha256").read_text().splitlines())
    draws=goals=0
    for split in ("cal","train","val","test"):
        if split in rec:
            n=len(rec[split]["goals"])
            goals+=n
            draws+=sum((43 if i<3*n//4 else 7)*a for i,a in enumerate(rec[split]["draws"]))
    return {"image_bytes":image,"device_and_workload_bytes":len(enc(rec)),"acquisition":72+18*goals+draws,
            "raw_census":sum(4**k*(1+6*k) for k in range(7)),"admin_slots":16_384}


def price(count,sweep,proof):
    return 2048+40*count+2*(sweep+proof)


def scores(times,miss,goals):
    return sum(times.get(tuple(v),(None,miss))[1] for v in goals)


class Services:
    def __init__(self,rows,store):
        self.rows=rows
        self.raw,self.least=enumerate_raw(rows)
        self.store=store

    def indexed(self,wallet,depth):
        wallet.reserve(INDEX[depth],"index"+str(depth))
        return index(self.rows,depth)

    def instance(self,wallet,short,tmpl):
        x,y=tmpl.split("/")
        assignments=perm(4,len(set(x+y)))
        quote=512+2*assignments*(6*(1+len(x)+len(y))+4*len(short)+16)
        wallet.reserve(quote,"template_binding")
        return instantiate(self.rows,short,tmpl)

    def certified(self,wallet,rules,batch,base=None):
        count=len(self.least)
        proof_bound=sum(6*(1+len(a)+len(b))+340 for a,b in rules)
        bound=(7*5460+2*5461) if base is None else base["sweep"]+count
        maximum=price(count,bound,proof_bound)
        wallet.reserve(maximum,"certificates")
        times,miss,proof=catalogue(self.rows,rules)
        alt=certify(self.raw,self.least,rules)
        need((times,miss,proof)==alt,"independent index mismatch")
        blob=binary(times,miss)
        sha=digest(blob)
        (self.store/sha).write_bytes(blob)
        actual=price(count,miss,proof)
        wallet.settle(maximum,actual,"certificates")
        return {"rules":rules,"size":count,"sweep":miss,"proof":proof,"table":sha,"price":actual,
                "work":scores(times,miss,batch)}


def prepare(rec,services,cap):
    wallet=Wallet(cap,common(rec))
    short,_=services.indexed(wallet,3)
    cal=rec["cal"]["goals"]
    empty=services.certified(wallet,[],cal)
    option=services.certified(wallet,short[:1],cal,empty) if short else None
    root=option if option and option["work"]<empty["work"] else empty
    return {"short":short,"empty":empty,"option":option,"root":root,"common_bill":dict(wallet.bill)}
