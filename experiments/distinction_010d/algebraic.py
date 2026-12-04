"""Supplementary stateless comparator. Recompute resource bounds from a complete table."""
def check(program,table,work):
    columns=[(table>>(4*i))&15 for i in range(4)]
    invariant=[all(columns[i]==columns[i^k] for i in range(4)) for k in (1,2,3)]
    # Charge all reads and comparisons even if a mismatch was found early.
    work["hidden_translation_tests"]+=4+3*4
    dim=0 if all(invariant) else 1 if any(invariant) else 2
    coefficients=table
    for shift,mask in ((1,0xaaaa),(2,0xcccc),(4,0xf0f0),(8,0xff00)):
        coefficients^=(coefficients<<shift)&mask
        work["packed_transform_ops"]+=3
    if coefficients&0x8000:
        raise ValueError("degree-four table")
    if any(coefficients & (1<<m) for m in (7,11,13,14)):
        mode="poly"
        work["degree_tests"]+=5
    else:
        terms=[(coefficients>>m)&1 for m in (3,5,9,6,10,12)]
        p,q,r,s,t,u=terms
        mode="poly" if p*u^q*t^r*s else "product" if any(terms) else "affine"
        work["degree_and_rank_tests"]+=5+6+6+3+2
    if (len(program["sensors"]),program["mode"])!=(dim,mode):
        raise ValueError("wrong algebraic resource claim")
