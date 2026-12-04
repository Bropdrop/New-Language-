"""Source-side executable; stage next to the frozen learner.py in an isolated directory."""
from hashlib import sha256
from itertools import product
import json
import sys

from learner import search


def emit(data):
    print(json.dumps(data,sort_keys=True,separators=(",",":")),flush=True)


def main():
    raw=sys.stdin.buffer.read(32769)
    if len(raw)>32768:
        raise ValueError("oversized source packet")
    labels=json.loads(raw)
    if type(labels) is not list or len(labels)!=341:
        raise ValueError("expected complete source observations")
    expected=("".join(row) for n in range(5) for row in product("0123",repeat=n))
    first={}
    witness=None
    for sample,word in zip(labels,expected,strict=True):
        if type(sample) is not list or len(sample)!=2 or sample[0]!=word or type(sample[1]) is not int or sample[1] not in (0,1):
            raise ValueError("malformed or unordered source observation")
        counts=[word.count(letter) for letter in "0123"]
        a,y=first.setdefault(tuple(counts),sample)
        if witness is None and y!=sample[1]:
            witness=dict(words=[a,word],labels=[y,sample[1]],counts=counts)
    source_hash=sha256(raw).hexdigest()
    emit(dict(event="diagnosis",source_sha256=source_hash,observations=len(labels),
              status="observed_count_collision" if witness else "no_observed_count_collision",witness=witness))
    submission=search(labels)
    emit(dict(event="submission",source_sha256=source_hash,submission=submission,
              install=witness is not None and submission["status"]=="fitted"))


if __name__=="__main__":
    main()
