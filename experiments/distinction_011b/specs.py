"""Development evaluator's fixed unit-process specifications; never staged with a worker."""


def labels(task, width, reverse=False):
    size = 1 << width
    if task == "queues":
        half = width//2
        mask = (1<<half)-1
        counts = [sum((x>>k)&1 for k in range(half)) for x in range(1<<half)]
        result = bytes(max(counts[x&mask],counts[x>>half])<=width//4 for x in range(size))
        work = half*(1<<half) + 3*size
    elif task == "brackets":
        result = bytearray(size)
        visited = 0
        def legal(k,opens,x):
            nonlocal visited
            visited += 1
            if k==width:
                result[x] = int(opens==0)
                return
            if opens+1 <= width-k-1:
                legal(k+1,opens+1,x | (1<<k))
            if opens:
                legal(k+1,opens-1,x)
        legal(0,0,0)
        result = bytes(result)
        work = size+visited
    else:
        raise ValueError("unknown task specification")
    return (result[::-1] if reverse else result), work+(size if reverse else 0)
