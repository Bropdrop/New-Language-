"""One bit per raw target address and one indexed read per service call."""
def pack(labels):
    if len(labels)%8:
        raise ValueError("incomplete octet")
    cells = bytearray(len(labels)//8)
    for shift in range(8):
        for address, value in enumerate(labels[shift::8]):
            cells[address] |= value << shift
    return cells


def get(cells, address):
    return (cells[address//8] >> (address%8)) & 1
