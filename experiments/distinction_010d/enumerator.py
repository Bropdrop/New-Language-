"""Alternative certification: precompute an exact resource index once, then look up a table."""
from collections import Counter
from itertools import product


def compile_index():
    # Low two bits hold dimension; next two hold affine/product/polynomial (0,1,2).
    index=bytearray([10])*65536
    work=Counter(initialized_cells=len(index))
    scopes=[]
    for dim,sensors in [(0,()),(1,(1,)),(1,(2,)),(1,(3,)),(2,(1,2))]:
        wires=2+dim
        proj=[(x&3)+sum((((x>>2)&m).bit_count()%2)<<(2+i) for i,m in enumerate(sensors)) for x in range(16)]
        if dim<2:
            for tab in range(1<<(1<<wires)):
                t=sum(((tab>>z)&1)<<x for x,z in enumerate(proj))
                if (index[t]&3)>dim:
                    index[t]=8+dim
                work["projection_row_tests"]+=16
        cols=[sum((((1+2*z)&m).bit_count()%2)<<x for x,z in enumerate(proj)) for m in range(2<<wires)]
        work["affine_row_tests"]+=16*len(cols)
        for t in cols:
            # A function affine in a larger sensor basis is affine in its smallest sufficient basis.
            index[t]&=3
        work["affine_descriptions"]+=len(cols)
        for a,b in product(cols,repeat=2):
            cells=(65535^(a|b),a&(65535^b),b&(65535^a),a&b)
            for op in range(16):
                call=0
                for j in range(4):
                    if op>>j&1:
                        call|=cells[j]
                work["operation_truth_tests"]+=4
                for residual in cols:
                    t=residual^call
                    if index[t]>>2>1:
                        index[t]=(index[t]&3)+4
                work["call_descriptions"]+=len(cols)
        scopes.append(len(cols)+16*len(cols)**3)
    return index,dict(work),scopes


def checker(index):
    def check(p,t,work):
        expected=index[t]
        actual=len(p["sensors"])+4*("affine","product","poly").index(p["mode"])
        if expected!=actual:
            raise ValueError("enumerated resource mismatch")
        work["resource_index_lookups"]+=1
    return check
