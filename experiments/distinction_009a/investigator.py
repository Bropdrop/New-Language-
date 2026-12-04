"""Trusted investigator executable. Its only task-specific inputs arrive on standard input."""
from collections import Counter
from itertools import product
import json
import sys

IMAGES = ("", "0", "1", "00", "01", "10", "11")


def words(alphabet, depth):
    for n in range(depth+1):
        yield from map("".join, product(alphabet, repeat=n))


def bits(value, width):
    if not 0 <= value < (1 << width):
        raise ValueError("field outside wire")
    return format(value, f"0{width}b") if width else ""


def machine_wire(table, readout):
    size = len(table)
    return ("10" + bits(size-1, 2) +
            "".join(bits(x, (size-1).bit_length()) for row in table for x in row) + bits(readout,size))


def state(table, word):
    q = 0
    for c in word:
        q = table[q][int(c)]
    return q


def collision(samples, alphabet):
    groups = {}
    for word, y in samples.items():
        key = tuple(word.count(c) for c in alphabet)
        if key in groups and groups[key][1] != y:
            return [groups[key][0], word]
        groups.setdefault(key, (word, y))
    return None


def fit_base(samples, n, work):
    options = []
    for mask in range(1 << n):
        counts = [sum((mask >> int(c)) & 1 for c in word) for word in samples]
        for k in range(1,5):
            for accepted in range(1 << k):
                work["base_candidates"] += 1
                for count, label in zip(counts,samples.values()):
                    work["base_label_tests"] += 1
                    if (accepted >> (count % k)) & 1 != label:
                        break
                else:
                    options.append("0"+bits(mask,n)+bits(k-1,2)+bits(accepted,k))
    return min(options,key=lambda wire:(len(wire),wire),default=None)


class Limit(Exception):
    pass


class Notebook:
    def __init__(self, ask, cap):
        self.samples = {}
        self.ask = ask
        self.cap = cap

    def label(self, w):
        if w not in self.samples:
            if len(self.samples)>=self.cap or len(w)>6:
                raise Limit
            self.samples[w] = self.ask(w)
        return self.samples[w]


def source(ask, cap=127):
    book = Notebook(ask,cap)
    work = Counter()
    try:
        for word in words("01",5):
            book.label(word)
            witness = collision(book.samples,"01")
            if witness:
                break
        if not witness:
            wire = fit_base(book.samples,2,work)
            if wire:
                return dict(wire=wire,witness=None,status="base",work=dict(work))
        suffixes = list(words("01",2))
        def residual(p):
            work["residual_rows"] += 1
            return tuple(book.label(p+s) for s in suffixes)
        prefixes = [""]
        signatures = [residual("")]
        table = []
        for prefix in prefixes:
            row = []
            for symbol in "01":
                nxt = residual(prefix+symbol)
                if nxt not in signatures:
                    if len(prefixes)==3:
                        raise Limit
                    signatures.append(nxt)
                    prefixes.append(prefix+symbol)
                row.append(signatures.index(nxt))
            table.append(row)
        mask = sum(row[0] << q for q,row in enumerate(signatures))
        if not witness:
            witness = collision(book.samples,"01")
        if not witness:
            for p,s in product(prefixes,suffixes):
                a,b = p+"01"+s,p+"10"+s
                if ((mask>>state(table,a))^(mask>>state(table,b)))&1:
                    book.label(a)
                    book.label(b)
                    witness = collision(book.samples,"01")
                    break
        tests = [[i,j,next(s for t,s in enumerate(suffixes) if signatures[i][t]!=signatures[j][t])]
                 for j in range(len(prefixes)) for i in range(j)]
        return dict(wire=machine_wire(table,mask),witness=witness,work=dict(work),
                    status="constructed" if witness else "no_observed_obstruction",
                    table=table,prefixes=prefixes,distinguishers=tests)
    except Limit:
        return dict(wire=None,witness=collision(book.samples,"01"),work=dict(work),status="resource_exhausted")


def fit(samples, table):
    work = Counter()
    witness = collision(samples,"012")
    wire = fit_base(samples,3,work)
    if wire:
        return dict(wire=wire,witness=witness,status="base",work=dict(work))
    if table:
        for indices in product(range(7),repeat=3):
            work["bindings"] += 1
            observed = {}
            for word,label in samples.items():
                expanded = "".join(IMAGES[indices[int(c)]] for c in word)
                work["fit_steps"] += len(expanded)
                q = state(table,expanded)
                if q in observed and observed[q]!=label:
                    break
                observed[q] = label
            else:
                mask = sum(y << q for q,y in observed.items())
                wire = "11"+"".join(bits(x,3) for x in indices)+bits(mask,len(table))
                return dict(wire=wire,witness=witness,status="call",work=dict(work))
    return dict(wire=None,witness=witness,status="no_consistent_program",work=dict(work))


def send(value):
    print(json.dumps(value,separators=(",",":")),flush=True)


def main():
    mode = json.loads(input())
    if mode=="source":
        def ask(word):
            send({"observe":word})
            result = json.loads(input())
            if type(result) is not int or result not in (0,1):
                raise ValueError("invalid observation")
            return result
        send({"submit":source(ask)})
    elif mode=="target":
        # Independent sessions may share the observations and computation host, never training across tasks.
        for line in sys.stdin:
            packet = json.loads(line)
            send(fit(dict(packet["observed"]),packet["memory"]))
    else:
        raise ValueError("unknown session")


if __name__=="__main__":
    main()
