import pytest

from app.spreadsheet_intelligence import (
    clean_records, profile_table, read_csv, suggest_supply_chain_columns,
)
from app.supplier_intelligence import supplier_scorecard


def test_csv_read_and_column_suggestions():
    rows = read_csv(b"SKU,Order Date,Qty,Warehouse\nA1,2026-01-01,10,East\nA2,2026-01-02,20,West")
    assert len(rows) == 2
    assert suggest_supply_chain_columns(rows)["sku"] == "SKU"
    assert suggest_supply_chain_columns(rows)["quantity"] == "Qty"


def test_profile_counts_missing_and_duplicate_rows():
    rows = read_csv(b"sku,qty\nA,2\nA,2\nB,")
    profile = profile_table(rows)
    assert profile["row_count"] == 3
    assert profile["duplicate_rows"] == 1
    assert profile["columns"][1]["missing"] == 1


def test_cleaner_removes_empty_rows():
    result = clean_records([{"sku": " A ", "qty": " 2 "}, {"sku": "", "qty": ""}])
    assert result["remaining_rows"] == 1
    assert result["removed_empty_rows"] == 1
    assert result["records"][0]["sku"] == "A"


def test_csv_rejects_invalid_encoding_and_size():
    with pytest.raises(ValueError):
        read_csv(b"\xff")
    with pytest.raises(ValueError):
        read_csv(b"x" * (8 * 1024 * 1024 + 1))


def test_supplier_scorecard_is_observation_based():
    result = supplier_scorecard(
        [{"actual_lead_days": 4, "promised_lead_days": 5},
         {"actual_lead_days": 7, "promised_lead_days": 5}],
        [{"inspected_units": 100, "defective_units": 2}],
    )
    assert result["on_time_delivery_rate"] == 0.5
    assert result["defect_rate"] == 0.02


def test_supplier_scorecard_rejects_invalid_quality_counts():
    with pytest.raises(ValueError):
        supplier_scorecard([{"actual_lead_days": 1, "promised_lead_days": 2}],
                           [{"inspected_units": 2, "defective_units": 3}])


def test_external_sends_are_disabled_by_default(monkeypatch):
    from app.provider_integrations import send_resend_email, send_twilio_message, trigger_n8n_webhook
    monkeypatch.delenv("ENABLE_RESEND_OPERATIONS", raising=False)
    monkeypatch.delenv("ENABLE_TWILIO_MESSAGING", raising=False)
    monkeypatch.delenv("ENABLE_N8N_WEBHOOKS", raising=False)
    with pytest.raises(RuntimeError):
        send_resend_email("user@example.com", "Subject", "<p>Hi</p>", approved=True)
    with pytest.raises(RuntimeError):
        send_twilio_message("+15555550100", "Hello", approved=True)
    with pytest.raises(RuntimeError):
        trigger_n8n_webhook({"event": "test"}, approved=True)


def test_n8n_signature_verification():
    import hashlib
    import hmac
    from app.provider_integrations import verify_n8n_signature
    body = b'{"event":"test"}'
    secret = "test-secret"
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_n8n_signature(body, signature, secret)
    assert not verify_n8n_signature(body, "sha256=bad", secret)
