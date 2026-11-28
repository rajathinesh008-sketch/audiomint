"""Email, SMS, and voice notification dispatch.

Simulation mode is the default and never contacts a provider.  Live mode
requires explicit credentials and records a failure rather than silently
pretending that a message was delivered.
"""

from __future__ import annotations

import base64
import json
import smtplib
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from typing import Any

from ..config import Settings


def _timestamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def build_message(event: dict[str, Any], analysis: dict[str, Any]) -> tuple[str, str, str]:
    severity = event.get("severity", "INFO")
    category = event.get("category", "General")
    score = event.get("score", 0)
    subject = f"AudioMind {severity} alert - {category}"
    summary = (
        analysis.get("context", {}).get("summary")
        or analysis.get("context", {}).get("scene_description")
        or "An AudioMind analysis produced an emergency assessment."
    )
    body = (
        f"AudioMind emergency notification\n\n"
        f"Severity: {severity}\n"
        f"Risk score: {score}/100\n"
        f"Category: {category}\n"
        f"Reason: {event.get('reasoning', '')}\n\n"
        f"Recommended response: {event.get('recommended_response', '')}\n\n"
        f"Summary: {summary}\n\n"
        "This is a decision-support alert from a prototype. It is not a certified "
        "emergency service. Verify the situation and contact professional emergency "
        "services when appropriate."
    )
    voice = (
        f"AudioMind alert. Severity {severity}. Risk score {score} out of 100. "
        f"Category {category}. {event.get('recommended_response', '')}"
    )
    return subject, body, voice


def _simulate(channel: str, recipient: str, detail: str) -> dict[str, Any]:
    return {
        "channel": channel,
        "status": "simulated",
        "recipient": recipient,
        "detail": detail,
        "provider_id": None,
        "timestamp": _timestamp(),
    }


