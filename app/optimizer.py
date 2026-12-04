"""Exact bounded quantity optimization; integer paise, explicit feasibility.
Assumes zero-cost stock allocation, no transit or handling costs, and lead_days
includes availability at the fulfillment warehouse. No live shipment estimates.
"""
def optimize_linear(data):
 order=data['order']; demand=order['quantity']; remaining=demand; allocations=[]
 for stock in data['stock']:
  take=min(remaining,stock['quantity']-stock['reserved'])
  if take: allocations.append({'stock_id':stock['id'],'quantity':take}); remaining-=take
 missing=remaining
 eligible=sorted((o for o in data['offers'] if o['active'] and o['lead_days']<=order['deadline_days']),key=lambda o:(o['price_paise'],o['lead_days'],o['id']))
 # With one SKU, divisible integer units, linear cost, no fixed charges or MOQ,
 # greedy sorted unit cost is exact (exchange argument).
 purchases=[]; cost=0
 for offer in eligible:
  take=min(remaining,offer['capacity'])
  if take:
   subtotal=take*offer['price_paise']; cost+=subtotal; remaining-=take
   purchases.append({'offer_id':offer['id'],'supplier':offer['supplier'],'quantity':take,'cost_paise':subtotal,'lead_days':offer['lead_days']})
 budget=data['budget_paise']-data['committed_paise']; feasible=remaining==0 and cost<=budget
 return {'solver':'exact single-SKU linear allocation','solver_status':'OPTIMAL' if feasible else 'INFEASIBLE','demand':demand,'available_allocated':demand-missing,'shortage':missing,'unmet':remaining,'procurement_cost_paise':cost,'budget_available_paise':budget,'allocations':allocations,'purchases':purchases,'reason':None if feasible else ('Insufficient eligible capacity' if remaining else 'Minimum procurement cost exceeds budget'),'assumptions':['Supplier lead time includes arrival at fulfillment warehouse','Inventory allocation has no incremental cost','No fixed charges, minimum order quantities, or onward transport constraints modeled'],'estimated_ready_days':max([p['lead_days'] for p in purchases],default=0)}

def optimize(data):
    import os
    # A greedy allocation cannot enforce a minimum purchase lot.
    if any(o.get('minimum_order_units',1)>1 for o in data['offers']):
        from .solver import solve
        result=solve(data)
        if result is None:raise RuntimeError('Minimum-order solver unavailable')
        return result
    if os.getenv('OPTIMIZATION_ENGINE','linear')=='ortools':
        from .solver import solve
        result=solve(data)
        if result is not None: return result
    return optimize_linear(data)
