# config.py
import os
import sys

required_env_vars = [
    'MEDICUS_FDB_HOST',
    'MEDICUS_FDB_PATH',
    'MEDICUS_FDB_USER',
    'MEDICUS_FDB_PASSWORD',
    'MEDICUS_FDB_CHARSET',
    'API_SSL'
]

missing_vars = [var for var in required_env_vars if not os.getenv(var)]
if missing_vars:
    print(f"These environment variables are missing: {', '.join(missing_vars)}")
    sys.exit(1)


DB_CONFIG = {
    'database': f"{os.getenv('MEDICUS_FDB_HOST')}:{os.getenv('MEDICUS_FDB_PATH')}",
    'user': os.getenv('MEDICUS_FDB_USER'),
    'password': os.getenv('MEDICUS_FDB_PASSWORD'),
    'charset': os.getenv('MEDICUS_FDB_CHARSET', 'UTF8')
}

