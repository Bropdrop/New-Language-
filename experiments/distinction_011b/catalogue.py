"""Five explicitly supplied numeric routines for the named-catalogue control."""
def scalar(index, width, word):
    if index == 0:
        return int(word != 0)
    if index == 1:
        return word.bit_count() % 2
    if index == 2:
        return word.bit_count()
    if index == 3:
        return width - word.bit_count()
    if index == 4:
        return (word >> 3) & 1
    raise ValueError("unknown macro")
