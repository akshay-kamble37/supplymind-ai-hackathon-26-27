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
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


def integration_status() -> dict[str, dict[str, Any]]:
    requirements = {
        "resend": (("RESEND_API_KEY", "RESEND_FROM", "RESEND_WEBHOOK_SECRET"), "ENABLE_RESEND_OPERATIONS"),
        "twilio": (("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM"), "ENABLE_TWILIO_MESSAGING"),
        "sarvam": (("SARVAM_API_KEY",), "ENABLE_SARVAM"),
        "n8n": (("N8N_WEBHOOK_URL", "N8N_WEBHOOK_SECRET"), "ENABLE_N8N_WEBHOOKS"),
        "exotel": (("EXOTEL_API_KEY", "EXOTEL_API_TOKEN", "EXOTEL_ACCOUNT_SID", "EXOTEL_CALLER_ID"), "ENABLE_EXOTEL"),
        "langfuse": (("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"), "ENABLE_LANGFUSE"),
    }
    requirements["google_oidc"] = (("GOOGLE_OAUTH_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_SECRET", "GOOGLE_OAUTH_REDIRECT_URI"), "ENABLE_GOOGLE_OIDC")
    result = {}
    for name, (secrets, flag) in requirements.items():
        configured = all(bool(os.getenv(secret)) for secret in secrets)
        enabled = os.getenv(flag, "false").lower() == "true"
        result[name] = {"configured": configured, "enabled": enabled,
                        "ready": configured and enabled}
    voice_secrets=("EXOTEL_API_KEY","EXOTEL_API_TOKEN","EXOTEL_ACCOUNT_SID","EXOTEL_CALLER_ID","SARVAM_API_KEY","SARVAM_VOICE_SPEAKER","PUBLIC_BASE_URL")
    voice_configured=all(bool(os.getenv(secret)) for secret in voice_secrets) and os.getenv("PUBLIC_BASE_URL","").startswith("https://")
    try:
        from .local_model import enabled as model_enabled, chat_model, hosted_enabled, ai_provider
        model_configured=model_enabled() and bool(chat_model())
        if hosted_enabled() and ai_provider()=="gemini":model_configured=model_configured and bool(os.getenv("GEMINI_API_KEY"))
        elif hosted_enabled():model_configured=model_configured and bool(os.getenv("HOSTED_LLM_API_KEY"))
        if hosted_enabled():model_configured=model_configured and os.getenv("ALLOW_HOSTED_AI_DATA","false").lower()=="true"
    except Exception:
        model_configured=False
    voice_configured=voice_configured and model_configured
    voice_enabled=os.getenv("ENABLE_EXOTEL","false").lower()=="true" and os.getenv("ENABLE_SARVAM","false").lower()=="true"
    result["voice_agent"]={"configured":voice_configured,"enabled":voice_enabled,"ready":voice_configured and voice_enabled}
    return result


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


def send_resend_email(to: str, subject: str, html: str, approved: bool = False, idempotency_key: str | None = None) -> dict:
    if not approved or os.getenv("ENABLE_RESEND_OPERATIONS", "false").lower() != "true":
        raise RuntimeError("Email sending requires explicit approval and ENABLE_RESEND_OPERATIONS")
    key, sender = os.getenv("RESEND_API_KEY", ""), os.getenv("RESEND_FROM", "")
    if not key or not sender:
        raise RuntimeError("Resend credentials and verified sender are required")
    if not to or len(to) > 254 or not subject or len(subject) > 200 or len(html) > 100_000:
        raise ValueError("Invalid email fields")
    headers={"Authorization": "Bearer " + key}
    if idempotency_key:
        if not re.fullmatch(r"[A-Za-z0-9._:-]{8,100}",idempotency_key):
            raise ValueError("Invalid email idempotency key")
        headers["Idempotency-Key"]=idempotency_key
    return _post("https://api.resend.com/emails",
        {"from": sender, "to": [to], "subject": subject, "html": html}, headers)


