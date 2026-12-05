"""Least executable concept by breadth-first synthesis. No device or task identifiers."""
DIGITS = "0123"


def synthesize(rows, goal=None, allowed=None, bound=6):
    root = tuple(range(len(rows[0])))
    queue = [("",root)]
    visited = {root:""}
    work = dict(steps=0,index=0,retained=1,filter=0,goals=int(goal is not None))
    if goal == root:
        return "",work
    for word,profile in queue:
        if len(word)==bound:
            break
        letters = DIGITS
        if allowed is not None:
            letters = allowed[word[-2:]]
            work["filter"] += 1
        for char in letters:
            op = rows[int(char)]
            nxt = tuple(op[s] for s in profile)
            work["steps"] += len(profile)
            work["index"] += 1
            if nxt in visited:
                continue
            program = word + char
            visited[nxt] = program
            work["retained"] += 1
            if goal is not None:
                work["goals"] += 1
                if nxt == goal:
                    return program,work
            queue.append((program,nxt))
    return (visited if goal is None else None),work
