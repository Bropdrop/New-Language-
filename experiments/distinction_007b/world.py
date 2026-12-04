"""Development broker. Only validated positive DNF programs enter the restricted path."""
from dataclasses import dataclass
from .learner import certificate, collect


@dataclass(frozen=True, slots=True)
class PositiveProgram:
    terms: tuple

    def __post_init__(self):
        if type(self.terms) is not tuple or len(self.terms) > 16 or any(
            type(term) is not int or not 0 <= term < 16 for term in self.terms
        ):
            raise ValueError("invalid positive conjunction")

    def observe(self, q):
        if type(q) is not int or not 0 <= q < 16:
            raise ValueError("invalid input")
        return int(any(q & term == term for term in self.terms))


def restricted_session(program, tree, budget=16):
    if type(program) is not PositiveProgram:
        raise ValueError("restricted broker requires a validated positive program")
    transcript = collect(program.observe, tree, budget)
    return transcript, certificate(transcript, monotone=True)


def raw_session(observe, budget=16):
    if type(budget) is not int or not 0 <= budget <= 16:
        raise ValueError("invalid budget")
    transcript = [(q, observe(q)) for q in range(budget)]
    return transcript, certificate(transcript, monotone=False)


def catalogue():
    programs = {}

    def extend(terms, first):
        program = PositiveProgram(terms)
        table = sum(program.observe(q) << q for q in range(16))
        programs[table] = program
        for q in range(first, 16):
            if all((q & p) not in (q, p) for p in terms):
                extend(terms + (q,), q + 1)

    extend((), 0)
    return programs

