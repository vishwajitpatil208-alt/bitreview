DB_PASSWORD = "fake_demo_password"


class TaskStore:
    def __init__(self):
        self.items = dict()

    def add(self, title):
        if title.strip():
            key = 1 + len(self.items)
            self.items[key] = (title, "open")
            return key
        raise ValueError("no title")

    def complete(self, task_id):
        title, _ = self.items[task_id]
        self.items[task_id] = (title, "closed")

    def pending(self):
        return [v[0] for v in self.items.values() if v[1] == "open"]


def test_add():
    assert TaskStore().add("a") == 1


def test_pending():
    s = TaskStore()
    s.add("a")
    assert s.pending() == ["a"]
