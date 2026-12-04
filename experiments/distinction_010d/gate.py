"""Lean deployment checker. Its receipt argument comes from the observation service."""
from itertools import combinations


def need(test,reason):
    if not test:
        raise ValueError(reason)


def number(x,limit):
    return type(x) is int and 0<=x<limit


def receipt_labels(receipt,work):
    need(type(receipt) is list and len(receipt)<=16,"invalid receipt")
    labels={}
    for x,y in receipt:
        need(number(x,16) and number(y,2) and x not in labels,"invalid or duplicate observation")
        labels[x]=y
        work["receipt_entries"]+=1
    return labels


def parse(p):
    need(type(p) is dict,"malformed program")
    s=p.get("sensors")
    need(type(s) is list and len(s)<=2 and all(number(m,4) and m>0 for m in s)
         and len(set(s))==len(s),"invalid hidden basis")
    n=2+len(s)
    mode=p.get("mode")
    if mode=="poly":
        need(set(p)=={"sensors","mode","terms"},"invalid polynomial fields")
        terms=p["terms"]
        need(type(terms) is list and len(terms)<=16 and all(number(t,1<<n) and t.bit_count()<=3 for t in terms)
             and terms==sorted(set(terms)),"invalid cubic program")
    else:
        fields={"sensors","mode","residual"}
        if mode=="product":
            fields.add("args")
            args=p.get("args")
            need(type(args) is list and len(args)==2 and all(number(m,1<<n) for m in args),"invalid call")
        need(mode in ("affine","product") and set(p)==fields and number(p["residual"],2<<n),"invalid instruction")
    return n


def run(p,x,work):
    z=x%4
    for i,m in enumerate(p["sensors"]):
        z|=(((x//4)&m).bit_count()%2)<<(2+i)
        work["sensor_bit_visits"]+=m.bit_count()
    if p["mode"]=="poly":
        work["term_visits"]+=len(p["terms"])
        work["literal_visits"]+=sum(t.bit_count() for t in p["terms"])
        return sum(z&t==t for t in p["terms"])%2
    y=((1+2*z)&p["residual"]).bit_count()%2
    work["affine_bit_slots"]+=3+len(p["sensors"])
    if p["mode"]=="product":
        u,v=p["args"]
        y^=((u&z).bit_count()*(v&z).bit_count())%2
        work["product_and_inputs"]+=1+2*(2+len(p["sensors"]))
    return y


def wire_bits(p):
    n=parse(p)
    # two-bit sensor count, two per mask, two-bit opcode
    header=4+2*len(p["sensors"])
    if p["mode"]=="poly":
        return header+5+n*len(p["terms"])
    return header+n+1+(2*n if p["mode"]=="product" else 0)


def odd_face(rows,k,ys,work):
    need(type(rows) is list and len(rows)==2**k and all(number(r,16) and r in ys for r in rows),"face coverage")
    lo,hi=15,0
    for x in rows:
        lo &= x
        hi |= x
    need(len(set(rows))==len(rows) and (hi^lo).bit_count()==k and sum(ys[x] for x in rows)%2==1,"false odd face")
    work["face_checks"]+=4*len(rows)


def check_certificate(d,ys,work):
    p=d["program"]
    parse(p)
    s=p["sensors"]
    seen=set()
    pairs=d.get("hidden")
    need(type(pairs) is list and len(pairs)==(0,1,3)[len(s)],"hidden proof size")
    for x,y in pairs:
        need(number(x,16) and number(y,16) and x in ys and y in ys and x%4==y%4 and ys[x]!=ys[y],"false hidden contrast")
        seen.add(x^y)
        work["hidden_pair_checks"]+=5
    need(len(s)<2 or seen=={4,8,12},"missing hidden direction")
    op=d.get("nonlinearity")
    if p["mode"]=="affine":
        need(op is None,"spurious operation claim")
    elif p["mode"]=="product":
        need(isinstance(op,dict) and set(op)=={"square"},"missing square")
        odd_face(op["square"],2,ys,work)
    elif isinstance(op,dict) and set(op)=={"cube"}:
        odd_face(op["cube"],3,ys,work)
    else:
        needed={0,1,2,4,8,3,5,9,6,10,12}
        need(isinstance(op,dict) and set(op)=={"polar"} and len(op["polar"])==11 and set(op["polar"])==needed
             and needed<=ys.keys(),"polar coverage")
        def entry(i,j):
            a,b=1<<i,1<<j
            return ys[0]^ys[a]^ys[b]^ys[a+b]
        need((entry(0,1)*entry(2,3)^entry(0,2)*entry(1,3)^entry(0,3)*entry(1,2))==1,"false rank-four proof")
        work["polar_checks"]+=30


def certify(receipt,decision,work,alternative=None):
    """alternative is a trusted, separately implemented exhaustive exclusion checker."""
    ys=receipt_labels(receipt,work)
    if len(ys)<16:
        need(decision.get("status")=="insufficient observations","premature release")
        a,b=decision["twins"]
        x=decision["row"]
        need(number(a,65536) and number(b,65536) and number(x,16) and x not in ys and ((a^b)>>x)&1
             and all((a>>r)&1==v and (b>>r)&1==v for r,v in ys.items()),"invalid ambiguity")
        work["ambiguity_checks"]+=2*len(ys)+1
        return None
    if decision.get("status")=="beyond repair language":
        odd_face(decision["quartic"],4,ys,work)
        return None
    need(decision.get("status")=="proposed","unsupported refusal or decision")
    p=decision["program"]
    parse(p)
    if alternative is None:
        check_certificate(decision,ys,work)
    else:
        alternative(p,sum(v<<r for r,v in ys.items()),work)
    for x,y in ys.items():
        need(run(p,x,work)==y,"refuted predictor")
        work["prediction_checks"]+=1
    return p


def nine_check(receipt,nine,work):
    ys=dict(receipt[:9])
    need(len(ys)==9,"nine distinct observations required")
    def vector(s,x):
        z=(x%4)+4*((s&(x//4)).bit_count()%2)
        return sum((z&m==m)<<m for m in range(7))
    if set(nine)=={"exclusions"}:
        need(len(nine["exclusions"])==3,"three masks required")
        for s,rows in enumerate(nine["exclusions"],1):
            need(len(rows)<=9 and len(set(rows))==len(rows) and set(rows)<=ys.keys(),"invalid inconsistent subsystem")
            lifted=sign=0
            for x in rows:
                lifted^=vector(s,x)
                sign^=ys[x]
            need(lifted==0 and sign==1,"false inherited exclusion")
            work["interpolation_proof"]+=8*len(rows)
        return None
    need(set(nine)=={"mask","coefficients","table"} and nine["mask"] in (1,2,3) and number(nine["coefficients"],128),
         "malformed inherited completion")
    t=sum(((vector(nine["mask"],x)&nine["coefficients"]).bit_count()%2)<<x for x in range(16))
    need(t==nine["table"] and all((t>>x)&1==y for x,y in ys.items()),"incorrect inherited completion")
    work["interpolation_proof"]+=16*8+9
    return t


def release(trusted,submission,session_id,work,alternative=None):
    need(set(trusted)=={"id","rows"} and set(submission)=={"id","payload"}
         and trusted["id"]==submission["id"]==session_id,"wrong receipt or submission authority")
    return certify(trusted["rows"],submission["payload"]["decision"],work,alternative)
