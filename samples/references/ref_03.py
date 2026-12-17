import itertools


class TaskStore:
    def __init__(self):
        self._ids = itertools.count(1)
        self._titles = {}
        self._done = set()

    def add(self, title):
        if title is None or len(title.strip()) == 0:
            raise ValueError("A task needs a title")
        new_id = next(self._ids)
        self._titles[new_id] = title
        return new_id

    def complete(self, task_id):
        if task_id not in self._titles:
            raise KeyError(f"no task {task_id}")
        self._done.add(task_id)

    def pending(self):
        open_ids = [i for i in self._titles if i not in self._done]
        return [self._titles[i] for i in open_ids]
