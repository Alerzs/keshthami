#!/bin/sh
set -eu

python <<'PY'
import os
import socket
import time

host = os.environ.get('POSTGRES_HOST', 'localhost')
port = int(os.environ.get('POSTGRES_PORT', '5432'))

for _ in range(60):
    try:
        with socket.create_connection((host, port), timeout=2):
            break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit(f'PostgreSQL is not reachable at {host}:{port}')
PY

python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput
exec "$@"
