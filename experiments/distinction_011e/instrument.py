"""Trusted development instrument. No private configuration crosses the query interface."""
from .wire import require


class Instrument:
    def __init__(self, schedule, words, access, cap):
        self.schedule = schedule
        self.words, self.access, self.cap = words, access, cap
        self.epoch = 0
        self.used = set()

    def purchase(self, epoch, q):
        require(type(epoch) is int and 1 <= epoch <= 3 and epoch >= self.epoch, "invalid epoch")
        require(type(q) is int and 0 <= q < len(self.words), "invalid fixture")
        word = list(self.words[q])
        require(self.access == "open" or word == sorted(word), "forbidden fixture")
        if epoch != self.epoch:
            self.used.clear()
            self.epoch = epoch
        require(q not in self.used and len(self.used) < self.cap, "duplicate or exhausted budget")
        self.used.add(q)
        mode = -1
        if self.schedule:
            group, effect = divmod(self.schedule-1, 9)
            onset = 1 + group//2
            if epoch == onset or (epoch > onset and group % 2 == 0):
                mode = effect
        table = [0,1,1,0]
        if 0 <= mode < 4:
            table[mode] ^= 1
        total = int(mode == 8)
        prev = None
        for current in word:
            bit = table[current]
            if 4 <= mode < 8 and (prev,current) == [(1,0),(2,1),(3,2),(0,3)][mode-4]:
                bit = 1-bit
            total += bit
            prev = current
        return total
