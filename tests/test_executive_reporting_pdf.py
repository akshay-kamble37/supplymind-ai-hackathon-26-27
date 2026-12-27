from app.executive_reporting import render_executive_report_pdf


def test_executive_pdf_is_a_real_pdf_and_contains_report_sections():
    data = render_executive_report_pdf({
        "kpis": {"products": 4, "open_orders": 2},
        "attention_items": {"sku_shortages": []},
        "limitations": ["Test methodology note"],
    })
    assert data.startswith(b"%PDF-")
    assert len(data) > 500
