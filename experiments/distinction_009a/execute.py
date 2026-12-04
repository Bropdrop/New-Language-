"""Run a frozen program on a new word. Indices on the command line are one-based."""
import argparse
import json
from pathlib import Path

from .investigator import IMAGES

HERE = Path(__file__).resolve().parent


class Program:
    def __init__(self,wire,alphabet,memory=None):
        if not isinstance(wire,str) or not wire or set(wire)-set("01") or alphabet not in (2,3):
            raise ValueError("invalid program")
        self.alphabet = alphabet
        self.wire = wire
        self.memory = memory
        offset = 0
        def field(width):
            nonlocal offset
            if len(wire)-offset<width:
                raise ValueError("truncated instruction")
            value = int(wire[offset:offset+width] or "0",2)
            offset += width
            return value
        if field(1)==0:
            self.op = "count"
            self.subset = field(alphabet)
            self.modulus = 1+field(2)
            self.mask = field(self.modulus)
        elif field(1)==0:
            self.op = "update"
            size = 1+field(2)
            if size>3:
                raise ValueError("register budget")
            self.rows = [[field((size-1).bit_length()) for _ in range(alphabet)] for _ in range(size)]
            if any(j>=size for row in self.rows for j in row):
                raise ValueError("undefined state")
            self.mask = field(size)
        else:
            self.op = "call"
            if (alphabet!=3 or not memory or len(memory)>3 or
                    any(len(row)!=2 or any(type(j) is not int or not 0<=j<len(memory) for j in row)
                        for row in memory)):
                raise ValueError("invalid memory")
            codes = [field(3) for _ in range(3)]
            if max(codes)>6:
                raise ValueError("invalid call binding")
            self.images = [IMAGES[i] for i in codes]
            self.mask = field(len(memory))
        if offset!=len(wire):
            raise ValueError("trailing instruction")

    def step(self,state,symbol):
        if self.op=="count":
            return (state+((self.subset>>symbol)&1))%self.modulus
        if self.op=="update":
            return self.rows[state][symbol]
        for letter in self.images[symbol]:
            state = self.memory[state][int(letter)]
        return state

    def run(self,word):
        state = 0
        for char in word:
            if char not in "012"[:self.alphabet]:
                raise ValueError("word outside the alphabet")
            state = self.step(state,int(char))
        return state,(self.mask>>state)&1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--source",type=int)
    group.add_argument("--task",nargs=2,type=int,metavar=("BLOCK","TASK"))
    parser.add_argument("words",nargs="+")
    args=parser.parse_args()
    folder=HERE/"evidence"
    if args.source is not None:
        if not 1<=args.source<=14:
            parser.error("source must be between 1 and 14")
        submission=json.loads((folder/"source.json").read_bytes())[args.source-1]["submission"]
        alphabet,mem=2,None
    else:
        block,task=args.task
        if not 1<=block<=12 or not 1<=task<=7:
            parser.error("block range is 1–12 and task range is 1–7")
        submission=json.loads((folder/"target.json").read_bytes())["blocks"][block-1][task-1]["arms"]["learned"]
        mem=json.loads((folder/"memory.json").read_bytes())[block-1]["arms"]["learned"]
        alphabet=3
    if not submission["wire"]:
        parser.error("the frozen investigator abstained on this task")
    program=Program(submission["wire"],alphabet,mem)
    for w in args.words:
        state,label=program.run(w)
        print(json.dumps({"word":w,"state":state,"prediction":label}))


if __name__=="__main__":
    main()
