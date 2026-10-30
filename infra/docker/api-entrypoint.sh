#!/bin/sh
set -eu

echo "[workos-api] waiting for database…"
python - <<'PY'
import os, time
from sqlalchemy import create_engine, text

url = os.environ["DATABASE_URL"]
engine = create_engine(url, connect_args={"connect_timeout": 3})
for attempt in range(30):
    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
        print("[workos-api] database ready")
        break
    except Exception as exc:  # noqa: BLE001
        print(f"[workos-api] db not ready ({attempt+1}/30): {exc}")
        time.sleep(2)
else:
    raise SystemExit("database unavailable")
PY

echo "[workos-api] alembic upgrade head"
alembic upgrade head

if [ "${SEED_ON_START:-0}" = "1" ]; then
  echo "[workos-api] seeding…"
  python -m scripts.seed
fi

exec "$@"
