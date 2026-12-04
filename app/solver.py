"""Optional integer CP-SAT solver for the existing single-SKU recovery contract."""
from ortools.sat.python import cp_model

def solve(data):
    model=cp_model.CpModel()
    demand=data['order']['quantity']; deadline=data['order']['deadline_days']
    budget=data['budget_paise']-data['committed_paise']
    if budget<0: return None
    stock_vars=[model.new_int_var(0,min(demand,max(0,s['quantity']-s['reserved'])),f'stock_{i}') for i,s in enumerate(data['stock'])]
    eligible=[o for o in data['offers'] if o['active'] and o['lead_days']<=deadline]
    buy_vars=[model.new_int_var(0,min(demand,o['capacity'],budget//o['price_paise']),f'buy_{i}') for i,o in enumerate(eligible)]
    for i,(v,o) in enumerate(zip(buy_vars,eligible)):
        used=model.new_bool_var(f'used_{i}');model.add(v>=o.get('minimum_order_units',1)*used);model.add(v<=min(demand,o['capacity'],budget//o['price_paise'])*used)
    model.add(sum(stock_vars)+sum(buy_vars)==demand)
    cost=sum(v*o['price_paise'] for v,o in zip(buy_vars,eligible))
    model.add(cost<=budget);model.minimize(cost)
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=3;solver.parameters.num_search_workers=1
    status=solver.solve(model)
    result={'solver':'OR-Tools CP-SAT','solver_status':solver.status_name(status),'demand':demand,'budget_available_paise':budget,'assumptions':['Single SKU, zero-cost stock, supplier lead time includes arrival; configured minimum purchase lots; no onward transportation modeled'],'solver_runtime_seconds':solver.wall_time}
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        return {**result,'allocations':[],'purchases':[],'available_allocated':0,'shortage':demand,'unmet':demand,'procurement_cost_paise':0,'estimated_ready_days':0,'reason':'No feasible solution proved' if status==cp_model.INFEASIBLE else 'Solver did not establish feasibility'}
    allocations=[{'stock_id':s['id'],'quantity':solver.value(v)} for v,s in zip(stock_vars,data['stock']) if solver.value(v)]
    purchases=[{'offer_id':o['id'],'supplier':o['supplier'],'quantity':solver.value(v),'cost_paise':solver.value(v)*o['price_paise'],'lead_days':o['lead_days']} for v,o in zip(buy_vars,eligible) if solver.value(v)]
    allocated=sum(a['quantity'] for a in allocations)
    return {**result,'allocations':allocations,'purchases':purchases,'available_allocated':allocated,'shortage':demand-allocated,'unmet':0,'procurement_cost_paise':sum(p['cost_paise'] for p in purchases),'estimated_ready_days':max([p['lead_days'] for p in purchases],default=0),'reason':None}
