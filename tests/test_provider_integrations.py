import pytest
import base64, hashlib, hmac, json, time, urllib.parse

from app.provider_integrations import (
    integration_status, sarvam_translate, sarvam_text_to_speech,
    exotel_outbound_call, exotel_voice_agent_call, send_resend_email, verify_resend_webhook,
)
from app.observability import trace_operation


def test_provider_readiness_requires_complete_credentials(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "key")
    monkeypatch.delenv("RESEND_FROM", raising=False)
    monkeypatch.setenv("ENABLE_RESEND_OPERATIONS", "true")
    assert integration_status()["resend"] == {
        "configured": False, "enabled": True, "ready": False
    }


def test_sarvam_translation_requires_consent_and_activation(monkeypatch):
    monkeypatch.delenv("ENABLE_SARVAM", raising=False)
    with pytest.raises(RuntimeError):
        sarvam_translate("hello", "en-IN", "mr-IN", approved=True)
    monkeypatch.setenv("ENABLE_SARVAM", "true")
    with pytest.raises(RuntimeError):
        sarvam_translate("hello", "en-IN", "mr-IN", approved=False)


def test_sarvam_speech_rejects_unsupported_language_before_network(monkeypatch):
    monkeypatch.setenv("ENABLE_SARVAM", "true")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    with pytest.raises(ValueError):
        sarvam_text_to_speech("hello", "xx-XX", "shubh", approved=True)


def test_exotel_call_requires_activation_and_valid_region(monkeypatch):
    monkeypatch.setenv("ENABLE_EXOTEL", "true")
    monkeypatch.setenv("EXOTEL_ACCOUNT_SID", "sid")
    monkeypatch.setenv("EXOTEL_API_KEY", "key")
    monkeypatch.setenv("EXOTEL_API_TOKEN", "token")
    monkeypatch.setenv("EXOTEL_CALLER_ID", "08000000000")
    monkeypatch.setenv("EXOTEL_API_HOST", "attacker.example")
    with pytest.raises(ValueError):
        exotel_outbound_call("+919876543210", "+919876543211", approved=True)


def test_langfuse_disabled_is_a_noop(monkeypatch):
    monkeypatch.setenv("ENABLE_LANGFUSE", "false")
    assert trace_operation("test", "org", "test", {}, {}) is None


def test_resend_email_requires_enablement_and_passes_idempotency(monkeypatch):
    import app.provider_integrations as providers
    monkeypatch.setenv("ENABLE_RESEND_OPERATIONS", "true")
    monkeypatch.setenv("RESEND_API_KEY", "test-key")
    monkeypatch.setenv("RESEND_FROM", "SupplyMind <ops@example.com>")
    captured = {}
    def fake_post(url, payload, headers):
        captured.update({"url": url, "payload": payload, "headers": headers})
        return {"status_code": 200, "response": {"id": "email-test"}}
    monkeypatch.setattr(providers, "_post", fake_post)
    with pytest.raises(RuntimeError):
        send_resend_email("buyer@example.com", "Test", "<p>Hello</p>", approved=False)
    result = send_resend_email("buyer@example.com", "Test", "<p>Hello</p>",
                               approved=True, idempotency_key="resend-test-123")
    assert result["response"]["id"] == "email-test"
    assert captured["headers"]["Idempotency-Key"] == "resend-test-123"
    with pytest.raises(ValueError):
        send_resend_email("buyer@example.com", "Test", "Hello", approved=True,
                          idempotency_key="bad key")




def test_resend_svix_signature_and_timestamp_are_verified(monkeypatch):
    secret_bytes=b"test-webhook-secret"
    secret="whsec_"+base64.b64encode(secret_bytes).decode()
    raw=b'{"type":"email.delivered","data":{"email_id":"mail_123"}}'
    headers={"svix-id":"evt_123","svix-timestamp":str(int(time.time()))}
    signed=headers["svix-id"].encode()+b"."+headers["svix-timestamp"].encode()+b"."+raw
    signature=base64.b64encode(hmac.new(secret_bytes,signed,hashlib.sha256).digest()).decode()
    headers["svix-signature"]="v1,"+signature
    assert verify_resend_webhook(raw,headers,secret)
    assert not verify_resend_webhook(raw+b"tampered",headers,secret)
    headers["svix-timestamp"]="1"
    assert not verify_resend_webhook(raw,headers,secret)


