class TaskStore:
    def __init__(self):
        self.tasks = {}
        self.next_id = 1

    def add(self, title):
        if not title.strip():
            raise ValueError("title is blank")
        tid = self.next_id
        self.tasks[tid] = {"title": title, "done": False}
        self.next_id += 1
        return tid

    def complete(self, task_id):
        self.tasks[task_id]["done"] = True

    def pending(self):
        out = []
        for task in self.tasks.values():
            if not task["done"]:
                out.append(task["title"])
        return out
