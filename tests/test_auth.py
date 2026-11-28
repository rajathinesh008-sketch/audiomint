"""Authentication, profile, and settings API tests."""

from __future__ import annotations


def test_health_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "AudioMind"
    assert body["ai_mode"] == "heuristic"
    assert body["notification_mode"] == "simulation"
    assert body["users"] == 0


def test_register_returns_session_and_public_user(client):
    response = client.post(
        "/api/auth/register",
        json={
            "username": "alice",
            "email": "Alice@Example.com",
            "password": "StrongPass9",
            "full_name": "Alice Analyst",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "Bearer"
    assert body["token"]
    assert body["user"]["username"] == "alice"
    assert body["user"]["email"] == "alice@example.com"
    assert "password_hash" not in body["user"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['token']}"})
    assert me.status_code == 200
    assert me.json()["user"]["full_name"] == "Alice Analyst"


def test_register_rejects_invalid_input(client):
    short_password = client.post(
        "/api/auth/register",
        json={"username": "bob", "email": "bob@example.com", "password": "short"},
    )
    assert short_password.status_code == 422

    weak_password = client.post(
        "/api/auth/register",
        json={"username": "bob", "email": "bob@example.com", "password": "onlyletters"},
    )
    assert weak_password.status_code == 422

    bad_email = client.post(
        "/api/auth/register",
        json={"username": "bob", "email": "not-an-email", "password": "StrongPass9"},
    )
    assert bad_email.status_code == 422

    bad_username = client.post(
        "/api/auth/register",
        json={"username": "a b", "email": "bob@example.com", "password": "StrongPass9"},
    )
    assert bad_username.status_code == 422


def test_duplicate_registration_is_conflict(client, account):
    response = client.post(
        "/api/auth/register",
        json={
            "username": "analyst",
            "email": "other@example.com",
            "password": "StrongPass9",
        },
    )
    assert response.status_code == 409


def test_login_by_username_and_email(client, account):
    for identifier in ("analyst", "analyst@example.com"):
        response = client.post(
            "/api/auth/login",
            json={"username": identifier, "password": "StrongPass9"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["user"]["username"] == "analyst"


def test_login_rejects_wrong_password(client, account):
    response = client.post(
        "/api/auth/login",
        json={"username": "analyst", "password": "WrongPass9"},
    )
    assert response.status_code == 401


def test_me_requires_a_session(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_logout_revokes_the_token(client, account):
    headers, _ = account
    response = client.post("/api/auth/logout", headers=headers)
    assert response.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_profile_update_and_email_conflict(client, account, second_account):
    headers, _ = account
    second_headers, _ = second_account

    updated = client.put(
        "/api/profile",
        json={"full_name": "Updated Name", "phone": "+1 555 0100"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["user"]["full_name"] == "Updated Name"
    assert updated.json()["user"]["phone"] == "+1 555 0100"

    conflict = client.put(
        "/api/profile",
        json={"email": "observer@example.com"},
        headers=headers,
    )
    assert conflict.status_code == 409

    own_email = client.put(
        "/api/profile",
        json={"email": "analyst@example.com"},
        headers=headers,
    )
    assert own_email.status_code == 200

    client.cookies.clear()
    unauthorized = client.put("/api/profile", json={"full_name": "No Session"})
    assert unauthorized.status_code == 401


def test_change_password_keeps_current_session_and_revokes_others(client, account):
    headers, _ = account
    other_session = client.post(
        "/api/auth/login",
        json={"username": "analyst", "password": "StrongPass9"},
    ).json()["token"]

    wrong = client.post(
        "/api/profile/password",
        json={"current_password": "NotThePass9", "new_password": "NewStrongPass9"},
        headers=headers,
    )
    assert wrong.status_code == 400

    changed = client.post(
        "/api/profile/password",
        json={"current_password": "StrongPass9", "new_password": "NewStrongPass9"},
        headers=headers,
    )
    assert changed.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {other_session}"}).status_code
        == 401
    )

    old_login = client.post(
        "/api/auth/login", json={"username": "analyst", "password": "StrongPass9"}
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/auth/login", json={"username": "analyst", "password": "NewStrongPass9"}
    )
    assert new_login.status_code == 200


def test_settings_defaults_and_update(client, account):
    headers, _ = account
    response = client.get("/api/settings", headers=headers)
    assert response.status_code == 200
    settings = response.json()["settings"]
    assert settings["notification_mode"] == "simulation"
    assert settings["email_enabled"] is True
    assert settings["auto_notify_severity"] == "WARNING"

    updated = client.put(
        "/api/settings",
        json={
            "notification_mode": "live",
            "email_enabled": False,
            "sms_enabled": True,
            "sms_recipient": "+1 555 0101",
            "auto_notify_severity": "CRITICAL",
            "theme": "light",
        },
        headers=headers,
    )
    assert updated.status_code == 200
    body = updated.json()["settings"]
    assert body["notification_mode"] == "live"
    assert body["email_enabled"] is False
    assert body["sms_enabled"] is True
    assert body["auto_notify_severity"] == "CRITICAL"
    assert body["theme"] == "light"

    invalid = client.put(
        "/api/settings", json={"notification_mode": "carrier-pigeon"}, headers=headers
    )
    assert invalid.status_code == 422


def test_password_reset_flow(client, account):
    headers, _ = account
    request = client.post(
        "/api/auth/password-reset/request",
        json={"identifier": "analyst@example.com"},
    )
    assert request.status_code == 200
    body = request.json()
    assert body["expires_in"] == 600
    assert body["delivery"]["status"] == "simulated"
    code = body["debug_code"]
    assert len(code) == 6

    wrong = client.post(
        "/api/auth/password-reset/verify",
        json={"identifier": "analyst", "code": "000000", "new_password": "ResetPass9"},
    )
    assert wrong.status_code == 400

    verified = client.post(
        "/api/auth/password-reset/verify",
        json={"identifier": "analyst", "code": code, "new_password": "ResetPass9"},
    )
    assert verified.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    login = client.post(
        "/api/auth/login", json={"username": "analyst", "password": "ResetPass9"}
    )
    assert login.status_code == 200

    unknown = client.post(
        "/api/auth/password-reset/request",
        json={"identifier": "nobody@example.com"},
    )
    assert unknown.status_code == 200
    assert "debug_code" not in unknown.json()
