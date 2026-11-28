"""Notification dispatch tests, including an offline SMTP double."""

from __future__ import annotations

from typing import Any

from backend.config import Settings
from backend.services import notifications

EVENT = {
    "severity": "WARNING",
    "category": "Fire/Rescue",
    "score": 55,
    "reasoning": "Smoke alarm and distress language were detected.",
    "recommended_response": "Verify the situation and contact the fire service if confirmed.",
}
ANALYSIS = {"context": {"summary": "A smoke alarm and a call for help were detected."}}


def _user_settings(**overrides: Any) -> dict[str, Any]:
    values = {
        "notification_mode": "simulation",
        "email_enabled": 1,
        "sms_enabled": 0,
        "voice_enabled": 0,
        "email_recipient": "operator@example.com",
        "sms_recipient": "",
        "voice_recipient": "",
    }
    values.update(overrides)
    return values


def test_build_message_contains_the_evidence():
    subject, body, voice = notifications.build_message(EVENT, ANALYSIS)
    assert subject == "AudioMind WARNING alert - Fire/Rescue"
    assert "55/100" in body
    assert "Smoke alarm" in body
    assert "not a certified emergency service" in body
    assert "AudioMind alert" in voice
    assert "55 out of 100" in voice


def test_simulation_mode_never_opens_a_connection(settings: Settings):
    result = notifications.dispatch(
        settings, _user_settings(), EVENT, ANALYSIS, channels=["email", "sms", "voice"]
    )
    assert result["mode"] == "simulation"
    assert result["status"] == "simulated"
    assert len(result["channels"]) == 3
    assert {item["status"] for item in result["channels"]} == {"simulated"}
    assert all(item["provider_id"] is None for item in result["channels"])


def test_live_mode_without_credentials_records_failure(settings: Settings):
    settings.smtp_username = ""
    settings.smtp_password = ""
    settings.twilio_account_sid = ""
    settings.twilio_auth_token = ""
    result = notifications.dispatch(
        settings,
        _user_settings(sms_recipient="+1 555 0101"),
        EVENT,
        ANALYSIS,
        channels=["email", "sms"],
        mode="live",
    )
    assert result["mode"] == "live"
    assert result["status"] == "failed"
    details = " ".join(item["detail"] for item in result["channels"])
    assert "SMTP credentials are not configured" in details
    assert "Twilio SMS credentials are not configured" in details


def test_no_enabled_channel_is_a_failure(settings: Settings):
    result = notifications.dispatch(
        settings,
        _user_settings(email_enabled=0, sms_enabled=0, voice_enabled=0),
        EVENT,
        ANALYSIS,
    )
    assert result["status"] == "failed"
    assert result["channels"] == []
    assert "No notification channel is enabled" in result["log"][0]["detail"]


def test_smtp_delivery_uses_the_configured_server(settings: Settings, monkeypatch):
    settings.smtp_username = "mailer@example.com"
    settings.smtp_password = "secret"
    settings.smtp_from = "alerts@example.com"
    settings.smtp_host = "smtp.example.com"
    settings.smtp_port = 587
    captured: list[Any] = []

    class FakeSMTP:
        def __init__(self, host: str, port: int, timeout: int = 30):
            assert host == "smtp.example.com"
            assert port == 587

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self, context=None):
            captured.append(("starttls", context is not None))

        def login(self, username: str, password: str):
            captured.append(("login", username, password))

        def send_message(self, message):
            body = message.get_body(preferencelist=("plain",)).get_content()
            captured.append(("message", message["To"], message["Subject"], body))

    monkeypatch.setattr(notifications.smtplib, "SMTP", FakeSMTP)

    result = notifications._email(
        settings,
        "operator@example.com",
        "AudioMind WARNING alert",
        "Body text",
        simulation=False,
    )
    assert result["status"] == "sent", result
    assert result["recipient"] == "operator@example.com"
    assert ("login", "mailer@example.com", "secret") in captured
    message = next(item for item in captured if item[0] == "message")
    assert message[1] == "operator@example.com"
    assert message[2] == "AudioMind WARNING alert"
    assert "Body text" in message[3]


def test_smtp_exception_is_returned_as_a_failure(settings: Settings, monkeypatch):
    settings.smtp_username = "mailer@example.com"
    settings.smtp_password = "secret"

    class BrokenSMTP:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self, context=None):
            pass

        def login(self, username: str, password: str):
            raise RuntimeError("SMTP login rejected")

        def send_message(self, message):
            raise AssertionError("send_message should not run")

    monkeypatch.setattr(notifications.smtplib, "SMTP", BrokenSMTP)
    result = notifications._email(
        settings, "operator@example.com", "Subject", "Body", simulation=False
    )
    assert result["status"] == "failed"
    assert "RuntimeError" in result["detail"]
    assert "SMTP login rejected" in result["detail"]


def test_operator_note_is_prefixed_to_the_email(settings: Settings, monkeypatch):
    settings.smtp_username = "mailer@example.com"
    settings.smtp_password = "secret"
    captured: list[str] = []

    class FakeSMTP:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self, context=None):
            pass

        def login(self, username: str, password: str):
            pass

        def send_message(self, message):
            captured.append(message.get_body(preferencelist=("plain",)).get_content())

    monkeypatch.setattr(notifications.smtplib, "SMTP", FakeSMTP)
    result = notifications.dispatch(
        settings,
        _user_settings(),
        EVENT,
        ANALYSIS,
        channels=["email"],
        mode="live",
        message="Operator note: checked the hallway camera.",
    )
    assert result["status"] == "sent"
    assert captured
    assert "Operator note: checked the hallway camera." in captured[0]
    assert "AudioMind emergency notification" in captured[0]
