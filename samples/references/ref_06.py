import sqlite3


class TaskStore:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute(
            "CREATE TABLE t (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, done INTEGER DEFAULT 0)"
        )

    def add(self, title):
        if not title or not title.strip():
            raise ValueError(title)
        with self.db:
            cur = self.db.execute("INSERT INTO t (title) VALUES (?)", (title,))
        return cur.lastrowid

    def complete(self, task_id):
        with self.db:
            cur = self.db.execute("UPDATE t SET done = 1 WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            raise KeyError(task_id)

    def pending(self):
        rows = self.db.execute("SELECT title FROM t WHERE done = 0 ORDER BY id")
        return [r[0] for r in rows]
