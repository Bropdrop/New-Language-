"""Development allocation. Private request construction never enters the synthesizer."""
from hashlib import sha256


def draw(*fields):
    text = "/".join(map(str, ("VCE-012A-v1", *fields)))
    return int.from_bytes(sha256(text.encode("ascii")).digest(), "big")


class Device:
    def __init__(self, index):
        self.rows = []
        for a in range(4):
            cells = [draw("cell",index,a,i) for i in range(6)]
            self.rows.append(sorted(range(6),key=cells.__getitem__) if index<2 else [h%6 for h in cells])

    def observe(self, a, i):
        return self.rows[a][i]

    def requests(self,index):
        for slot in range(32):
            word = [draw("word",index,slot,j)%4 for j in range(6)]
            values = list(range(6))
            for a in word:
                values = [self.rows[a][s] for s in values]
            yield values
        for slot in range(4):
            yield [draw("raw",index,slot,j)%6 for j in range(6)]
