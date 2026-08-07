import sqlite3
from logger import logger

API_DB = 'api_db.sqlite'


def init_api_db():
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS api_keys (id INTEGER PRIMARY KEY AUTOINCREMENT, hash TEXT, permissions TEXT, name TEXT)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS api_accesslog (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, level TEXT, ip_addr TEXT, method TEXT, key_id TEXT, path TEXT, endpoint TEXT, status INTEGER, message TEXT)''')
    conn.commit()
    conn.close()