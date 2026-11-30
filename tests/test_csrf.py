from helpers import ALICE


def test_bearer_request_with_unrelated_cookie_is_accepted(client):
    client.set_cookie("analytics_id", "abc123")
    resp = client.post("/orders", json={"event_id": "evt_jazz", "quantity": 1}, headers=ALICE)
    assert resp.status_code == 201


def test_cookie_request_without_bearer_token_needs_csrf_token(client):
    client.set_cookie("session", "abc123")
    resp = client.post("/orders", json={"event_id": "evt_jazz", "quantity": 1})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_request_without_cookies_or_token_still_requires_sign_in(client):
    resp = client.post("/orders", json={"event_id": "evt_jazz", "quantity": 1})
    assert resp.status_code == 401
