"""Deterministic fictional organization-scoped sample data."""
import random
from fastapi import Depends
from sqlalchemy import select
from .db import *
from .main import app,P,db,org_context,guard,lock_org,audit,error,HOSTED
@app.post(P+'/demo-seed/extended',status_code=201)
def extended(ctx=Depends(org_context,scope="function"),s=Depends(db,scope="function")):
    if HOSTED: error(404,'Not available in hosted workspaces')
    guard(ctx,{'admin'});oid=ctx[1].org_id;org=lock_org(s,oid)
    if not org.demo: error(403,'Demo organizations only')
    if s.scalar(select(Product.id).where(Product.org_id==oid,Product.sku=='SYN-001')): error(409,'Extended dataset already loaded')
    rng=random.Random(2701)
    products=[Product(org_id=oid,sku=f'SYN-{i+1:03d}',name=f'Fictional component {i+1:03d}') for i in range(20)]
    warehouses=[Warehouse(org_id=oid,name=f'Demo distribution center {i+1}') for i in range(4)]
    suppliers=[Supplier(org_id=oid,name=f'Fictional supplier {i+1:02d}') for i in range(12)]
    customers=[Customer(org_id=oid,code=f'SYN-C-{i+1:03d}',name=f'Fictional customer {i+1:02d}') for i in range(15)]
    s.add_all(products+warehouses+suppliers+customers);s.flush()
    stocks=[];offers=[];rules=[];orders=[];providers=[]
    for p in products:
        for w in warehouses: stocks.append(Stock(org_id=oid,product_id=p.id,warehouse_id=w.id,quantity=rng.randint(0,75),reserved=0))
        for supplier in suppliers: offers.append(Offer(org_id=oid,supplier_id=supplier.id,product_id=p.id,price_paise=rng.randint(500,5000)*100,capacity=rng.randint(10,200),lead_days=rng.randint(1,12)))
        rules.append(BusinessRule(org_id=oid,product_id=p.id,daily_demand=rng.randint(2,30),replenishment_days=rng.randint(2,8),safety_stock=rng.randint(10,60),penalty_paise_per_unit_day=rng.randint(100,5000)))
    for i in range(120):
        p=products[i%len(products)];c=customers[i%len(customers)]
        orders.append(Order(org_id=oid,product_id=p.id,customer_id=c.id,customer=c.name,quantity=rng.randint(30,350),deadline_days=rng.randint(2,14)))
    for i in range(5): providers.append(TransportProvider(org_id=oid,name=f'Fictional carrier {i+1}',capacity=100*(i+1),cost_paise=50000*(i+1),lead_days=i+1))
    s.add_all(stocks+offers+rules+orders+providers);s.flush()
    totals={p:sum(x.quantity for x in stocks if x.product_id==p) for p in [x.id for x in products]}
    incidents=[Disruption(org_id=oid,order_id=o.id,kind='INVENTORY_SHORTAGE') for o in orders if totals[o.product_id]<o.quantity]
    s.add_all(incidents);s.flush()
    counts={'products':len(products),'warehouses':len(warehouses),'suppliers':len(suppliers),'customers':len(customers),'inventory':len(stocks),'offers':len(offers),'rules':len(rules),'orders':len(orders),'providers':len(providers),'disruptions':len(incidents)}
    audit(s,ctx,'extended_demo.seeded',counts);return {'records':counts,'total':sum(counts.values()),'seed':2701,'fictional':True}
