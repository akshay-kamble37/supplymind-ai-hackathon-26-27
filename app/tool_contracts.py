"""Result contracts for every registered read-only business tool."""
from typing import Any,Literal
from pydantic import BaseModel,ConfigDict,create_model
class ResultModel(BaseModel):
    model_config=ConfigDict(extra='allow',strict=True)
class OptimizationResult(ResultModel):
    solver:str
    solver_status:str
    demand:int
    available_allocated:int
    shortage:int
    unmet:int
    procurement_cost_paise:int
    budget_available_paise:int
    allocations:list[dict[str,Any]]
    purchases:list[dict[str,Any]]
    reason:str|None
    assumptions:list[str]
    estimated_ready_days:int
Rows=list[dict[str,Any]]
Object=dict[str,Any]
def model(name,**fields):
    return create_model(name,__base__=ResultModel,**{k:(t,...) for k,t in fields.items()})
class ReorderResult(ResultModel):
    status:Literal['CONFIGURATION_REQUIRED','CALCULATED']
    reason:str|None=None
    reorder_level:int|None=None
    available:int|None=None
    replenishment_units:int|None=None
class PenaltyResult(ResultModel):
    status:Literal['CONFIGURATION_REQUIRED','SCENARIO_ONLY']
    reason:str|None=None
    unfulfilled_units:int|None=None
    one_day_exposure_paise:int|None=None
class IntegratedResult(ResultModel):
    status:Literal['CONFIGURATION_REQUIRED','INFEASIBLE','UNRESOLVED','FEASIBLE_CANDIDATE']
    candidates:Rows
class RouteResult(ResultModel):
    status:str
    routes:Rows|None=None
    reason:str|None=None
    single_leg_candidate:Object|None=None
class PersistedForecastResult(ResultModel):
    status:str
    observations:int
    forecast:dict[str,Any]|None=None
    backtest:dict[str,Any]|None=None
    sku:str|None=None
    required_observations:int|None=None
    source:str|None=None
    period_semantics:str|None=None
class PersistedInventoryPolicyResult(ResultModel):
    status:str
    on_hand_units:int|None=None
    sku:str|None=None
    reason:str|None=None
    average_daily_demand:float|None=None
    demand_stddev:float|None=None
    lead_time_days:int|None=None
    safety_stock:dict[str,Any]|None=None
    reorder_policy:dict[str,Any]|None=None
    inventory_cover:dict[str,Any]|None=None
    stockout_risk:dict[str,Any]|None=None
    source:str|None=None

OUTPUT_MODELS={
 'get_inventory':model('InventoryResult',inventory=Rows),
 'check_stock_availability':model('AvailabilityResult',available=int,requested=int),
 'detect_stock_shortage':model('ShortageResult',shortage=int),
 'search_suppliers':model('SupplierSearchResult',offers=Rows),
 'compare_supplier_quotes':model('QuoteComparisonResult',offers=Rows),
 'check_supplier_capacity':model('CapacityResult',eligible_capacity=int,eligible_offers=Rows,excluded_offers=Rows,scope=str),
 'calculate_disruption_impact':model('DisruptionImpactResult',order_id=str,ordered=int,shortage=int,deadline_days=int,solver_status=str,recovery_procurement_cost_paise=int|None,unmet_units_in_candidate=int,remaining_budget_paise=int,one_day_shortage_penalty_scenario_paise=int|None,penalty_rule_configured=bool,scope=str),
 'optimize_procurement':OptimizationResult,
 'validate_constraints':model('ConstraintResult',solver_status=str,reason=str|None,assumptions=list[str],checks=dict[str,bool|None],scope=str),
 'calculate_procurement_cost':model('ProcurementCostResult',solver_status=str,procurement_cost_paise=int,unmet=int,scope=str),
 'validate_budget':model('BudgetResult',budget_available_paise=int,procurement_cost_paise=int,within_budget=bool,demand_fulfilled=bool),
 'get_shipment_status':model('ShipmentStatusResult',shipments=Rows),
 'track_delivery':model('TrackingResult',shipments=Rows),
 'compare_transport_options':model('CarrierOptionsResult',options=Rows),
 'calculate_delivery_eta':model('DeliveryEtaResult',configured_lead_times=Rows,live_tracking=bool),
 'get_affected_orders':model('AffectedOrdersResult',potentially_affected_orders=Rows),
 'detect_disruption':model('DisruptionResult',disruptions=Rows,shortage=int),
 'optimize_inventory_allocation':model('AllocationResult',allocations=Rows,shortage=int),
 'generate_recovery_plans':model('RecoveryResult',candidate=OptimizationResult),
 'compare_simulation_results':model('SimulationComparisonResult',stored_scenarios=Rows),
 'validate_business_policy':model('PolicyResult',demo_only=bool,separate_approval_required=bool,external_commitments=bool),
 'analyze_root_cause':model('RootCauseResult',observed_shortage=int,excluded_offers=Rows,eligible_capacity=int,scope=str),
 'optimize_warehouse_selection':model('WarehouseSelectionResult',allocations=Rows,solver_status=str,scope=str),
 'calculate_transportation_cost':model('TransportCostResult',cost_options=Rows,scope=str),
 'simulate_supplier_failure':model('SupplierFailureResult',baseline=OptimizationResult,cases=Rows,scope=str),
 'simulate_demand_surge':model('DemandSurgeResult',baseline=OptimizationResult,scenario=OptimizationResult,scenario_demand=int,assumption=str),
 'calculate_performance_metrics':model('PerformanceResult',metrics=Rows),
 'rank_recovery_plans':model('RankResult',ranked_candidates=Rows,infeasible_count=int,objective=str),
 'calculate_reorder_level':ReorderResult,
 'calculate_penalty_cost':PenaltyResult,
 'calculate_cost_savings':model('SavingsResult',comparisons=Rows,scope=str),
 'evaluate_supplier_risk':model('SupplierRiskResult',suppliers=Rows),
 'optimize_supply_chain_plan':IntegratedResult,
 'simulate_recovery_plan':model('RecoverySimulationResult',scenario=Object,scope=str),
 'optimize_delivery_route':RouteResult,
 'forecast_sku_demand':PersistedForecastResult,
 'calculate_inventory_policy':PersistedInventoryPolicyResult,
}
def validate_result(name,value):
    return OUTPUT_MODELS[name].model_validate(value).model_dump(mode='json',exclude_unset=True)
