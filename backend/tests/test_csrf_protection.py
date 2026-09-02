from fastapi.testclient import TestClient


def test_state_changing_request_without_client_header_is_rejected(client: TestClient):
    # The `client` fixture sends X-Sentinel-Client by default (real frontend
    # behavior) — this test explicitly strips it to simulate a cross-site
    # form/fetch that has no way to set a custom header.
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "attacker@sentinel.dev", "password": "irrelevant-password"},
        headers={"X-Sentinel-Client": ""},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "missing_client_header"


def test_get_requests_do_not_require_the_client_header(client: TestClient):
    # Safe (read-only) requests aren't a CSRF vector — only state-changing
    # ones are gated, so GET /health must work with no header at all.
    response = client.get("/health", headers={"X-Sentinel-Client": ""})

    assert response.status_code == 200
