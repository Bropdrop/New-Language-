"""Public five-bit register language. Memory definitions contain no source head."""
import operator

OPS = (operator.add, operator.sub, operator.xor, operator.and_, operator.or_)


def step(body, acc, bit):
    op, left, right = body
    values = (acc, bit, 0, 1)
    if op == -1:
        return values[left]
    return OPS[op](values[left], values[right]) & 31


def fold(memory, width, word):
    seed, *body = memory
    value = seed
    for i in range(width):
        value = step(body, value, (word >> i) & 1)
    return value


def bodies():
    for nodes in (1, 3):
        for seed in range(2):
            if nodes == 1:
                for leaf in range(4):
                    yield [seed, -1, leaf, 0]
            else:
                for op in range(5):
                    for left in range(4):
                        for right in range(4):
                            yield [seed, op, left, right]


def accepts(head, value):
    rel, literal = head
    return (value == literal, value != literal, value <= literal)[rel]
