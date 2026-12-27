"""Deterministic executive operations brief from persisted tenant records."""
from sqlalchemy import select, func
from .db import Product,Stock,Order,Purchase,Shipment,Supplier,Disruption

def build_executive_report(session, org_id: str) -> dict:
    products=session.scalar(select(func.count(Product.id)).where(Product.org_id==org_id)) or 0
    stock_rows=session.scalars(select(Stock).where(Stock.org_id==org_id)).all()
    total_units=sum(x.quantity for x in stock_rows)
    available_units=sum(x.quantity-x.reserved for x in stock_rows)
    orders=session.scalars(select(Order).where(Order.org_id==org_id)).all()
    open_orders=[x for x in orders if x.status=="OPEN"]
    purchases=session.scalars(select(Purchase).where(Purchase.org_id==org_id)).all()
    shipments=session.scalars(select(Shipment).where(Shipment.org_id==org_id)).all()
    suppliers=session.scalar(select(func.count(Supplier.id)).where(Supplier.org_id==org_id,Supplier.active==True)) or 0
    disruptions=session.scalar(select(func.count(Disruption.id)).where(Disruption.org_id==org_id,Disruption.status=="OPEN")) or 0
    stock_by_product={}
    for row in stock_rows:
        stock_by_product[row.product_id]=stock_by_product.get(row.product_id,0)+row.quantity-row.reserved
    order_demand={}
    for order in open_orders:order_demand[order.product_id]=order_demand.get(order.product_id,0)+order.quantity
    shortage_products=[{"product_id":pid,"open_order_units":qty,"available_units":stock_by_product.get(pid,0),"shortage_units":max(0,qty-stock_by_product.get(pid,0))} for pid,qty in order_demand.items() if qty>stock_by_product.get(pid,0)]
    committed=sum(x.cost_paise for x in purchases)
    return {"generated_from":"persisted tenant operational records","kpis":{"products":products,"stock_units":total_units,"available_units":available_units,"reserved_units":total_units-available_units,"open_orders":len(open_orders),"active_suppliers":suppliers,"open_disruptions":disruptions,"planned_shipments":sum(x.status=="PLANNED" for x in shipments),"recorded_purchase_value_paise":committed},"attention_items":{"sku_shortages":shortage_products,"open_disruptions":disruptions},"limitations":["No external market or carrier data","Purchase value reflects recorded purchase rows, not a cash ledger","Shortage calculation aggregates open order demand by SKU and does not model allocation priorities"]}


def render_executive_report_pdf(report: dict) -> bytes:
    """Render a values-only PDF brief; no external assets or active content."""
    import io
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    output=io.BytesIO()
    doc=SimpleDocTemplate(output,pagesize=A4,rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=42)
    styles=getSampleStyleSheet()
    story=[Paragraph("SupplyMind AI — Executive Operations Brief",styles["Title"]),
           Paragraph("Generated from persisted organization operational records",styles["Italic"]),Spacer(1,16)]
    kpis=report.get("kpis",{})
    rows=[["Operational KPI","Current value"]]+[[str(key.replace("_"," ").title()),str(value)] for key,value in kpis.items()]
    table=Table(rows,colWidths=[300,150],repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#17324D")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#CBD5E1")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F1F5F9")]),("PADDING",(0,0),(-1,-1),7)]))
    story.extend([table,Spacer(1,16),Paragraph("Items requiring attention",styles["Heading2"])])
    shortages=report.get("attention_items",{}).get("sku_shortages",[])
    if shortages:
        short_rows=[["Product reference","Open order units","Available units","Shortage units"]]
        short_rows.extend([[str(x.get("product_id",""))[:36],str(x.get("open_order_units",0)),str(x.get("available_units",0)),str(x.get("shortage_units",0))] for x in shortages[:100]])
        short_table=Table(short_rows,repeatRows=1)
        short_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#334155")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.35,colors.grey),("PADDING",(0,0),(-1,-1),5)]))
        story.append(short_table)
    else:
        story.append(Paragraph("No open SKU shortages detected by the current aggregate calculation.",styles["BodyText"]))
    story.extend([Spacer(1,14),Paragraph("Methodology and limitations",styles["Heading2"])])
    for item in report.get("limitations",[]):
        story.append(Paragraph("• "+str(item)[:500],styles["BodyText"]))
    doc.build(story)
    return output.getvalue()
