"""Development task allocator. No part of this module enters the investigator process."""
from functools import lru_cache
from hashlib import sha256
from itertools import product, permutations


class Draw:
    def __init__(self,seed,domain):
        self.prefix = bytes.fromhex(seed)+b"\0"+domain.encode()+b"\0"
        self.counter = 0

    def pick(self,items):
        n = len(items)
        cutoff = (1<<256)//n*n
        while True:
            value = int.from_bytes(sha256(self.prefix+self.counter.to_bytes(8,"big")).digest(),"big")
            self.counter += 1
            if value<cutoff:
                return items[value%n]

    def shuffle(self,items):
        out = list(items)
        for i in range(len(out)-1,0,-1):
            j = self.pick(range(i+1))
            out[i],out[j] = out[j],out[i]
        return out


def reach(table,start):
    seen = [start]
    for q in seen:
        for j in table[q]:
            if j not in seen:
                seen.append(j)
    return seen


@lru_cache(None)
def graphs(size):
    pool = []
    for cells in product(range(size),repeat=2*size):
        table = tuple(zip(cells[::2],cells[1::2]))
        if reach(table,0)==list(range(size)) and all(len(reach(table,q))==size for q in range(1,size)):
            pool.append(table)
    return pool


def run(table,word):
    at = 0
    for c in word:
        at = table[at][int(c)]
    return at


def label(machine,word):
    table,mask = machine
    return (mask>>run(table,word))&1


def source_tasks(seed):
    tasks = []
    for i in range(12):
        draw = Draw(seed,f"source/{i}")
        tasks.append((draw.pick(graphs(3)),1<<draw.pick(range(3))))
    return tasks+[(((0,1),(1,0)),2),(((1,1),(2,2),(0,0)),1)]


def mapped(table,images):
    return tuple(tuple(run_from(table,q,word) for word in images) for q in range(len(table)))


def run_from(table,q,word):
    for c in word:
        q = table[q][int(c)]
    return q


def parity(mask):
    return (tuple(tuple(q^((mask>>c)&1) for c in range(3)) for q in (0,1)),2)


def target_tasks(seed,block,source):
    draw = Draw(seed,f"target/{block}")
    tasks = []
    for i in range(6):
        if i<4:
            regime,graph,extra = "related",source[0],("00","01","10","11")[i]
        else:
            regime,graph,extra = "unrelated",draw.pick(graphs(3)),draw.pick(("00","01","10","11"))
        images = draw.pick(list(permutations(("0","1",extra))))
        mask = 7^(1<<draw.pick(range(3)))
        tasks.append((regime,(mapped(graph,images),mask)))
    tasks.append(("base_control",parity(draw.pick(range(1,8)))))
    return draw.shuffle(tasks)
