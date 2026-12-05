"""Separate interpreter and finite-world semantics. No pilot, old VM or policy imports."""
from itertools import combinations


def decode(index):
    body,tail=divmod(index,24)
    if body<8:
        seed,leaf=divmod(body,4)
        code=[seed,-1,leaf,0]
    else:
        seed,instruction=divmod(body-8,80)
        op,operands=divmod(instruction,16)
        left,right=divmod(operands,4)
        code=[seed,op,left,right]
    return [code,list(divmod(tail,8))]


def step(body,register,bit):
    _,op,i,j=body
    atoms=(register,bit,0,1)
    a,b=atoms[i],atoms[j]
    if op<0:
        return a
    return (a+b,a-b,a^b,a&b,a|b)[op]%32


def scalar(body,n,x):
    state=body[0]
    for _ in range(n):
        state=step(body,state,x%2)
        x//=2
    return state


def boolean(head,v):
    rel,key=head
    return int(v==key if rel==0 else v!=key if rel==1 else v<=key)


def mask(x):
    groups=[{i} for i in range(4)]
    for i,(a,b) in enumerate(combinations(range(4),2)):
        if x&(1<<i):
            united=groups[a]|groups[b]
            for v in united:
                groups[v]=united
    return sum(1<<v for v in groups[0])


def census(rows):
    accepted={}
    for index in range(4032):
        body,head=decode(index)
        if all(boolean(head,scalar(body,4,m))==y for _,m,y in rows):
            accepted[index]=[body,head]
    return accepted


def observation(program,kind,width,word):
    body,head=program
    if kind=="graph":
        return boolean(head,scalar(body,4,mask(word)))
    v=scalar(body,width,word)
    return int(v<=1) if kind=="threshold" else v


def probe_specs(rows):
    known={x for x,_,_ in rows}
    specs=[("graph",6,i,1 if i in known else 2) for i in range(64)]
    for kind in ("threshold","meter"):
        for word_with_stop in range(2,32):
            w=word_with_stop.bit_length()-1
            x=word_with_stop^(1<<w)
            specs.append((kind,w,x,5+w if kind=="meter" else 2+w+x.bit_count()))
    return specs


def target(body,task,n):
    if task!="brackets":
        h=n//2
        bank=[scalar(body,h,x) for x in range(1<<h)]
        if task=="relative":
            vector=bytes(a<=b for b in bank for a in bank)
            work=(h+len(set(bank)))*len(bank)+len(vector)
        else:
            vector=bytes(max(a,b)<=n//4 for b in bank for a in bank)
            work=64*h+2**(h+1)-2+len(bank)+len(vector)
        return vector,work

    # Only prefixes satisfying every earlier inequality may reach a true leaf.
    result=bytearray(1<<n)
    def visit(k,address,register):
        if k==n:
            result[address]=int(2*register==n)
            return
        for bit in (0,1):
            new=step(body,register,bit)
            if 2*new>=k+1:
                visit(k+1,address+(bit<<k),new)
    visit(0,0,body[0])
    return bytes(result),320*n+3*(2**(n+1)-2)