def test_exotel_call_includes_status_callback(monkeypatch):
    import app.provider_integrations as providers
    monkeypatch.setenv("ENABLE_EXOTEL","true")
    monkeypatch.setenv("EXOTEL_ACCOUNT_SID","sid")
    monkeypatch.setenv("EXOTEL_API_KEY","key")
    monkeypatch.setenv("EXOTEL_API_TOKEN","token")
    monkeypatch.setenv("EXOTEL_CALLER_ID","08000000000")
    monkeypatch.setenv("EXOTEL_API_HOST","api.in.exotel.com")
    captured={}
    class FakeResponse:
        status=200
        def __enter__(self):return self
        def __exit__(self,*args):return False
        def read(self,n):return b'{"Call":{"Sid":"call_123"}}'
    def fake_urlopen(request,timeout):
        captured["form"]=urllib.parse.parse_qs(request.data.decode())
        return FakeResponse()
    monkeypatch.setattr(providers.urllib.request,"urlopen",fake_urlopen)
    result=exotel_outbound_call("+919876543210","+919876543211",approved=True,status_callback="https://example.com/status?token=longsecret")
    assert result["response"]["Call"]["Sid"]=="call_123"
    assert captured["form"]["StatusCallbackEvents[]"]==["answered","terminal"]
    assert captured["form"]["StatusCallbackContentType"]==["application/json"]




def test_exotel_voice_agent_uses_bidirectional_stream_without_recording(monkeypatch):
    import app.provider_integrations as providers
    monkeypatch.setenv("ENABLE_EXOTEL","true")
    monkeypatch.setenv("EXOTEL_ACCOUNT_SID","sid")
    monkeypatch.setenv("EXOTEL_API_KEY","key")
    monkeypatch.setenv("EXOTEL_API_TOKEN","token")
    monkeypatch.setenv("EXOTEL_CALLER_ID","08000000000")
    monkeypatch.setenv("EXOTEL_API_HOST","api.in.exotel.com")
    captured={}
    class FakeResponse:
        status=200
        def __enter__(self):return self
        def __exit__(self,*args):return False
        def read(self,n):return b'{"Call":{"Sid":"voice_123"}}'
    def fake_urlopen(request,timeout):
        captured["form"]=urllib.parse.parse_qs(request.data.decode())
        return FakeResponse()
    monkeypatch.setattr(providers.urllib.request,"urlopen",fake_urlopen)
    result=exotel_voice_agent_call("+919876543210","wss://example.com/voice?token=secret",
        "https://example.com/status?token=callback",approved=True)
    assert result["response"]["Call"]["Sid"]=="voice_123"
    assert captured["form"]["StreamType"]==["bidirectional"]
    assert captured["form"]["Record"]==["false"]
    assert captured["form"]["StatusCallbackEvents[]"]==["answered","terminal"]

def test_sarvam_translate_supports_extended_indic_locales(monkeypatch):
    from app import provider_integrations
    monkeypatch.setenv("ENABLE_SARVAM", "true")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    captured = {}
    def fake_post(url, payload, headers, timeout=12):
        captured.update({"url": url, "payload": payload, "headers": headers})
        return {"translated_text": "draft translation"}
    monkeypatch.setattr(provider_integrations, "_post", fake_post)
    result = sarvam_translate("Supply chain review", "en-IN", "brx-IN", approved=True)
    assert result["translated_text"] == "draft translation"
    assert captured["payload"]["model"] == "sarvam-translate:v1"
    assert captured["payload"]["target_language_code"] == "brx-IN"
    assert captured["headers"]["api-subscription-key"] == "test-key"


