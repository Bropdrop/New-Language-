"""Private development instrument. Each reset contains just one fixed interpretation."""
from ..distinction_011c.independent import decode, scalar
from .wire import need


class Instrument:
    def __init__(self,world,permission,depth):
        program,table=world
        self.body=decode(program)[0]
        self.table=table
        self.permission=permission
        self.depth=depth
        self.purchases=0
        self.spent=0
        self.anchored=False

    def anchor(self):
        need(not self.anchored and self.purchases==0,"unauthorized anchor")
        self.anchored=True
        return scalar(self.body,1,0)

    def observe(self,stream):
        need(type(stream) is list and len(stream)<=15 and
             all(type(j) is int and 0<=j<4 for j in stream),"invalid raw fixture")
        runs=[]
        for j in stream:
            if not runs or runs[-1][0]!=j:
                runs.append([j,1])
            else:
                runs[-1][1]+=1
        if runs:
            need(runs[0][1] in (1,2) and all(a<c and d in (b,2*b)
                 for (a,b),(c,d) in zip(runs,runs[1:])),"fixture outside language")
        price=3+len(stream) if stream else 6
        need(self.permission=="open" or 3 not in stream,"forbidden symbol")
        need(self.purchases<self.depth and self.spent+price<=24,"depth or cost exhausted")
        self.purchases+=1
        self.spent+=price
        x=0
        for j in reversed(stream):
            x=(x<<1)|((self.table>>j)&1)
        return scalar(self.body,len(stream),x) if stream else scalar(self.body,1,0)
