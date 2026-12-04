"""The public encoder wire interpreter; no source readout is available to a call."""
def decode(bits):
    if type(bits) is not str or not 4<=len(bits)<=128 or set(bits)-{"0","1"}:
        raise ValueError("invalid encoder wire")
    k=int(bits[:3],2)+1
    width=(k-1).bit_length()
    pos=4
    def take(n):
        nonlocal pos
        if pos+n>len(bits):
            raise ValueError("truncated encoder")
        out=int(bits[pos:pos+n] or "0",2)
        pos+=n
        return out
    def leaf():
        c=take(width)
        if c>=k:
            raise ValueError("invalid code")
        return c
    if bits[3]=="0":
        codes=[leaf() for _ in range(8)]
        cost=8
    else:
        codes=[None]*8
        cost=0
        def visit(xs,unused):
            nonlocal cost
            if take(1)==0:
                value=leaf()
                for x in xs:
                    codes[x]=value
                return
            b=take(2)
            if b not in unused:
                raise ValueError("invalid or repeated coordinate")
            cost+=len(xs)
            for v in (0,1):
                visit([x for x in xs if (x>>b)&1==v],unused-{b})
        visit(list(range(8)),{0,1,2})
    if pos!=len(bits) or set(codes)!=set(range(k)):
        raise ValueError("noncanonical extent")
    return codes,cost


def relation(codes):
    return sum((codes[i]==codes[j]) << (j*(j-1)//2+i) for j in range(8) for i in range(j))
