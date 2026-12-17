from types import SimpleNamespace


def TaskStore():
    state = {}

    def add(title):
        if title.strip() == "":
            raise ValueError("blank")
        tid = len(state) + 1
        state[tid] = [title, True]
        return tid

    def complete(task_id):
        try:
            state[task_id][1] = False
        except KeyError as err:
            raise KeyError(f"unknown id: {task_id}") from err

    def pending():
        return [t for t, is_open in state.values() if is_open]

    return SimpleNamespace(add=add, complete=complete, pending=pending)
