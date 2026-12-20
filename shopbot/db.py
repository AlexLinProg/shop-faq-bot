import sqlite3

from shopbot.seed import TOPICS

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
    key TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    answer TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    price INTEGER NOT NULL DEFAULT 0,
    description TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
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

    def topic(self, key):
        return self.conn.execute("SELECT * FROM topics WHERE key = ?", (key,)).fetchone()

    def topic_by_title(self, title):
        return self.conn.execute("SELECT * FROM topics WHERE title = ?", (title,)).fetchone()

    def products(self):
        return self.conn.execute("SELECT * FROM products WHERE active = 1 ORDER BY id").fetchall()

    def product(self, product_id):
        return self.conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()

    def has_products(self):
        return self.conn.execute("SELECT 1 FROM products LIMIT 1").fetchone() is not None

    def replace_catalog(self, items):
        # товары по sku не удаляем, а прячем: на них могут ссылаться старые вопросы
        with self.conn:
            self.conn.execute("UPDATE products SET active = 0")
            for it in items:
                self.conn.execute(
                    "INSERT INTO products (sku, title, price, description, active) VALUES (?, ?, ?, ?, 1) "
                    "ON CONFLICT(sku) DO UPDATE SET title = excluded.title, price = excluded.price, "
                    "description = excluded.description, active = 1",
                    (it["sku"], it["title"], it["price"], it["description"]),
                )
        return len(items)
