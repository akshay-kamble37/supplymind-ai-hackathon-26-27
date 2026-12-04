"""Typed read-only pilot tools. No model-provided identity or write access."""
from pydantic import BaseModel, ConfigDict, Field
from .optimizer import optimize
class OrderArgs(BaseModel):
 model_config=ConfigDict(extra='forbid')
 order_id:str=Field(min_length=1,max_length=36)
class EmptyArgs(BaseModel): model_config=ConfigDict(extra='forbid')
def available(snap): return sum(x['quantity']-x['reserved'] for x in snap['stock'])
def inventory(s): return {'inventory':s['stock']}
def availability(s): return {'available':available(s),'requested':s['order']['quantity']}
def shortage(s): return {'shortage':max(0,s['order']['quantity']-available(s))}
def suppliers(s): return {'offers':[{k:o[k] for k in ('id','supplier','active','capacity','lead_days','price_paise')} for o in s['offers']]}
def quotes(s): return {'offers':sorted(suppliers(s)['offers'],key=lambda o:(o['price_paise'],o['id']))}
def capacity(s): return {'eligible_capacity':sum(o['capacity'] for o in s['offers'] if o['active'] and o['lead_days']<=s['order']['deadline_days'])}
def impact(s): return {'order_id':s['order']['id'],'ordered':s['order']['quantity'],'shortage':shortage(s)['shortage'],'deadline_days':s['order']['deadline_days']}
def costs(s):
 r=optimize(s);return {'solver_status':r['solver_status'],'procurement_cost_paise':r['procurement_cost_paise'],'unmet':r['unmet'],'scope':'procurement only'}
def budget(s):
 r=optimize(s);return {'budget_available_paise':r['budget_available_paise'],'procurement_cost_paise':r['procurement_cost_paise'],'within_budget':r['procurement_cost_paise']<=r['budget_available_paise'],'demand_fulfilled':r['unmet']==0}
def constraints(s):
 r=optimize(s);return {'solver_status':r['solver_status'],'reason':r['reason'],'assumptions':r['assumptions']}
REGISTRY={
 'get_inventory':('Inventory','Read stock rows for the selected order',inventory),
 'check_stock_availability':('Inventory','Calculate unreserved stock for the order',availability),
 'detect_stock_shortage':('Inventory','Calculate missing units for the order',shortage),
 'search_suppliers':('Procurement','Retrieve recorded supplier offers for the order SKU',suppliers),
 'compare_supplier_quotes':('Procurement','Sort recorded offers by unit price',quotes),
 'check_supplier_capacity':('Procurement','Sum eligible capacity within deadline',capacity),
 'calculate_disruption_impact':('Disruption','Calculate affected order quantity and shortage',impact),
 'optimize_procurement':('Optimization','Solve the bounded single-SKU recovery allocation',optimize),
 'validate_constraints':('Optimization','Report feasibility under the implemented constraints',constraints),
 'calculate_procurement_cost':('Finance','Calculate procurement-only cost from recorded offers',costs),
 'validate_budget':('Finance','Compare procurement cost and remaining budget',budget),
}
def metadata(): return [{'name':k,'agent_group':v[0],'description':v[1],'read_only':True,'version':'0.1','input_schema':OrderArgs.model_json_schema()} for k,v in REGISTRY.items()]

def shipments(s): return {'shipments':s.get('shipments',[])}
def carriers(s): return {'options':sorted([o for o in s.get('transport_providers',[]) if o['capacity']>=s['order']['quantity']],key=lambda o:(o['cost_paise'],o['lead_days']))}
def eta(s): return {'configured_lead_times':[{k:o[k] for k in ('name','lead_days')} for o in carriers(s)['options']],'live_tracking':False}
def affected(s): return {'potentially_affected_orders':[o for o in s.get('related_orders',[]) if o['status']=='OPEN']}
def disruptions(s): return {'disruptions':s.get('disruptions',[]),'shortage':shortage(s)['shortage']}
def allocation(s): return {'allocations':optimize(s)['allocations'],'shortage':shortage(s)['shortage']}
def recovery(s): return {'candidate':optimize(s)}
def scenarios(s): return {'stored_scenarios':s.get('simulations',[])}
def policies(s): return {'demo_only':s.get('demo',False),'separate_approval_required':True,'external_commitments':False}
REGISTRY.update({
 'get_shipment_status':('Logistics','Read recorded shipment status',shipments),
 'track_delivery':('Logistics','Read internal recorded tracking, not external carrier tracking',shipments),
 'compare_transport_options':('Logistics','Compare capacity-qualified transport providers',carriers),
 'calculate_delivery_eta':('Logistics','Return configured lead times, not live ETA',eta),
 'get_affected_orders':('Disruption','Find open orders sharing the product',affected),
 'detect_disruption':('Disruption','Read disruptions and calculate shortage',disruptions),
 'optimize_inventory_allocation':('Optimization','Calculate stock allocation',allocation),
 'generate_recovery_plans':('Disruption','Calculate a single-SKU recovery candidate',recovery),
 'compare_simulation_results':('Simulation','Retrieve saved scenario results',scenarios),
 'validate_business_policy':('Governance','Check demo-only policy and approval requirement',policies),
})

