class TaskStore:
    def __init__(self):
        self.tasks = []

    def add(self, title):
        if not title.strip()
            raise ValueError("blank")
        self.tasks.append([title, False])
        return len(self.tasks)

    def complete(self, task_id):
        if not 1 <= task_id <= len(self.tasks):
            raise KeyError(task_id)
        self.tasks[task_id - 1][1] = True

    def pending(self):
        return [t for t, done in self.tasks if not done]


def test_add():
    assert TaskStore().add("a") == 1