def send_twilio_message(to: str, body: str, approved: bool = False, status_callback: str | None = None) -> dict:
    if not approved or os.getenv("ENABLE_TWILIO_MESSAGING", "false").lower() != "true":
        raise RuntimeError("Messaging requires explicit approval and ENABLE_TWILIO_MESSAGING")
    sid, token, sender = (os.getenv(x, "") for x in
        ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM"))
    if not all((sid, token, sender)):
        raise RuntimeError("Twilio account credentials and sender are required")
    if not to or len(to) > 32 or not body or len(body) > 1500:
        raise ValueError("Invalid message fields")
    fields={"To": to, "From": sender, "Body": body}
    if status_callback and status_callback.startswith("https://"):
        fields["StatusCallback"]=status_callback
    form = urllib.parse.urlencode(fields).encode()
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


SARVAM_TRANSLATION_LANGUAGES = {
    "as-IN", "bn-IN", "brx-IN", "doi-IN", "en-IN", "gu-IN", "hi-IN",
    "kn-IN", "ks-IN", "kok-IN", "mai-IN", "ml-IN", "mni-IN", "mr-IN",
    "ne-IN", "od-IN", "pa-IN", "sa-IN", "sat-IN", "sd-IN", "ta-IN",
    "te-IN", "ur-IN",
}


def sarvam_translate(text: str, source_language: str, target_language: str,
                    approved: bool = False, model: str | None = None) -> dict:
    """Translate explicitly approved text across all 23 Indian/English locales."""
    if not approved or os.getenv("ENABLE_SARVAM", "false").lower() != "true":
        raise RuntimeError("Translation requires explicit approval and ENABLE_SARVAM")
    key = os.getenv("SARVAM_API_KEY", "")
    if not key:
        raise RuntimeError("SARVAM_API_KEY is not configured")
    if not text or len(text) > 2_000:
        raise ValueError("Text must contain 1 to 2000 characters")
    # The application locale uses or-IN; Sarvam text translation requires od-IN.
    source_language = "od-IN" if source_language == "or-IN" else source_language
    target_language = "od-IN" if target_language == "or-IN" else target_language
    if source_language not in SARVAM_TRANSLATION_LANGUAGES or target_language not in SARVAM_TRANSLATION_LANGUAGES:
        raise ValueError("Unsupported Sarvam translation language code")
    model = model or os.getenv("SARVAM_TRANSLATION_MODEL", "sarvam-translate:v1")
    if model not in {"sarvam-translate:v1", "mayura:v1"}:
        raise ValueError("Unsupported Sarvam translation model")
    if model == "mayura:v1":
        mayura = {"en-IN", "bn-IN", "gu-IN", "hi-IN", "kn-IN", "ml-IN",
                  "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"}
        if source_language not in mayura or target_language not in mayura:
            raise ValueError("Mayura does not support the selected language pair; use sarvam-translate:v1")
    payload = {
        "input": text,
        "source_language_code": source_language,
        "target_language_code": target_language,
        "model": model,
        "mode": "formal",
        "numerals_format": "international",
    }
    return _post("https://api.sarvam.ai/translate", payload,
                 {"api-subscription-key": key})


def sarvam_text_to_speech(text: str, language_code: str, speaker: str,
                          approved: bool = False) -> dict:
    """Return base64 WAV audio from the supported Bulbul v4 Flash model."""
    if not approved or os.getenv("ENABLE_SARVAM", "false").lower() != "true":
        raise RuntimeError("Speech generation requires explicit approval and ENABLE_SARVAM")
    key = os.getenv("SARVAM_API_KEY", "")
    if not key:
        raise RuntimeError("SARVAM_API_KEY is not configured")
    if not text or len(text) > 2500 or not speaker or len(speaker) > 80:
        raise ValueError("Text must be 1..2500 characters and speaker is required")
    languages = {"en-IN", "hi-IN", "bn-IN", "ta-IN", "te-IN", "kn-IN",
                 "ml-IN", "mr-IN", "gu-IN", "pa-IN", "od-IN"}
    if language_code not in languages:
        raise ValueError("Unsupported Sarvam language code")
    payload = {"text": text, "language_code": language_code,
               "model": "bulbul:v4-flash", "speaker": speaker,
               "output_audio_codec": "wav"}
    return _post("https://api.sarvam.ai/text-to-speech", payload,
                 {"api-subscription-key": key})


def exotel_outbound_call(from_number: str, to_number: str,
                         approved: bool = False, status_callback: str | None = None) -> dict:
    """Place an explicitly approved call using the account's configured ExoPhone."""
    if not approved or os.getenv("ENABLE_EXOTEL", "false").lower() != "true":
        raise RuntimeError("Calling requires explicit approval and ENABLE_EXOTEL")
    sid = os.getenv("EXOTEL_ACCOUNT_SID", "")
    key = os.getenv("EXOTEL_API_KEY", "")
    token = os.getenv("EXOTEL_API_TOKEN", "")
    caller_id = os.getenv("EXOTEL_CALLER_ID", "")
    host = os.getenv("EXOTEL_API_HOST", "api.in.exotel.com")
    if host not in {"api.in.exotel.com", "api.exotel.com"}:
        raise ValueError("Unsupported Exotel API host")
    if not all((sid, key, token, caller_id)):
        raise RuntimeError("Exotel SID, API key, API token and caller ID are required")
    import re
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", from_number or "") or not re.fullmatch(r"\+[1-9][0-9]{7,14}", to_number or ""):
        raise ValueError("Phone numbers must use E.164 format")
    form_fields=[("From",from_number),("To",to_number),("CallerId",caller_id),("CallType","trans")]
    if status_callback:
        if not status_callback.startswith("https://") or len(status_callback)>1000:
            raise ValueError("Exotel status callback must be a valid HTTPS URL")
        form_fields.extend([("StatusCallback",status_callback),("StatusCallbackEvents[]","answered"),("StatusCallbackEvents[]","terminal"),("StatusCallbackContentType","application/json")])
    form = urllib.parse.urlencode(form_fields).encode()
    auth = base64.b64encode((key + ":" + token).encode()).decode()
    request = urllib.request.Request(
        f"https://{host}/v1/Accounts/{sid}/Calls/connect.json",
        data=form, headers={"Authorization": "Basic " + auth,
        "Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return {"status_code": response.status,
                    "response": json.loads(response.read(256_000))}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Exotel request failed with HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise RuntimeError("Exotel is temporarily unavailable") from None


def verify_twilio_signature(url: str, params: dict[str, str], signature: str, auth_token: str) -> bool:
    """Verify Twilio's X-Twilio-Signature for form-encoded callbacks."""
    import base64
    values=url+"".join(key+str(params[key]) for key in sorted(params))
    digest_value=hmac.new(auth_token.encode(),values.encode(),hashlib.sha1).digest()
    expected=base64.b64encode(digest_value).decode()
    return hmac.compare_digest(expected,signature or "")


def verify_resend_webhook(raw: bytes, headers: dict[str, str], secret: str,
                          tolerance_seconds: int = 300) -> bool:
    """Verify Resend's Svix v1 webhook signature with timestamp replay bounds."""
    import base64
    import time
    if not secret.startswith("whsec_"):
        return False
    try:
        key=base64.b64decode(secret[6:],validate=True)
        event_id=headers.get("svix-id","")
        timestamp=headers.get("svix-timestamp","")
        signatures=headers.get("svix-signature","")
        if not event_id or not timestamp.isdigit() or abs(int(time.time())-int(timestamp))>tolerance_seconds:
            return False
        signed=event_id.encode()+b"."+timestamp.encode()+b"."+raw
        expected=base64.b64encode(hmac.new(key,signed,hashlib.sha256).digest()).decode()
        return any(hmac.compare_digest(part.split(",",1)[1],expected)
                   for part in signatures.split() if part.startswith("v1,") and "," in part)
    except (ValueError,TypeError):
        return False


def exotel_voice_agent_call(to_number: str, stream_url: str,
                            status_callback: str | None = None,
                            approved: bool = False) -> dict:
    """Start an Exotel Connect Voice AI bidirectional WebSocket call."""
    if not approved or os.getenv("ENABLE_EXOTEL","false").lower()!="true":
        raise RuntimeError("Voice calling requires explicit approval and ENABLE_EXOTEL")
    sid=os.getenv("EXOTEL_ACCOUNT_SID","")
    key=os.getenv("EXOTEL_API_KEY","")
    token=os.getenv("EXOTEL_API_TOKEN","")
    caller_id=os.getenv("EXOTEL_CALLER_ID","")
    host=os.getenv("EXOTEL_API_HOST","api.in.exotel.com")
    if host not in {"api.in.exotel.com","api.exotel.com"}:
        raise ValueError("Unsupported Exotel API host")
    if not all((sid,key,token,caller_id)):
        raise RuntimeError("Exotel credentials and caller ID are required")
    import re
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}",to_number or ""):
        raise ValueError("Destination number must use E.164 format")
    if not stream_url.startswith("wss://") or len(stream_url)>1200:
        raise ValueError("Voice agent requires a public secure WebSocket URL")
    fields=[("From",to_number),("CallerId",caller_id),("StreamUrl",stream_url),
            ("StreamType","bidirectional"),("Record","false")]
    if status_callback:
        if not status_callback.startswith("https://"):
            raise ValueError("Status callback must use HTTPS")
        fields.extend([("StatusCallback",status_callback),("StatusCallbackEvents[]","answered"),
                       ("StatusCallbackEvents[]","terminal"),("StatusCallbackContentType","application/json")])
    request=urllib.request.Request(
        f"https://{host}/v1/Accounts/{sid}/Calls/connect.json",
        data=urllib.parse.urlencode(fields).encode(),
        headers={"Authorization":"Basic "+base64.b64encode((key+":"+token).encode()).decode(),
                 "Content-Type":"application/x-www-form-urlencoded"},method="POST")
    try:
        with urllib.request.urlopen(request,timeout=15) as response:
            return {"status_code":response.status,"response":json.loads(response.read(256_000))}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Exotel voice call request failed with HTTP {exc.code}") from None
    except (urllib.error.URLError,TimeoutError,ValueError):
        raise RuntimeError("Exotel voice service is temporarily unavailable") from None
