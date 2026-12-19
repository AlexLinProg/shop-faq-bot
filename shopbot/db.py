import sqlite3

from shopbot.seed import TOPICS

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
    key TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    answer TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0
);
"""


class Storage:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self._seed()

    def _seed(self):
        if self.conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0]:
            return
        for pos, t in enumerate(TOPICS):
            self.conn.execute(
                "INSERT INTO topics (key, title, answer, position) VALUES (?, ?, ?, ?)",
                (t["key"], t["title"], t["answer"], pos),
            )
        self.conn.commit()

    def topics(self):
        return self.conn.execute("SELECT * FROM topics ORDER BY position").fetchall()

    def topic_by_title(self, title):
        return self.conn.execute("SELECT * FROM topics WHERE title = ?", (title,)).fetchone()