def root_cause(s):
    missing=shortage(s)['shortage']
    blockers=[{'offer_id':o['id'],'supplier':o['supplier'],'reason':'inactive' if not o['active'] else 'lead_time_exceeds_deadline'} for o in s['offers'] if not o['active'] or o['lead_days']>s['order']['deadline_days']]
    return {'observed_shortage':missing,'excluded_offers':blockers,'eligible_capacity':capacity(s)['eligible_capacity'],'scope':'observed constraints, not causal inference'}
def warehouse_selection(s):
    r=optimize(s)
    return {'allocations':r['allocations'],'solver_status':r['solver_status'],'scope':'zero-incremental-cost stock allocation, no distance or handling constraint'}
def transport_cost(s):
    options=carriers(s)['options']
    return {'cost_options':[{'provider_id':o['id'],'name':o['name'],'cost_paise':o['cost_paise'],'lead_days':o['lead_days']} for o in options],'scope':'configured flat quote per shipment; excludes procurement'}
def risk(s):
    deadline=s['order']['deadline_days']
    return {'supplier_constraints':[{'supplier':o['supplier'],'offer_id':o['id'],'deadline_slack_days':deadline-o['lead_days'],'capacity':o['capacity'],'active':o['active'],'eligible':o['active'] and o['lead_days']<=deadline} for o in s['offers']],'scope':'current operational risk indicators, not historical supplier performance'}
def failure(s):
    from copy import deepcopy
    cases=[]
    for offer in s['offers']:
        if not offer['active']: continue
        alt=deepcopy(s)
        for x in alt['offers']:
            if x['supplier_id']==offer['supplier_id']: x['active']=False
        r=optimize(alt)
        cases.append({'supplier':offer['supplier'],'offer_id':offer['id'],'solver_status':r['solver_status'],'unmet':r['unmet'],'cost_paise':r['procurement_cost_paise']})
    return {'baseline':optimize(s),'cases':cases,'scope':'isolated single supplier unavailability scenarios'}