def _email(
    settings: Settings,
    recipient: str,
    subject: str,
    body: str,
    simulation: bool,
) -> dict[str, Any]:
    if simulation:
        return _simulate("email", recipient or "(not configured)", "Email dispatch simulated; no SMTP connection was opened.")
    if not recipient:
        return {"channel": "email", "status": "failed", "recipient": "", "detail": "No email recipient configured.", "timestamp": _timestamp()}
    if not settings.smtp_username or not settings.smtp_password:
        return {"channel": "email", "status": "failed", "recipient": recipient, "detail": "SMTP credentials are not configured.", "timestamp": _timestamp()}

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.smtp_from or settings.smtp_username
    message["To"] = recipient
    message.set_content(body)
    message.add_alternative(
        "<html><body style='font-family:Arial,sans-serif'>"
        f"<h2 style='color:#b45309'>{subject}</h2>"
        f"<pre style='white-space:pre-wrap'>{body}</pre>"
        "</body></html>",
        subtype="html",
    )
    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=30) as server:
                server.login(settings.smtp_username, settings.smtp_password)
                server.send_message(message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
                if settings.smtp_use_tls:
                    server.starttls(context=ssl.create_default_context())
                server.login(settings.smtp_username, settings.smtp_password)
                server.send_message(message)
        return {"channel": "email", "status": "sent", "recipient": recipient, "detail": "Email delivered to the SMTP server.", "timestamp": _timestamp()}
    except Exception as exc:  # noqa: BLE001
        return {"channel": "email", "status": "failed", "recipient": recipient, "detail": f"{type(exc).__name__}: {exc}", "timestamp": _timestamp()}


def _twilio_post(settings: Settings, path: str, data: dict[str, str]) -> dict[str, Any]:
    url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/{path}"
    credentials = f"{settings.twilio_account_sid}:{settings.twilio_auth_token}".encode("utf-8")
    headers = {
        "Authorization": "Basic " + base64.b64encode(credentials).decode("ascii"),
        "Content-Type": "application/x-www-form-urlencoded",
    }
    body = urllib.parse.urlencode(data).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def _sms(settings: Settings, recipient: str, body: str, simulation: bool) -> dict[str, Any]:
    if simulation:
        return _simulate("sms", recipient or "(not configured)", "SMS dispatch simulated; no Twilio request was made.")
    if not recipient:
        return {"channel": "sms", "status": "failed", "recipient": "", "detail": "No SMS recipient configured.", "timestamp": _timestamp()}
    if not settings.twilio_enabled or not settings.twilio_from_number:
        return {"channel": "sms", "status": "failed", "recipient": recipient, "detail": "Twilio SMS credentials are not configured.", "timestamp": _timestamp()}
    try:
        result = _twilio_post(
            settings,
            "Messages.json",
            {"From": settings.twilio_from_number, "To": recipient, "Body": body[:1500]},
        )
        return {"channel": "sms", "status": "sent", "recipient": recipient, "detail": "SMS accepted by Twilio.", "provider_id": result.get("sid"), "timestamp": _timestamp()}
    except Exception as exc:  # noqa: BLE001
        return {"channel": "sms", "status": "failed", "recipient": recipient, "detail": f"{type(exc).__name__}: {exc}", "timestamp": _timestamp()}


def _voice(settings: Settings, recipient: str, message: str, simulation: bool) -> dict[str, Any]:
    if simulation:
        return _simulate("voice", recipient or "(not configured)", "Voice dispatch simulated; no Twilio request was made.")
    if not recipient:
        return {"channel": "voice", "status": "failed", "recipient": "", "detail": "No voice recipient configured.", "timestamp": _timestamp()}
    if not settings.twilio_enabled or not settings.twilio_voice_from:
        return {"channel": "voice", "status": "failed", "recipient": recipient, "detail": "Twilio Voice credentials are not configured.", "timestamp": _timestamp()}
    twiml = f"<Response><Say voice='alice'>{message[:1200]}</Say></Response>"
    try:
        result = _twilio_post(
            settings,
            "Calls.json",
            {"From": settings.twilio_voice_from, "To": recipient, "Twiml": twiml},
        )
        return {"channel": "voice", "status": "sent", "recipient": recipient, "detail": "Voice call accepted by Twilio.", "provider_id": result.get("sid"), "timestamp": _timestamp()}
    except Exception as exc:  # noqa: BLE001
        return {"channel": "voice", "status": "failed", "recipient": recipient, "detail": f"{type(exc).__name__}: {exc}", "timestamp": _timestamp()}


def dispatch(
    settings: Settings,
    user_settings: dict[str, Any],
    event: dict[str, Any],
    analysis: dict[str, Any],
    *,
    channels: list[str] | None = None,
    mode: str | None = None,
    message: str | None = None,
) -> dict[str, Any]:
    requested_mode = (mode or user_settings.get("notification_mode") or settings.notification_mode or "simulation").lower()
    if requested_mode not in {"simulation", "live"}:
        requested_mode = "simulation"
    simulation = requested_mode != "live"

    if channels:
        selected = [channel for channel in channels if channel in {"email", "sms", "voice"}]
    else:
        selected = []
        if user_settings.get("email_enabled", True):
            selected.append("email")
        if user_settings.get("sms_enabled", False):
            selected.append("sms")
        if user_settings.get("voice_enabled", False):
            selected.append("voice")
    if not selected:
        return {
            "mode": requested_mode,
            "status": "failed",
            "channels": [],
            "log": [
                {
                    "channel": "none",
                    "status": "failed",
                    "detail": "No notification channel is enabled.",
                    "timestamp": _timestamp(),
                }
            ],
        }

    subject, body, voice_message = build_message(event, analysis)
    if message:
        body = f"{message}\n\n{body}"
        voice_message = message
    results = []
    if "email" in selected:
        results.append(
            _email(
                settings,
                user_settings.get("email_recipient", ""),
                subject,
                body,
                simulation,
            )
        )
    if "sms" in selected:
        results.append(
            _sms(settings, user_settings.get("sms_recipient", ""), body, simulation)
        )
    if "voice" in selected:
        results.append(
            _voice(settings, user_settings.get("voice_recipient", ""), voice_message, simulation)
        )

    statuses = {item["status"] for item in results}
    if statuses == {"sent"}:
        status = "sent"
    elif statuses == {"simulated"}:
        status = "simulated"
    elif "sent" in statuses or "simulated" in statuses:
        status = "partial"
    else:
        status = "failed"
    return {
        "mode": requested_mode,
        "status": status,
        "channels": results,
        "log": results,
    }
