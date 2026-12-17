class TaskStore:
    def __init__(self):
        self.names = []
        self.flags = []

    def add(self, title):
        stripped = title.strip()
        if stripped:
            self.names.append(stripped)
            self.flags.append(False)
            return len(self.names)
        raise ValueError("empty")

    def complete(self, task_id):
        index = task_id - 1
        if index < 0 or index >= len(self.flags):
            raise KeyError(task_id)
        self.flags[index] = True

    def pending(self):
        result = []
        for name, flag in zip(self.names, self.flags):
            if flag:
                continue
            result.append(name)
        return result
