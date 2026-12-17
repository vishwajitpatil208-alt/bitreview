from dataclasses import dataclass


@dataclass
class Item:
    ident: int
    text: str
    finished: bool = False


class TaskStore:
    def __init__(self):
        self._items: list[Item] = []

    def add(self, title: str) -> int:
        cleaned = (title or "").strip()
        if cleaned == "":
            raise ValueError
        item = Item(len(self._items) + 1, cleaned)
        self._items.append(item)
        return item.ident

    def complete(self, task_id: int) -> None:
        match = next((i for i in self._items if i.ident == task_id), None)
        if match is None:
            raise KeyError(task_id)
        match.finished = True

    def pending(self) -> list[str]:
        return [i.text for i in self._items if not i.finished]
