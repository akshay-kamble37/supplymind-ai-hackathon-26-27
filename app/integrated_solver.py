"""Bounded integrated single-order planning, no external commitments."""
from ortools.sat.python import cp_model

def risk_score(offer,observations):
    records=[x for x in observations if x['supplier_id']==offer['supplier_id']]
    if not records:return 10000,False
    late=sum(x['received_day']>x['promised_day'] for x in records)
    rejected=sum(x['ordered_units']-x['accepted_units'] for x in records)
    units=sum(x['ordered_units'] for x in records)
    return min(10000,(5000*late+len(records)-1)//len(records)+(5000*rejected+units-1)//units),True

def candidates(snap,minimums=None,objective='cost'):
    minimums=minimums or {}
    order=snap['order'];demand=order['quantity'];deadline=order['deadline_days']
    budget=snap['budget_paise']-snap['committed_paise']
    stock=snap['stock'];offers=snap['offers'];providers=snap.get('transport_providers',[])
    if len(stock)>40 or len(offers)>40 or len(providers)>12:
        return {'status':'CONFIGURATION_REQUIRED','reason':'Planning scope exceeds 40 stock rows, 40 offers or 12 carriers','candidates':[]}
    if not providers:return {'status':'CONFIGURATION_REQUIRED','reason':'Record transport providers first','candidates':[]}
    if budget<0:return {'status':'INFEASIBLE','reason':'No available budget','candidates':[]}
    results=[];unresolved=0
    for carrier in providers:
        if carrier['capacity']<demand or carrier['lead_days']>deadline or carrier['cost_paise']>budget:continue
        available_budget=budget-carrier['cost_paise'];limit=deadline-carrier['lead_days']
        model=cp_model.CpModel()
        sv=[model.new_int_var(0,min(demand,max(0,x['quantity']-x['reserved'])),f's_{i}') for i,x in enumerate(stock)]
        terms=[];cost_terms=[];risk_terms=[];ready_terms=[]
        for i,o in enumerate(offers):
            if not o['active'] or o['lead_days']>limit:continue
            cap=min(demand,o['capacity'],available_budget//o['price_paise'])
            moq=max(o.get('minimum_order_units',1),minimums.get(o['id'],1))
            if cap<moq:continue
            q=model.new_int_var(0,cap,f'q_{i}');used=model.new_bool_var(f'u_{i}')
            model.add(q>=moq*used);model.add(q<=cap*used)
            risk,known=risk_score(o,snap.get('supplier_performance',[]))
            terms.append((o,q,moq,risk,known));cost_terms.append(q*o['price_paise']);risk_terms.append(q*risk);ready_terms.append(o['lead_days']*used)
        model.add(sum(sv)+sum(t[1] for t in terms)==demand)
        cost=sum(cost_terms);risk=sum(risk_terms)
        model.add(cost<=available_budget)
        ready=model.new_int_var(0,limit,'ready');model.add_max_equality(ready,ready_terms or [0])
        model.minimize(cost if objective=='cost' else ready if objective=='time' else risk)
        solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=.6;solver.parameters.num_search_workers=1
        status=solver.solve(model)
        if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
            if status!=cp_model.INFEASIBLE:unresolved+=1
            continue
        allocations=[{'stock_id':x['id'],'quantity':solver.value(v)} for x,v in zip(stock,sv) if solver.value(v)]
        purchases=[{'offer_id':o['id'],'supplier':o['supplier'],'quantity':solver.value(q),'minimum_order':m,'cost_paise':solver.value(q)*o['price_paise'],'lead_days':o['lead_days'],'risk_basis_points':r,'observed_risk':known} for o,q,m,r,known in terms if solver.value(q)]
        procurement=sum(p['cost_paise'] for p in purchases);arrival=max([p['lead_days'] for p in purchases],default=0)+carrier['lead_days']
        by_offer={o['id']:o for o in offers};by_stock={x['id']:x for x in stock}
        verified=sum(x['quantity'] for x in allocations+purchases)==demand and procurement+carrier['cost_paise']<=budget and arrival<=deadline and carrier['capacity']>=demand and all(0<a['quantity']<=by_stock[a['stock_id']]['quantity']-by_stock[a['stock_id']]['reserved'] for a in allocations) and all(p['minimum_order']<=p['quantity']<=by_offer[p['offer_id']]['capacity'] and by_offer[p['offer_id']]['active'] for p in purchases)
        if not verified:raise RuntimeError('Integrated candidate validation failed')
        results.append({'carrier':carrier['name'],'carrier_id':carrier['id'],'allocations':allocations,'purchases':purchases,'procurement_cost_paise':procurement,'transport_cost_paise':carrier['cost_paise'],'total_cost_paise':procurement+carrier['cost_paise'],'arrival_days':arrival,'risk_exposure_basis_point_units':sum(p['quantity']*p['risk_basis_points'] for p in purchases),'solver_status':solver.status_name(status),'verified_feasible':True})
    key={'cost':'total_cost_paise','time':'arrival_days','risk':'risk_exposure_basis_point_units'}[objective]
    results.sort(key=lambda c:(c[key],c['total_cost_paise'],c['arrival_days'],c['carrier_id']))
    return {'status':'FEASIBLE_CANDIDATE' if results else 'UNRESOLVED' if unresolved else 'INFEASIBLE','objective':objective,'candidates':results,'unresolved_carriers':unresolved,'budget_paise':budget,'scope':'One order, configured carrier quote, exact demand, stored and per-request minimum quantities; risk uses recorded observations and conservative unknown-risk proxy. Analysis only. No external commitment.'}
