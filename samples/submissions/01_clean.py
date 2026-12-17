from enum import Enum, auto


class State(Enum):
    OPEN = auto()
    DONE = auto()


class TaskStore:
    def __init__(self):
        self._rows: dict[int, tuple[str, State]] = {}

    def add(self, title: str) -> int:
        match title.split():
            case []:
                raise ValueError("title cannot be blank")
            case words:
                task_id = len(self._rows) + 1
                self._rows[task_id] = (" ".join(words), State.OPEN)
                return task_id

    def complete(self, task_id: int) -> None:
        title, _ = self._rows[task_id]
        self._rows[task_id] = (title, State.DONE)

    def pending(self) -> list[str]:
        return [title for title, state in self._rows.values() if state is State.OPEN]


def test_complete_removes_from_pending():
    store = TaskStore()
    first = store.add("write docs")
    store.add("ship")
    store.complete(first)
    assert store.pending() == ["ship"]


def test_unknown_id():
    import pytest

    with pytest.raises(KeyError):
        TaskStore().complete(99)
