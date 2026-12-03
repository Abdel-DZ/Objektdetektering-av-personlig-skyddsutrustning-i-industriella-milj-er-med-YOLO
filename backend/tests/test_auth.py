import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from infrastructure.persistence.db import Base, engine, SessionLocal, ensure_schema
from domain.entities.users import User  # noqa: F401  (register table)
import domain.entities.incident  # noqa: F401
from dto.user_dto import CreateUserDTO
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from api.auth_api import router as auth_router
from api.users_api import router as users_router
from api.incident_api import router as incident_router
from api.liveview_api import router as liveview_router


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    db = SessionLocal()
    repo = UserRepositoryImpl(db)
    repo.create_user(CreateUserDTO(email="admin@test.se", password="secret1",
                                   full_name="Admin", role="admin"))
    repo.create_user(CreateUserDTO(email="op@test.se", password="secret2",
                                   full_name="Op", role="operator"))
    db.close()

    app = FastAPI()
    for r in (auth_router, users_router, incident_router, liveview_router):
        app.include_router(r)
    return TestClient(app)


def login(client, email, password):
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_endpoints_require_token(client):
    assert client.get("/incidents/").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_wrong_password(client):
    res = client.post("/auth/login", json={"email": "admin@test.se", "password": "nope"})
    assert res.status_code == 401


def test_me_has_role_and_no_password_hash(client):
    me = client.get("/auth/me", headers=login(client, "admin@test.se", "secret1")).json()
    assert me["role"] == "admin" and "password" not in me


def test_roles(client):
    admin = login(client, "admin@test.se", "secret1")
    op = login(client, "op@test.se", "secret2")
    new_user = {"email": "x@test.se", "password": "abcdef", "full_name": "X"}

    assert client.post("/users/", json=new_user, headers=op).status_code == 403
    assert client.post("/users/", json=new_user, headers=admin).status_code == 200
    login(client, "x@test.se", "abcdef")  # stored hashed, can log in

    assert client.post("/realtime/ppe-profile", json={"profile": "x"}, headers=op).status_code == 403


def test_websocket_rejects_bad_token(client):
    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect("/realtime/ws?token=bad") as ws:
            ws.receive_text()
    assert exc.value.code == 1008
