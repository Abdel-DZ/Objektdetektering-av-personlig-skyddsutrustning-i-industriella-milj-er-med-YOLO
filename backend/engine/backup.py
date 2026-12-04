# engine/backup.py

# ------------------------------------------------------------
# DATABASE BACKUP (SQLite)
# A copy of the database is made once a day (and on demand from the
# app) into backend/backups/. The newest BACKUP_KEEP copies are kept
# (default 14). SQLite's own backup function is used, so the copy is
# consistent even while the cameras are writing.
#
# Restore: stop SafetyVision, replace app.db with a copy, start again.
#
# BACKUP_DIR  - folder for the copies (default: "backups" next to the db)
# BACKUP_KEEP - how many copies to keep
# ------------------------------------------------------------

import logging
import os
import sqlite3
import threading
from datetime import datetime

from core.config import DATABASE_URL

logger = logging.getLogger(__name__)

CHECK_EVERY_SECONDS = 3600
_lock = threading.Lock()
_stop = threading.Event()
last_error = None


def db_file():
    """Path of the SQLite file, or None for other databases (e.g. PostgreSQL)."""
    url = os.getenv("DATABASE_URL", DATABASE_URL)
    if not url.startswith("sqlite:///"):
        return None
    return os.path.abspath(url[len("sqlite:///"):])


def backup_dir():
    db = db_file()
    return os.path.abspath(os.getenv("BACKUP_DIR") or
                           os.path.join(os.path.dirname(db or "."), "backups"))


def keep_count():
    try:
        return max(1, int(os.getenv("BACKUP_KEEP", "14")))
    except ValueError:
        return 14


def list_backups():
    folder = backup_dir()
    if not os.path.isdir(folder):
        return []
    out = []
    for name in os.listdir(folder):
        if name.startswith("app-") and name.endswith(".db"):
            path = os.path.join(folder, name)
            out.append({"name": name, "size_mb": round(os.path.getsize(path) / 2**20, 2),
                        "created": datetime.fromtimestamp(os.path.getmtime(path)).isoformat(
                            timespec="seconds")})
    return sorted(out, key=lambda b: b["name"], reverse=True)


def backup_now():
    """Make one copy now; returns its file name. Raises if not possible."""
    global last_error
    db = db_file()
    if db is None:
        raise RuntimeError("Säkerhetskopiering i appen fungerar bara med SQLite.")
    with _lock:
        try:
            folder = backup_dir()
            os.makedirs(folder, exist_ok=True)
            name = f"app-{datetime.now().strftime('%Y%m%d-%H%M%S')}.db"
            final = os.path.join(folder, name)
            tmp = final + ".tmp"
            src = sqlite3.connect(db)
            try:
                dst = sqlite3.connect(tmp)
                try:
                    src.backup(dst)
                finally:
                    dst.close()
            finally:
                src.close()
            os.replace(tmp, final)
            _prune(folder)
            last_error = None
            logger.info(f"Database backup: {final}")
            return name
        except Exception as e:
            last_error = str(e)
            logger.error(f"Database backup failed: {e}")
            raise


def _prune(folder):
    for old in list_backups()[keep_count():]:
        try:
            os.remove(os.path.join(folder, old["name"]))
        except OSError as e:
            logger.warning(f"Could not remove old backup {old['name']}: {e}")


def _has_backup_today():
    today = datetime.now().strftime("%Y%m%d")
    return any(b["name"].startswith(f"app-{today}") for b in list_backups())


def _daily_loop():
    while not _stop.is_set():
        if not _has_backup_today():
            try:
                backup_now()
            except Exception:
                pass            # logged in backup_now; try again next hour
        _stop.wait(CHECK_EVERY_SECONDS)


def start_daily_backups():
    if db_file() is None:
        logger.info("Not SQLite: in-app backups are off (use the database's own tools).")
        return
    _stop.clear()
    threading.Thread(target=_daily_loop, name="daily-backup", daemon=True).start()


def stop_daily_backups():
    _stop.set()
