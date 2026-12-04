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
