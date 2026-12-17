BitElevate (demo) | Python Backend Lab | Day 12: TaskStore

Build an in-memory `TaskStore`:
- `add(title)` stores a task and returns an integer id, starting at 1
- `complete(task_id)` marks a task as done and raises `KeyError` for an unknown id
- `pending()` returns the titles of unfinished tasks in insertion order
- blank titles are rejected with `ValueError`
- include at least two tests
