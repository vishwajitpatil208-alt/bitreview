# My solution for day 12
import itertools


class TaskStore:
    """Keeps track of my to-do items."""

    def __init__(self):
        # id generator
        self._counter = itertools.count(1)
        self._names = {}
        self._finished = set()

    def add(self, name):
        if name is None or len(name.strip()) == 0:
            raise ValueError("Please enter something")
        ticket = next(self._counter)
        self._names[ticket] = name
        return ticket

    def complete(self, ticket):
        if ticket not in self._names:
            raise KeyError(f"ticket {ticket} missing")
        self._finished.add(ticket)

    def pending(self):
        remaining = [n for n in self._names if n not in self._finished]
        return [self._names[n] for n in remaining]


def test_add():
    assert TaskStore().add("milk") == 1


def test_pending():
    s = TaskStore()
    s.add("milk")
    s.complete(1)
    assert s.pending() == []
