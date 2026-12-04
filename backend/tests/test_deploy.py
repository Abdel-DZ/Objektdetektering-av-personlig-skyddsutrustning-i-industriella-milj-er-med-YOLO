import os
import sqlite3
import subprocess
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from engine import backup

HELPER = os.path.join(os.path.dirname(__file__), "..", "..", "deployment", "windows",
                      "setup_helper.py")


@pytest.fixture
def sqlite_db(tmp_path, monkeypatch):
    db = tmp_path / "app.db"
    con = sqlite3.connect(db)
    con.execute("create table t (x)")
    con.execute("insert into t values (42)")
    con.commit()
    con.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db}")
    monkeypatch.delenv("BACKUP_DIR", raising=False)
    return db


def test_backup_copies_database(sqlite_db):
    name = backup.backup_now()
    copy = os.path.join(backup.backup_dir(), name)
    assert backup.backup_dir() == str(sqlite_db.parent / "backups")
    assert sqlite3.connect(copy).execute("select x from t").fetchone() == (42,)
    assert backup.list_backups()[0]["name"] == name
    assert backup._has_backup_today()


def test_backup_keeps_newest(sqlite_db, monkeypatch):
    monkeypatch.setenv("BACKUP_KEEP", "2")
    folder = sqlite_db.parent / "backups"
    folder.mkdir()
    for old in ("app-20200101-000000.db", "app-20200102-000000.db", "app-20200103-000000.db"):
        (folder / old).write_bytes(b"")
    newest = backup.backup_now()
    assert [b["name"] for b in backup.list_backups()] == [newest, "app-20200103-000000.db"]


def test_backup_only_for_sqlite(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u@h/db")
    assert backup.db_file() is None
    with pytest.raises(RuntimeError):
        backup.backup_now()


def test_backup_api_admin_only(sqlite_db):
    from core.security import get_current_user
    from api.system_api import router
    app = FastAPI()
    app.include_router(router)
    role = {"value": "operator"}
    app.dependency_overrides[get_current_user] = lambda: type("U", (), {"role": role["value"]})()
    client = TestClient(app)
    assert client.get("/system/backups").status_code == 403
    role["value"] = "admin"
    assert client.get("/system/backups").json()["backups"] == []
    res = client.post("/system/backups").json()
    assert res["supported"] and len(res["backups"]) == 1


def test_env_file_created_once(tmp_path):
    (tmp_path / ".env.example").write_text(
        "SECRET_KEY=change-me\nDATABASE_URL=postgres://x\nCORS_ALLOWED_ORIGINS=http://a\nSMTP_HOST=\n",
        encoding="utf-8")
    subprocess.run([sys.executable, HELPER, "env", str(tmp_path)], check=True,
                   capture_output=True)
    text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "change-me" not in text and "SECRET_KEY=" in text
    assert "DATABASE_URL=sqlite:///./app.db" in text and "SMTP_HOST=" in text
    assert not text.startswith("﻿")              # the .env loader reads plain UTF-8
    subprocess.run([sys.executable, HELPER, "env", str(tmp_path)], check=True,
                   capture_output=True)
    assert (tmp_path / ".env").read_text(encoding="utf-8") == text   # never overwritten


def test_certificate(tmp_path):
    pytest.importorskip("cryptography")
    subprocess.run([sys.executable, HELPER, "cert", str(tmp_path), "fabrik-pc"], check=True,
                   capture_output=True)
    from cryptography import x509
    cert = x509.load_pem_x509_certificate((tmp_path / "certs" / "cert.pem").read_bytes())
    names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert "fabrik-pc" in names.get_values_for_type(x509.DNSName)
    assert (tmp_path / "certs" / "key.pem").exists()
