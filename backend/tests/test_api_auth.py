from fastapi.testclient import TestClient

from app.core.config import get_settings

EMAIL = "api-tester@sentinel.dev"
PASSWORD = "a-genuinely-strong-password"


def test_register_returns_201_and_never_leaks_password_hash(client: TestClient):
    response = client.post("/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == EMAIL
    assert "password" not in body
    assert "password_hash" not in body


def test_register_rejects_short_password(client: TestClient):
    response = client.post("/api/v1/auth/register", json={"email": EMAIL, "password": "short"})

    assert response.status_code == 422  # Pydantic validation, not a 500


def test_login_sets_httponly_session_cookie(client: TestClient):
    client.post("/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD})

    response = client.post("/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 200
    cookie_name = get_settings().session_cookie_name
    assert cookie_name in response.cookies
    # httpx's cookie jar doesn't expose flags directly — check the raw header.
    set_cookie_header = response.headers["set-cookie"]
    assert "HttpOnly" in set_cookie_header
    assert "SameSite=lax" in set_cookie_header


def test_login_rejects_wrong_password(client: TestClient):
    client.post("/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD})

    response = client.post(
        "/api/v1/auth/login", json={"email": EMAIL, "password": "wrong-password"}
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert "request_id" in response.json()["error"]


def test_me_requires_authentication(client: TestClient):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


def test_me_rejects_garbage_cookie_value(client: TestClient):
    client.cookies.set(get_settings().session_cookie_name, "not-a-real-session-token")

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


def test_me_returns_current_user_when_authenticated(client: TestClient):
    client.post("/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD})
    client.post("/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


def test_logout_clears_the_session(client: TestClient):
    client.post("/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD})
    client.post("/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})

    logout_response = client.post("/api/v1/auth/logout")
    assert logout_response.status_code == 204

    me_response = client.get("/api/v1/auth/me")
    assert me_response.status_code == 401


def test_health_endpoint_requires_no_authentication(client: TestClient):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
