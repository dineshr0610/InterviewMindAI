"""Authentication, authorization, IDOR, rate-limit and header tests. Real auth dependency, real SQLite, real routes."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select, text

from app.core import auth as auth_mod
from app.core.config import settings
from tests.test_e2e_four_stages import client, data  # noqa: F401  (fixture: real routes + temp SQLite)

pytestmark = pytest.mark.real_auth

PW = "correct-horse-battery-9"


async def register(client, email, name="Alice Example", password=PW):
    r = await client.post("/api/auth/register", json={"email": email, "password": password, "display_name": name})
    return r


async def token_for(client, email, name="Alice Example"):
    r = await register(client, email, name)
    assert r.status_code == 201, r.text
    return r.json()["data"]["access_token"]


def H(token):
    return {"Authorization": f"Bearer {token}"}


async def start(client, token, name="Alice Example"):
    r = await client.post("/api/interview/start", headers=H(token),
                          json={"candidate_name": name, "role": "Backend Developer", "difficulty": "Easy"})
    assert r.status_code == 201, r.text
    return r.json()["data"]["interview_id"]


# ------------------------------------------------------------------ accounts
async def test_register_login_me_and_password_is_stored_hashed(client):
    r = await register(client, "Alice@Example.com")
    assert r.status_code == 201
    body = r.json()["data"]
    assert body["user"]["email"] == "alice@example.com" and body["user"]["role"] == "candidate"
    assert "password" not in str(body).lower().replace("password_hash", "")
    login = await client.post("/api/auth/login", json={"email": "ALICE@example.com", "password": PW})
    assert login.status_code == 200
    me = await client.get("/api/auth/me", headers=H(login.json()["data"]["access_token"]))
    assert me.status_code == 200 and me.json()["data"]["display_name"] == "Alice Example"
    # stored value is a salted scrypt hash, never the password
    from app.core.dependencies import get_db_session
    from main import app

    async for db in app.dependency_overrides[get_db_session]():
        stored = (await db.execute(text("SELECT password_hash FROM users"))).scalar_one()
    assert stored.startswith("scrypt$") and PW not in stored


@pytest.mark.parametrize("payload,code", [
    ({"email": "not-an-email", "password": PW, "display_name": "Al"}, 422),
    ({"email": "a@example.com", "password": "short1", "display_name": "Al"}, 422),
    ({"email": "a@example.com", "password": "alllettersnodigits", "display_name": "Al"}, 422),
    ({"email": "a@example.com", "password": PW, "display_name": " "}, 422),
    ({}, 422),
])
async def test_registration_validation(client, payload, code):
    assert (await client.post("/api/auth/register", json=payload)).status_code == code


async def test_duplicate_email_is_rejected(client):
    assert (await register(client, "dup@example.com")).status_code == 201
    assert (await register(client, "DUP@example.com")).status_code == 409


async def test_wrong_password_and_unknown_user_look_identical(client):
    await register(client, "real@example.com")
    bad_pw = await client.post("/api/auth/login", json={"email": "real@example.com", "password": "wrong-password-1"})
    no_user = await client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "wrong-password-1"})
    assert bad_pw.status_code == no_user.status_code == 401
    assert bad_pw.json()["message"] == no_user.json()["message"]


# ------------------------------------------------------------------ tokens
PROTECTED = [
    ("get", "/api/auth/me"), ("post", "/api/interview/resume/analyze"), ("post", "/api/interview/start"),
    ("post", "/api/interview/answer"), ("get", f"/api/interview/{uuid.uuid4()}"),
    ("get", f"/api/interview/{uuid.uuid4()}/history"), ("get", f"/api/interview/{uuid.uuid4()}/assessment"),
    ("post", f"/api/interview/{uuid.uuid4()}/end"), ("get", "/api/interview/candidate/Alice/progress"),
    ("post", "/api/coding/sessions"), ("get", f"/api/coding/sessions/{uuid.uuid4()}"),
    ("get", f"/api/coding/interviews/{uuid.uuid4()}/sessions"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
async def test_endpoints_require_a_token(client, method, path):
    r = await getattr(client, method)(path)
    assert r.status_code == 401, (path, r.status_code)
    r = await getattr(client, method)(path, headers=H("not.a.jwt"))
    assert r.status_code == 401


async def test_public_endpoints_stay_public(client):
    assert (await client.get("/api/health")).status_code == 200
    assert (await client.get("/api/interview/roles")).status_code == 200
    assert (await client.get("/api/coding/languages")).status_code == 200


async def test_expired_tampered_and_revoked_tokens_are_rejected(client):
    token = await token_for(client, "tok@example.com")
    assert (await client.get("/api/auth/me", headers=H(token))).status_code == 200
    uid = jwt.decode(token, options={"verify_signature": False})["sub"]
    expired, _ = auth_mod.create_access_token(uuid.UUID(uid), 0, ttl_minutes=-5)
    r = await client.get("/api/auth/me", headers=H(expired))
    assert r.status_code == 401 and "expired" in r.json()["message"].lower()
    forged = jwt.encode({"sub": uid, "ver": 0, "iat": datetime.now(timezone.utc),
                         "exp": datetime.now(timezone.utc) + timedelta(hours=1)}, "x" * 40, algorithm="HS256")
    assert (await client.get("/api/auth/me", headers=H(forged))).status_code == 401
    none_alg = jwt.encode({"sub": uid, "ver": 0, "exp": datetime.now(timezone.utc) + timedelta(hours=1)}, None, algorithm="none")
    assert (await client.get("/api/auth/me", headers=H(none_alg))).status_code == 401
    ghost, _ = auth_mod.create_access_token(uuid.uuid4(), 0)
    assert (await client.get("/api/auth/me", headers=H(ghost))).status_code == 401
    assert (await client.post("/api/auth/logout-all", headers=H(token))).status_code == 200
    assert (await client.get("/api/auth/me", headers=H(token))).status_code == 401  # old token revoked
    fresh = await client.post("/api/auth/login", json={"email": "tok@example.com", "password": PW})
    assert (await client.get("/api/auth/me", headers=H(fresh.json()["data"]["access_token"]))).status_code == 200


# ------------------------------------------------------------------ ownership / IDOR
async def test_user_cannot_read_or_change_another_users_interview(client):
    a = await token_for(client, "a@example.com", "Alice Example")
    b = await token_for(client, "b@example.com", "Bob Example")
    iid = await start(client, a)
    for method, path, body in [
        ("get", f"/api/interview/{iid}", None), ("get", f"/api/interview/{iid}/history", None),
        ("get", f"/api/interview/{iid}/assessment", None), ("post", f"/api/interview/{iid}/end", None),
        ("post", "/api/interview/answer", {"interview_id": iid, "answer": "a perfectly fine long answer text"}),
        ("post", f"/api/interview/{iid}/coding/problem", {}),
    ]:
        kwargs = {"json": body} if body is not None else {}
        r = await getattr(client, method)(path, headers=H(b), **kwargs)
        assert r.status_code == 404, (path, r.status_code, r.text[:120])  # not 403: existence is not revealed
        assert r.json()["error_code"] == "INTERVIEW_NOT_FOUND"
    # the owner still can
    assert (await client.get(f"/api/interview/{iid}", headers=H(a))).status_code == 200
    r = await client.post("/api/interview/answer", headers=H(a),
                          json={"interview_id": iid, "answer": "a perfectly fine long answer text"})
    assert r.status_code == 200


async def test_progress_never_selects_data_by_candidate_name(client):
    a = await token_for(client, "pa@example.com", "Alice Example")
    b = await token_for(client, "pb@example.com", "Bob Example")
    iid = await start(client, a)
    assert (await client.post(f"/api/interview/{iid}/end", headers=H(a))).status_code == 200
    own = (await client.get("/api/interview/candidate/anything/progress", headers=H(a))).json()["data"]
    assert own["assessment_count"] == 1 and own["assessments"][0]["interview_id"] == iid
    stolen = (await client.get("/api/interview/candidate/Alice Example/progress", headers=H(b))).json()["data"]
    assert stolen["assessment_count"] == 0 and stolen["assessments"] == []


async def test_ownerless_legacy_interviews_are_admin_only(client, monkeypatch):
    from app.core.dependencies import get_db_session
    from main import app

    a = await token_for(client, "la@example.com")
    iid = await start(client, a)
    async for db in app.dependency_overrides[get_db_session]():
        await db.execute(text("UPDATE interviews SET user_id = NULL"))
        await db.commit()
    assert (await client.get(f"/api/interview/{iid}", headers=H(a))).status_code == 404
    monkeypatch.setattr(settings, "AUTH_ADMIN_EMAILS", "boss@example.com")
    admin = await token_for(client, "boss@example.com", "Boss Person")
    assert (await client.get(f"/api/interview/{iid}", headers=H(admin))).status_code == 200


async def test_coding_session_is_bound_to_its_owner_even_with_a_stolen_session_token(client):
    a = await token_for(client, "ca@example.com")
    b = await token_for(client, "cb@example.com", "Bob Example")
    iid = await start(client, a)
    await client.post(f"/api/interview/{iid}/end", headers=H(a))
    r = await client.post("/api/coding/sessions", headers=H(b), json={"interview_id": iid})
    assert r.status_code == 404
    r = await client.post("/api/coding/sessions", headers=H(a), json={"interview_id": iid})
    assert r.status_code == 201, r.text
    sid, session_token = r.json()["data"]["session"]["session_id"], r.json()["data"]["session_token"]
    ok = await client.get(f"/api/coding/sessions/{sid}", headers={**H(a), "X-Coding-Session-Token": session_token})
    assert ok.status_code == 200
    stolen = await client.get(f"/api/coding/sessions/{sid}", headers={**H(b), "X-Coding-Session-Token": session_token})
    assert stolen.status_code == 404
    assert (await client.get(f"/api/coding/interviews/{iid}/sessions", headers=H(b))).status_code == 404


# ------------------------------------------------------------------ admin
async def test_admin_endpoints_need_an_admin(client, monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "k" * 24)
    user = await token_for(client, "plain@example.com")
    assert (await client.get("/api/admin/coding/execution")).status_code == 401
    assert (await client.get("/api/admin/coding/execution", headers=H(user))).status_code == 403
    assert (await client.get("/api/admin/coding/execution", headers={"X-Admin-Key": "wrong" * 5})).status_code == 401
    assert (await client.get("/api/admin/coding/execution", headers={"X-Admin-Key": "k" * 24})).status_code == 200
    monkeypatch.setattr(settings, "AUTH_ADMIN_EMAILS", "root@example.com")
    admin = await token_for(client, "root@example.com", "Root Admin")
    assert (await client.get("/api/admin/coding/execution", headers=H(admin))).status_code == 200


# ------------------------------------------------------------------ rate limits & headers
async def test_login_is_rate_limited_against_brute_force(client):
    codes = [(await client.post("/api/auth/login", json={"email": "x@example.com", "password": "guess-number-1"})).status_code
             for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]


async def test_registration_is_rate_limited(client):
    codes = [(await register(client, f"u{i}@example.com")).status_code for i in range(7)]
    assert codes[:5] == [201] * 5 and codes[5:] == [429, 429]


async def test_start_and_upload_are_limited_per_user_but_not_across_users(client):
    a = await token_for(client, "ra@example.com")
    b = await token_for(client, "rb@example.com", "Bob Example")
    codes = []
    for _ in range(22):
        r = await client.post("/api/interview/start", headers=H(a), json={"candidate_name": "Alice Example", "role": "Backend Developer"})
        codes.append(r.status_code)
    assert codes[:20] == [201] * 20 and set(codes[20:]) == {429}
    assert (await client.post("/api/interview/start", headers=H(b),
                              json={"candidate_name": "Bob Example", "role": "Backend Developer"})).status_code == 201
    pdf = ("x.pdf", b"%PDF-1.4 not really", "application/pdf")
    ups = [(await client.post("/api/interview/resume/upload", headers=H(b), files={"file": pdf})).status_code for _ in range(12)]
    assert ups[:10] == [400] * 10 and ups[10:] == [429, 429]  # 400 = rejected content, counted against the budget


async def test_429_carries_retry_after(client):
    for _ in range(10):
        await client.post("/api/auth/login", json={"email": "x@example.com", "password": "guess-number-1"})
    r = await client.post("/api/auth/login", json={"email": "x@example.com", "password": "guess-number-1"})
    assert r.status_code == 429 and int(r.headers["Retry-After"]) >= 1


async def test_security_headers_and_size_limit_and_cors(client):
    r = await client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert "strict-transport-security" not in r.headers
    https = await client.get("/api/health", headers={"x-forwarded-proto": "https"})
    assert "max-age" in https.headers["strict-transport-security"]
    docs = await client.get("/docs")
    assert "cdn.jsdelivr.net" in docs.headers["content-security-policy"]
    big = await client.post("/api/auth/login", content=b"{}", headers={"content-length": str(50 * 1024 * 1024),
                                                                       "content-type": "application/json"})
    assert big.status_code == 413
    evil = await client.options("/api/interview/start", headers={"Origin": "http://evil.example",
                                                                 "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in evil.headers
    ok = await client.options("/api/interview/start", headers={"Origin": "http://localhost:5173",
                                                               "Access-Control-Request-Method": "POST"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"


async def test_error_bodies_do_not_leak_internals(client):
    token = await token_for(client, "leak@example.com")
    r = await client.get(f"/api/interview/{uuid.uuid4()}", headers=H(token))
    assert "Traceback" not in r.text and "sqlalchemy" not in r.text.lower()
    r = await client.post("/api/interview/start", headers=H(token),
                          json={"candidate_name": "x'; DROP TABLE interviews;--", "role": "Backend Developer"})
    assert r.status_code == 201
    still = await client.get(f"/api/interview/{r.json()['data']['interview_id']}", headers=H(token))
    assert still.status_code == 200


async def test_guest_mode_needs_no_login_but_never_grants_admin(client, monkeypatch):
    """Default deployment (AUTH_REQUIRED=false): no sign-in, anonymous use works, admin endpoints stay closed."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "AUTH_REQUIRED", False)
    res = await client.get("/api/interview/00000000-0000-0000-0000-000000000001")
    assert res.status_code == 404                      # reached the handler (not 401): unknown interview
    res = await client.get("/api/coding/admin/problems")
    assert res.status_code in (401, 403, 404)          # guests are not administrators
    bad = await client.get("/api/interview/00000000-0000-0000-0000-000000000001",
                           headers={"Authorization": "Bearer abc.def.ghi"})
    assert bad.status_code == 401                      # a token that is sent must still be valid
