class Task:
    counter = 0

    def __init__(self, title):
        type(self).counter += 1
        self.id = type(self).counter
        self.title = title
        self.completed = False

    def finish(self):
        self.completed = True


class TaskStore:
    def __init__(self):
        Task.counter = 0
        self._by_id = {}

    def add(self, title):
        if not title.strip():
            raise ValueError("Title must contain text")
        t = Task(title)
        self._by_id.update({t.id: t})
        return t.id

    def complete(self, task_id):
        found = self._by_id.get(task_id)
        if not found:
            raise KeyError(task_id)
        found.finish()

    def pending(self):
        ordered = sorted(self._by_id.values(), key=lambda t: t.id)
        return [t.title for t in ordered if not t.completed]
