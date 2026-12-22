import sqlite3


class DB:
    def __init__(self, db_name="users.db"):
        self.db_name = db_name
        self.conn = sqlite3.connect(self.db_name, check_same_thread=False)
        self.curr = self.conn.cursor()
        self._create_table()

    def _create_table(self):
        self.curr.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def user_exists(self, username):
        self.curr.execute("SELECT 1 FROM users WHERE username = ?", (username,))
        return self.curr.fetchone() is not None

    def add_user(self, username, password):
        if not username or not password or self.user_exists(username):
            return False
        self.curr.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, password),
        )
        self.conn.commit()
        return True

    def verify_user(self, username, password):
        self.curr.execute(
            "SELECT password FROM users WHERE username = ?",
            (username,),
        )
        row = self.curr.fetchone()
        return row is not None and row[0] == password

    def delete_user(self, username):
        if not self.user_exists(username):
            return False
        self.curr.execute("DELETE FROM users WHERE username = ?", (username,))
        self.conn.commit()
        return True

    def close(self):
        self.conn.close()


