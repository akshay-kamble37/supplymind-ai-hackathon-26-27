import pytest

from app.provider_integrations import (
    integration_status, sarvam_translate, sarvam_text_to_speech,
    exotel_outbound_call, send_resend_email,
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


