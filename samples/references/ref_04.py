from collections import OrderedDict, namedtuple

Entry = namedtuple("Entry", "title done")


class TaskStore:
    def __init__(self):
        self.data = OrderedDict()

    def add(self, title):
        assert_valid(title)
        key = max(self.data, default=0) + 1
        self.data[key] = Entry(title, False)
        return key

    def complete(self, task_id):
        entry = self.data[task_id]
        self.data[task_id] = entry._replace(done=True)

    def pending(self):
        return list(map(lambda e: e.title, filter(lambda e: not e.done, self.data.values())))


def assert_valid(title):
    if not isinstance(title, str) or title.isspace() or not title:
        raise ValueError("invalid title")
