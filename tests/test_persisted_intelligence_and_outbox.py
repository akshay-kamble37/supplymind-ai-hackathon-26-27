import pytest

from app.tools import REGISTRY, forecast_from_snapshot, inventory_policy_from_snapshot, run_read_tool
from app.tool_contracts import validate_result
from app.spreadsheet_intelligence import profile_table
from app.document_intelligence import extract_document
from app.outbox import dispatch_due
from app.agent_team import AGENT_CONFIG


def sample_snapshot():
    return {
        "product": {"sku": "SKU-1"},
        "sales_history": [{"period": 20260101+i, "units": 10+i} for i in range(8)],
        "stock": [{"quantity": 70, "reserved": 10}],
        "offers": [{"active": True, "lead_days": 5}],
    }


def test_forecast_tool_uses_persisted_snapshot_history():
    result = forecast_from_snapshot(sample_snapshot())
    assert result["status"] == "CALCULATED"
    assert result["source"] == "persisted tenant sales observations"
    assert len(result["forecast"]["selected"]["forecast"]) == 7


def test_inventory_tool_uses_stock_sales_and_supplier_lead_time():
    result = inventory_policy_from_snapshot(sample_snapshot())
    assert result["status"] == "CALCULATED"
    assert result["on_hand_units"] == 60
    assert result["lead_time_days"] == 5
    assert result["reorder_policy"]["reorder_point_units"] > 0


def test_inventory_specialist_has_forecast_and_policy_tools():
    assert "forecast_sku_demand" in AGENT_CONFIG["inventory"]["tools"]
    assert "calculate_inventory_policy" in AGENT_CONFIG["inventory"]["tools"]
    assert REGISTRY["forecast_sku_demand"][0] == "Inventory"



def test_persisted_tools_pass_registered_output_contracts():
    snapshot=sample_snapshot()
    assert validate_result("forecast_sku_demand",forecast_from_snapshot(snapshot))["status"]=="CALCULATED"
    assert validate_result("calculate_inventory_policy",inventory_policy_from_snapshot(snapshot))["status"]=="CALCULATED"

def test_spreadsheet_profile_includes_descriptive_statistics():
    result = profile_table([{"qty": "2"}, {"qty": "4"}, {"qty": "6"}])
    qty = result["columns"][0]
    assert qty["numeric_mean"] == 4
    assert qty["numeric_median"] == 4
    assert qty["numeric_min"] == 2
    assert qty["numeric_max"] == 6


def test_document_intelligence_rejects_non_pdf_without_parsing():
    with pytest.raises(ValueError):
        extract_document(b"not a pdf", "invoice.pdf")


def test_outbox_dispatch_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_N8N_WEBHOOKS", raising=False)
    class NeverQueried:
        def scalars(self, *args, **kwargs):
            raise AssertionError("disabled dispatch must not query or send")
    assert dispatch_due(NeverQueried()) == 0


def test_scanned_pdf_ocr_is_never_enabled_without_explicit_server_opt_in(monkeypatch):
    import io
    from pypdf import PdfWriter
    output=io.BytesIO()
    writer=PdfWriter()
    writer.add_blank_page(width=300,height=300)
    writer.write(output)
    data=output.getvalue()
    result=extract_document(data,"blank-scan.pdf",allow_local_ocr=False)
    assert result["ocr_images_processed"]==0
    monkeypatch.setenv("ENABLE_LOCAL_OCR","false")
    with pytest.raises(ValueError,match="ENABLE_LOCAL_OCR"):
        extract_document(data,"blank-scan.pdf",allow_local_ocr=True)

def test_nine_agent_team_has_registered_read_tools():
    """Manager plus eight specialists; every advertised tool must be callable."""
    from app.agent_team import AGENT_CONFIG, AGENT_ORDER, WORKFLOW_AGENTS
    from app.tools import REGISTRY

    assert len(AGENT_ORDER) == 8
    assert set(AGENT_ORDER) == set(AGENT_CONFIG)
    assert {"disruption", "simulation", "finance", "governance"}.issubset(AGENT_ORDER)
    assert len(AGENT_ORDER) + 1 == 9  # manager/supervisor plus specialists
    assert all(
        tool_name in REGISTRY
        for config in AGENT_CONFIG.values()
        for tool_name in config["tools"]
    )
    assert {"disruption", "simulation", "finance", "governance"}.issubset(WORKFLOW_AGENTS["recovery"])
    assert "governance" in WORKFLOW_AGENTS["inventory"]
    assert "finance" in WORKFLOW_AGENTS["procurement"]
    assert "disruption" in WORKFLOW_AGENTS["resilience"]
    assert "simulation" in WORKFLOW_AGENTS["simulation"]
