"""Public raw-state measurements. Position zero is the leftmost character."""
F2 = ((2, "1000"), (-4, "11000"), (2, "11?00"), (-1, "1?00"), (2, "1?000"))


def motif(text, pattern):
    n = len(text)
    return sum(all(bit == "?" or text[(i+j) % n] == bit for j, bit in enumerate(pattern))
               for i in range(n))


def representation(text):
    n = len(text)
    phi = (text.count("1"), *(sum(c != text[(i+d) % n] for i, c in enumerate(text))
                              for d in range(1, n//2+1)))
    return (*phi, motif(text, "111"), sum(k*motif(text, s) for k, s in F2))
