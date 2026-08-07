from datetime import datetime
import sqlite3
from db import API_DB


def access_log(level='warning', ip_addr='<none>', method='<none>',
               key_hash='<none>', path='<none>', endpoint='<none>', status='null', message='<none>'):
    timestamp = datetime.now().isoformat()

    with sqlite3.connect(API_DB) as conn:
        cur = conn.cursor()

        # Bezpečné načtení key_id
        cur.execute('SELECT id FROM api_keys WHERE hash = ?', (key_hash,))
        result = cur.fetchone()
        key_id = result[0] if result else '<none>'

        # Bezpečný insert
        cur.execute(
            '''
            INSERT INTO api_accesslog (timestamp, level, ip_addr, method, key_id, path, endpoint, status, message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (timestamp, level, ip_addr, method, key_id, path, endpoint, status, message)
        )
        conn.commit()
