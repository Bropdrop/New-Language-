"""Finite, uncompressed service used by both raw arms."""
def release(rows):
    cache = [-1]*64
    for x,y in rows:
        if type(x) is not int or x not in range(64) or type(y) is not int or y not in (0,1) or cache[x] != -1:
            raise ValueError("invalid raw coverage")
        cache[x] = y
    if -1 in cache or any(cache[x] != y for x,y in rows):
        raise ValueError("incomplete raw certificate")
    return tuple(cache)
