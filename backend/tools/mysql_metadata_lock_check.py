"""Validate MySQL metadata-lock behavior on the isolated validation database."""
from __future__ import annotations

import json
import os
import threading
import time

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

PASSWORD = os.environ["DB_PASSWORD"]
USER = os.environ.get("DB_USER", "boutique_user")
HOST = os.environ.get("DB_HOST", "127.0.0.1")
PORT = int(os.environ.get("DB_PORT", "3306"))
DB_NAME = os.environ.get("DB_NAME", "boutique_db")
URL = f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}?charset=utf8mb4"


def main() -> None:
    db_engine = create_engine(URL, pool_pre_ping=True, pool_size=4, max_overflow=0)
    reader_ready = threading.Event()
    release_reader = threading.Event()
    result: dict[str, object] = {}

    def hold_metadata_read_lock() -> None:
        with db_engine.connect() as connection:
            transaction = connection.begin()
            connection.execute(text("SELECT id FROM sales LIMIT 1"))
            reader_ready.set()
            release_reader.wait(timeout=15)
            transaction.commit()

    reader = threading.Thread(target=hold_metadata_read_lock, daemon=True)
    reader.start()
    reader_ready.wait(timeout=5)

    with db_engine.connect() as ddl_connection:
        ddl_connection.execute(text("SET SESSION lock_wait_timeout=2"))
        started = time.perf_counter()
        try:
            ddl_connection.execute(text("ALTER TABLE sales COMMENT='Phase 12 metadata lock check'"))
            result["blocked_while_reader_open"] = False
        except OperationalError as error:
            result["blocked_while_reader_open"] = "1205" in str(error.orig) or "lock wait timeout" in str(error).lower()
            result["blocked_error"] = str(error.orig)
        result["blocked_seconds"] = round(time.perf_counter() - started, 3)

    release_reader.set()
    reader.join(timeout=10)
    with db_engine.begin() as connection:
        connection.execute(text("ALTER TABLE sales COMMENT=''"))
    result["ddl_succeeded_after_release"] = True
    print(json.dumps(result, indent=2))
    db_engine.dispose()


if __name__ == "__main__":
    main()
