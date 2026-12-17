import uuid


class TaskStore:
    def __init__(self):
        self.order = {}
        self.titles = {}

    def add(self, title):
        print("adding", title)
        if title.strip() == "":
            raise ValueError("blank title")
        key = uuid.uuid4()
        number = self.order.setdefault(key, len(self.order) + 1)
        self.titles[number] = title
        return number

    def complete(self, task_id):
        del self.titles[task_id]

    def pending(self):
        return [self.titles[k] for k in sorted(self.titles)]
