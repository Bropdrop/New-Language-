"""The two public downstream computations, shared by all transfer arms."""
def predict(task, width, word, scalar):
    if task == "queues":
        half = width//2
        low = word & ((1<<half)-1)
        high = word >> half
        return int(max(scalar(half,low),scalar(half,high)) <= width//4)
    if task == "brackets":
        for size in range(1,width+1):
            value = scalar(size, word & ((1<<size)-1))
            if 2*value < size:
                return 0
        return int(2*value == width)
    raise ValueError("unknown adapter")
