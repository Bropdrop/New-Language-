"""Independent wire decoder, numerical certificates and source-level execution meter."""
from collections import Counter
from math import gcd
import json

from experiments.distinction_005a.audit import NAMES, bitrow, check, grouped, local_arrays, site, windows


class Reader:
    def __init__(self,wire):
        check(isinstance(wire,str) and 0<len(wire)<=16384 and not set(wire)-set("01"),"invalid wire")
        self.wire = wire
        self.i = 0

    def take(self,n):
        check(self.i+n<=len(self.wire),"truncated encoding")
        bits = self.wire[self.i:self.i+n]
        self.i += n
        return bits

    def gamma(self):
        n = 0
        while self.take(1)=="0":
            n += 1
            check(n<=16,"gamma overflow")
        return int("1"+self.take(n),2)


def decode(wire,arm):
    r = Reader(wire)
    table = int(r.take(4)[::-1],2) if r.take(1)=="1" else None
    check(arm=="extended" or table is None,"base operator declaration")
    d,m = r.gamma(),r.gamma()-1
    check(d<=4096 and m<=128,"scalar bounds")
    old,programs = [],[]
    for _ in range(m):
        kind,negative,w = r.take(1),r.take(1),r.gamma()
        check(w<=65536,"coefficient overflow")
        w = -w if negative=="1" else w
        if kind=="0":
            j = int(r.take(4),2)
            check(not programs and j<len(NAMES) and (not old or NAMES.index(old[-1][1])<j),"inherited ID order")
            old.append([w,NAMES[j]])
        else:
            size = r.gamma()-1
            check(size<=10,"program too long")
            seq = []
            for _ in range(size):
                op = int(r.take(2),2)
                check(op<2 or (op==2 and table is not None),"invalid opcode")
                seq.append("SXA"[op])
            path = "".join(seq)
            check(path.count("S")<=6 and (not programs or programs[-1][1]<path),"invalid program order or shifts")
            programs.append([w,path])
    check(r.i==len(wire) and max(len(old),len(programs))<=64,"trailing bits or too many terms")
    check(gcd(d,*(abs(w) for w,_ in old+programs))==1,"unreduced form")
    check(any("A" in s for _,s in programs)==(table is not None),"unused operator")
    return dict(status="submitted",inherited=old,feature=programs,divisor=d,operator_table=table)


def ticket(obj,arm,cap=None):
    check(set(obj)=={"wire","expression"},"invalid ticket")
    p = decode(obj["wire"],arm)
    check(json.dumps(p,sort_keys=True)==json.dumps(obj["expression"],sort_keys=True),"encoding and expression disagree")
    check(cap is None or len(obj["wire"])<=cap,"expression exceeds cap")
    return p


def nonlinearity(values):
    if values[0]:
        return dict(zero_input_output=values[0])
    # Additivity on all coordinate basis directions implies linearity over GF(2).
    for a in range(len(values)):
        for j in range((len(values)-1).bit_length()):
            b = 1<<j
            if values[a^b] != values[a]^values[b]:
                return dict(a=a,b=b,f_a=values[a],f_b=values[b],f_xor=values[a^b])
    return None


def provenance(p):
    t = p["operator_table"]
    mapping = None if t is None else [t>>i&1 for i in range(4)]
    nonbase = nonlinearity(mapping) if mapping is not None else None
    proofs = {}
    for _,code in p["feature"]:
        v = [site(code,t,bitrow(i,7)) for i in range(128)]
        proofs[code] = nonlinearity(v)
    return dict(binary_table=mapping,binary_witness=nonbase,registered_new=nonbase is not None,
                effective_witnesses=proofs,effective_nonbase=any(x is not None for x in proofs.values()))


def meter(p,n):
    ops = Counter("".join(s for _,s in p["feature"]))
    terms = len(p["inherited"])+len(p["feature"])
    return dict(shifts=ops["S"],xors=ops["X"],lut_calls=ops["A"],cell_shift_reads=n*ops["S"],
                cell_xors=n*ops["X"],cell_table_lookups=n*ops["A"],folded_cells=n*len(p["feature"]),
                inherited_reads=len(p["inherited"]),scalar_products=terms,scalar_accumulations=terms,
                final_exact_divisions=1)


def instrument(p,s,old):
    # Independent scalar-field executor. Increment counters at the operations actually performed.
    n = len(s)
    cells = list(map(int,s))
    stats = dict.fromkeys(meter(p,n),0)
    total = 0
    for w,name in p["inherited"]:
        total += w*old[name]
        stats["inherited_reads"] += 1
        stats["scalar_products"] += 1
        stats["scalar_accumulations"] += 1
    for w,path in p["feature"]:
        field = cells
        for op in path:
            if op=="S":
                field = field[1:]+field[:1]
                stats["shifts"] += 1
                stats["cell_shift_reads"] += len(field)
            elif op=="X":
                field = [a^b for a,b in zip(field,cells)]
                stats["xors"] += 1
                stats["cell_xors"] += len(field)
            else:
                field = [p["operator_table"]>>(a+2*b)&1 for a,b in zip(field,cells)]
                stats["lut_calls"] += 1
                stats["cell_table_lookups"] += len(field)
        total += w*sum(field)
        stats["folded_cells"] += n
        stats["scalar_products"] += 1
        stats["scalar_accumulations"] += 1
    stats["final_exact_divisions"] += 1
    return divmod(total,p["divisor"]),stats


def certify(t,p,witness):
    y,g = local_arrays(p)
    true = [p["divisor"]*(t>>(j&31)&1) for j in range(256)]
    lhs,rhs = grouped(y),grouped(true)
    g_values = [sum(g[j] for j in windows(s)) for s in witness["states"]] if witness else []
    return dict(all_length_exact=lhs==rhs,numerator_polynomial=lhs,true_scaled_polynomial=rhs,
                feature_values=g_values,separates=bool(g_values and g_values[0]!=g_values[1]),
                provenance=provenance(p)),y
