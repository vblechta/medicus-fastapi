# import os
import sys
import secrets
import hashlib
from datetime import datetime
import sqlite3
from db import API_DB
from logger import logger
from tabulate import tabulate
from main import version, app

def add_api_key(permissions, name):
    perms = [p.strip() for p in permissions.split(',')]
    # valid_perms = [route.path for route in app.routes]
    valid_perms = [route.endpoint.__name__ for route in app.routes if hasattr(route, "endpoint")]
    invalid_perms = [p for p in perms if p not in valid_perms]
    if invalid_perms:
        print(f"Neplatna prava: {', '.join(invalid_perms)} \n Dostupna prava: {', '.join(valid_perms)}")
        sys.exit(1)
    api_key = secrets.token_urlsafe(32)
    api_key_hashed = hashlib.sha256(api_key.encode()).hexdigest()
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO api_keys (hash, permissions, name) VALUES (?, ?, ?)', (api_key_hashed, permissions, name))
        conn.commit()
        print(f"API klic byl uspesne vytvoren!\nServer uklada pouze hashe.\n[POZOR]: KLIC SI IHNED POZNAMENEJTE! NENI MOZNE JEJ ZNOVU ZOBRAZIT!")
        print(f"\nAPI klic: {api_key}")
        api_key = 0
        logger.info(f"[CLI] Added API key with name: {name}")
    except sqlite3.IntegrityError:
        print("Klic jiz existuje.")
    finally:
        conn.close()
        sys.exit(0)

def delete_api_key(name):
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    cur.execute('DELETE FROM api_keys WHERE name = ?', (name,))
    conn.commit()
    if cur.rowcount:
        print("API klic smazan.")
        logger.info(f"[CLI] API key was deleted: {name}")
    else:
        print("API klic nenalezen.")
    conn.close()
    sys.exit(0)

def list_api_keys():
    logger.info(f"[CLI] List of API keys was shown")
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    cur.execute('SELECT hash, permissions, name FROM api_keys')
    keys = cur.fetchall()
    print(f"hash_klice, [nazev], prava")
    print(f"--------------------------")
    if not keys:
        print("V databázi nejsou žádné API klíče.")
    else:
        for key in keys:
            print(f"{key[0]} [{key[2]}] {key[1]}")
    conn.close()
    sys.exit(0)

def access_log():
    print(f"Nacitam accesslog...\n")
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    cur.execute('''
        SELECT
        al.timestamp,
        al.level,
        al.ip_addr,
        al.method,
        al.key_id,
        k.name AS key_name,
        al.path,
        al.endpoint,
        al.status,
        al.message
        FROM api_accesslog al
        LEFT JOIN api_keys k ON al.key_id = k.id
        ORDER BY al.timestamp DESC
        ''')
    accesslog = cur.fetchall()
    headers = [description[0] for description in cur.description]
    conn.close()
    if not accesslog:
        print("Accesslog neobsahuje žádné záznamy.")
    else:
        # Convert ISO timestamp to readable format
        readable_rows = []
        for row in accesslog:
            row = list(row)
            try:
                row[0] = datetime.fromisoformat(row[0]).strftime('%d.%m.%Y %H:%M:%S')
            except Exception:
                pass  # fallback in case timestamp is already clean or invalid
            readable_rows.append(row)
        print(tabulate(readable_rows, headers=headers, tablefmt="simple"))
    sys.exit(0)


def cli_header():
    print(f"┌─────────────┐\n│ MEDICUS API │ v"+version+"\n└─────────────┘")



if __name__ == '__main__':
    helptext = "Pouziti:\n  key-add <prava> <nazev>\n  key-delete <nazev>\n  key-list\n  access-log"
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == 'key-add' and len(sys.argv) == 4:
            add_api_key(sys.argv[2], sys.argv[3])
        elif cmd == 'key-delete' and len(sys.argv) == 3:
            delete_api_key(sys.argv[2])
        elif cmd == 'key-list':
            list_api_keys()
        elif cmd == 'access-log':
            access_log()
        else:
            print(helptext)
            sys.exit()
    else:
        print(helptext)
        sys.exit()