def surge(s):
    from copy import deepcopy
    alt=deepcopy(s)
    demand=s['order']['quantity']
    alt['order']['quantity']=min(10**7,(demand*125+99)//100)
    return {'baseline':optimize(s),'scenario':optimize(alt),'scenario_demand':alt['order']['quantity'],'assumption':'25 percent demand increase rounded up, capped at supported demand'}
def performance(s):
    results=[]
    for x in s.get('simulations',[]):
        for name in ('baseline','scenario'):
            r=x['result'].get(name,{})
            if 'fulfilled_by_deadline' not in r: continue
            total=r['fulfilled_by_deadline']+r['unfulfilled_by_deadline']
            results.append({'simulation_id':x['id'],'scenario':name,'fill_rate':r['fulfilled_by_deadline']/total if total else None,'unfulfilled':r['unfulfilled_by_deadline'],'procurement_cost_paise':r['procurement_cost_paise']})
    return {'metrics':results}
def rank(s):
    from copy import deepcopy
    candidates=[{'scenario':'all eligible offers','proposal':optimize(s)}]
    for offer in s['offers']:
        alt=deepcopy(s)
        for o in alt['offers']:
            if o['id']==offer['id']: o['active']=False
        candidates.append({'scenario':'exclude offer '+offer['id'],'proposal':optimize(alt)})
    feasible=[c for c in candidates if c['proposal']['solver_status']=='OPTIMAL']
    feasible.sort(key=lambda c:(c['proposal']['procurement_cost_paise'],c['proposal']['estimated_ready_days'],c['scenario']))
    return {'ranked_candidates':feasible,'infeasible_count':len(candidates)-len(feasible),'objective':'procurement cost then configured arrival days'}
REGISTRY.update({
 'analyze_root_cause':('Disruption','Identify observed shortage and offer exclusion evidence',root_cause),
 'optimize_warehouse_selection':('Optimization','Select stock allocations under current simplified constraints',warehouse_selection),
 'calculate_transportation_cost':('Finance','Compare stored transport cost quotes',transport_cost),
 'simulate_supplier_failure':('Simulation','Recalculate recovery for each recorded supplier outage',failure),
 'simulate_demand_surge':('Simulation','Recalculate recovery for a defined demand surge',surge),
 'calculate_performance_metrics':('Simulation','Calculate fill rates from persisted simulations',performance),
 'rank_recovery_plans':('Optimization','Rank feasible offer-exclusion candidates',rank),
})

def reorder(s):
    rule=s.get('business_rule')
    if not rule: return {'status':'CONFIGURATION_REQUIRED','reason':'Configure product replenishment rule'}
    target=rule['daily_demand']*rule['replenishment_days']+rule['safety_stock']
    return {'status':'CALCULATED','reorder_level':target,'available':available(s),'replenishment_units':max(0,target-available(s)),'rule_id':rule['id']}
def penalty(s):
    rule=s.get('business_rule')
    if not rule: return {'status':'CONFIGURATION_REQUIRED','reason':'Configure contractual penalty rule'}
    plan=optimize(s)
    # No invented future delay: report only the configured cost per unit-day and
    # the exposure for one hypothetical day of unfulfilled demand.
    return {'status':'SCENARIO_ONLY','unfulfilled_units':plan['unmet'],'penalty_per_unit_day_paise':rule['penalty_paise_per_unit_day'],'one_day_exposure_paise':plan['unmet']*rule['penalty_paise_per_unit_day'],'rule_id':rule['id']}
def savings(s):
    histories=s.get('simulations',[])
    results=[]
    for row in histories:
        b=row['result'].get('baseline',{}); a=row['result'].get('scenario',{})
        if b.get('solver_status')=='OPTIMAL' and a.get('solver_status')=='OPTIMAL' and b.get('fulfilled_by_deadline')==a.get('fulfilled_by_deadline'):
            results.append({'simulation_id':row['id'],'savings_paise':b['procurement_cost_paise']-a['procurement_cost_paise']})
    return {'comparisons':results,'scope':'procurement costs of stored scenarios with equal on-time units; negative means higher cost'}
def supplier_risk(s):
    results=[]
    for offer in s['offers']:
        purchases=[p for p in s.get('supplier_purchase_history',[]) if p['offer_id']==offer['id']]
        results.append({'offer_id':offer['id'],'supplier':offer['supplier'],'deadline_slack_days':s['order']['deadline_days']-offer['lead_days'],'active':offer['active'],'recorded_purchase_count':len(purchases),'recorded_units':sum(p['quantity'] for p in purchases),'on_time_delivery_rate':(sum(x['received_day']<=x['promised_day'] for x in s.get('supplier_performance',[]) if x['supplier_id']==offer['supplier_id'])/len([x for x in s.get('supplier_performance',[]) if x['supplier_id']==offer['supplier_id']])) if any(x['supplier_id']==offer['supplier_id'] for x in s.get('supplier_performance',[])) else None,'performance_records':len([x for x in s.get('supplier_performance',[]) if x['supplier_id']==offer['supplier_id']]),'scope':'recorded delivery observations and current lead-time constraints'})
    return {'suppliers':results}
def integrated(s):
    plan=optimize(s)
    # Procurement readiness and onward transport are separate stages.
    opts=[o for o in carriers(s)['options'] if plan['estimated_ready_days']+o['lead_days']<=s['order']['deadline_days'] and plan['procurement_cost_paise']+o['cost_paise']<=plan['budget_available_paise']]
    if plan['solver_status']!='OPTIMAL' or not opts:
        return {'status':'INFEASIBLE_OR_UNCONFIGURED','procurement_candidate':plan,'transport_candidates':opts,'scope':'single shipment, configured flat transport quotes'}
    selected=min(opts,key=lambda o:(o['cost_paise'],o['lead_days'],o['id']))
    return {'status':'FEASIBLE_CANDIDATE','procurement_candidate':plan,'transport':selected,'total_cost_paise':plan['procurement_cost_paise']+selected['cost_paise'],'estimated_days':plan['estimated_ready_days']+selected['lead_days'],'scope':'single shipment; candidate only, not approved for execution'}
def recovery_sim(s):
    from .intelligence import simulate_events
    return {'scenario':simulate_events(s),'scope':'current computed candidate, isolated simulation'}
REGISTRY.update({
 'calculate_reorder_level':('Inventory','Calculate product reorder threshold from configured rule',reorder),
 'calculate_penalty_cost':('Finance','Calculate one-day penalty scenario using configured contractual rule',penalty),
 'calculate_cost_savings':('Finance','Compare equivalent stored simulation procurement costs',savings),
 'evaluate_supplier_risk':('Procurement','Report recorded purchase history and current supplier constraints',supplier_risk),
 'optimize_supply_chain_plan':('Optimization','Evaluate a procurement and onward transport candidate',integrated),
 'simulate_recovery_plan':('Simulation','Simulate the current recovery candidate without modifying operations',recovery_sim),
})

def route_options(s):
    # Without a road matrix, solve the configured single-leg carrier selection;
    # do not invent roads, distances, or live traffic.
    from .routing import solve_route
    matrices=s.get('route_matrices',[])
    if matrices:return {'status':'CALCULATED','routes':[{'matrix_id':x['id'],'name':x['name'],**solve_route(x['matrix'])} for x in matrices]}
    return {'status':'CONFIGURATION_REQUIRED','reason':'Record a travel-time matrix for route optimization','single_leg_candidate':integrated(s)}
REGISTRY['optimize_delivery_route']=('Logistics','Evaluate configured single-leg transport options under capacity, budget and deadline',route_options)
