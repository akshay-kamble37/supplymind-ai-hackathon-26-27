"""Opt-in provider adapters. All sends are disabled unless explicitly enabled.

Credentials must be configured in the server secret store. This module never
logs secrets or message bodies. Provider calls are intentionally explicit and
must only be invoked after tenant authorization, consent and approval checks.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


def integration_status() -> dict[str, dict[str, Any]]:
    specs = {
        "resend": ("RESEND_API_KEY", "ENABLE_RESEND_OPERATIONS"),
        "twilio": ("TWILIO_ACCOUNT_SID", "ENABLE_TWILIO_MESSAGING"),
        "sarvam": ("SARVAM_API_KEY", "ENABLE_SARVAM"),
        "n8n": ("N8N_WEBHOOK_URL", "ENABLE_N8N_WEBHOOKS"),
        "exotel": ("EXOTEL_API_KEY", "ENABLE_EXOTEL"),
        "langfuse": ("LANGFUSE_PUBLIC_KEY", "ENABLE_LANGFUSE"),
    }
    return {name: {"configured": bool(os.getenv(secret)),
                   "enabled": os.getenv(flag, "false").lower() == "true",
                   "ready": bool(os.getenv(secret)) and os.getenv(flag, "false").lower() == "true"}
            for name, (secret, flag) in specs.items()}


def _post(url: str, payload: dict, headers: dict[str, str], timeout: int = 12) -> dict:
    request = urllib.request.Request(url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(256_000)
            return {"status_code": response.status, "response": json.loads(body) if body else {}}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Provider request failed with HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise RuntimeError("Provider is temporarily unavailable") from None


def send_resend_email(to: str, subject: str, html: str, approved: bool = False) -> dict:
    if not approved or os.getenv("ENABLE_RESEND_OPERATIONS", "false").lower() != "true":
        raise RuntimeError("Email sending requires explicit approval and ENABLE_RESEND_OPERATIONS")
    key, sender = os.getenv("RESEND_API_KEY", ""), os.getenv("RESEND_FROM", "")
    if not key or not sender:
        raise RuntimeError("Resend credentials and verified sender are required")
    if not to or len(to) > 254 or not subject or len(subject) > 200 or len(html) > 100_000:
        raise ValueError("Invalid email fields")
    return _post("https://api.resend.com/emails",
        {"from": sender, "to": [to], "subject": subject, "html": html},
        {"Authorization": "Bearer " + key})


def send_twilio_message(to: str, body: str, approved: bool = False) -> dict:
    if not approved or os.getenv("ENABLE_TWILIO_MESSAGING", "false").lower() != "true":
        raise RuntimeError("Messaging requires explicit approval and ENABLE_TWILIO_MESSAGING")
    sid, token, sender = (os.getenv(x, "") for x in
        ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM"))
    if not all((sid, token, sender)):
        raise RuntimeError("Twilio account credentials and sender are required")
    if not to or len(to) > 32 or not body or len(body) > 1500:
        raise ValueError("Invalid message fields")
    form = urllib.parse.urlencode({"To": to, "From": sender, "Body": body}).encode()
    auth = base64.b64encode((sid + ":" + token).encode()).decode()
    request = urllib.request.Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
        data=form, headers={"Authorization": "Basic " + auth,
        "Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            return {"status_code": response.status, "response": json.loads(response.read(256_000))}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Twilio request failed with HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise RuntimeError("Twilio is temporarily unavailable") from None


def trigger_n8n_webhook(event: dict, approved: bool = False) -> dict:
    if not approved or os.getenv("ENABLE_N8N_WEBHOOKS", "false").lower() != "true":
        raise RuntimeError("Workflow dispatch requires approval and ENABLE_N8N_WEBHOOKS")
    url = os.getenv("N8N_WEBHOOK_URL", "")
    secret = os.getenv("N8N_WEBHOOK_SECRET", "")
    if not url.startswith("https://") or not secret:
        raise RuntimeError("An HTTPS n8n webhook and signing secret are required")
    raw = json.dumps(event, sort_keys=True, separators=(",", ":")).encode()
    signature = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return _post(url, event, {"X-SupplyMind-Signature": "sha256=" + signature})


def verify_n8n_signature(raw_body: bytes, signature: str, secret: str) -> bool:
    expected = "sha256=" + hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")
