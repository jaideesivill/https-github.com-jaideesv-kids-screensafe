import sqlite3
import threading

conn = sqlite3.connect("screen_time.db", check_same_thread=False)
cursor = conn.cursor()
db_lock = threading.Lock()


def initialize_db():
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usage (
        app_name TEXT,
        seconds INTEGER,
        date TEXT
    )
    """)
    conn.commit()