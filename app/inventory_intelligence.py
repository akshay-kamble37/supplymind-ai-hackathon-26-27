"""Deterministic inventory policy calculations; no autonomous stock writes."""
from __future__ import annotations

from math import isfinite, sqrt
from statistics import mean, pstdev


def _positive(name: str, value: float, allow_zero: bool = False) -> float:
    number = float(value)
    if not isfinite(number) or number < 0 or (not allow_zero and number == 0):
        raise ValueError(f"{name} must be a finite {'non-negative' if allow_zero else 'positive'} number")
    return number


def safety_stock(daily_demand_stddev: float, lead_time_days: float,
                 service_factor: float) -> dict:
    sigma = _positive("daily_demand_stddev", daily_demand_stddev, True)
    lead = _positive("lead_time_days", lead_time_days, True)
    z = _positive("service_factor", service_factor, True)
    quantity = z * sigma * sqrt(lead)
    return {"safety_stock_units": round(quantity, 4),
            "inputs": {"daily_demand_stddev": sigma, "lead_time_days": lead,
                       "service_factor": z},
            "assumption": "fixed lead time; demand variability only"}


def reorder_point(average_daily_demand: float, lead_time_days: float,
                  safety_stock_units: float = 0) -> dict:
    demand = _positive("average_daily_demand", average_daily_demand, True)
    lead = _positive("lead_time_days", lead_time_days, True)
    safety = _positive("safety_stock_units", safety_stock_units, True)
    point = demand * lead + safety
    return {"reorder_point_units": round(point, 4),
            "cycle_demand_units": round(demand * lead, 4),
            "safety_stock_units": safety}


def economic_order_quantity(annual_demand: float, order_cost: float,
                            annual_holding_cost_per_unit: float) -> dict:
    demand = _positive("annual_demand", annual_demand)
    ordering = _positive("order_cost", order_cost)
    holding = _positive("annual_holding_cost_per_unit", annual_holding_cost_per_unit)
    quantity = sqrt((2 * demand * ordering) / holding)
    return {"eoq_units": round(quantity, 4),
            "assumption": "constant demand, fixed ordering and holding costs; no MOQ or quantity discounts"}


def days_of_inventory(on_hand_units: float, average_daily_demand: float) -> dict:
    stock = _positive("on_hand_units", on_hand_units, True)
    demand = _positive("average_daily_demand", average_daily_demand, True)
    return {"days_of_inventory": round(stock / demand, 4) if demand else None,
            "status": "NO_DEMAND_BASELINE" if demand == 0 else "CALCULATED"}


def stockout_risk(on_hand_units: float, average_daily_demand: float,
                  replenishment_lead_days: float) -> dict:
    cover = days_of_inventory(on_hand_units, average_daily_demand)["days_of_inventory"]
    lead = _positive("replenishment_lead_days", replenishment_lead_days, True)
    if cover is None:
        level = "UNKNOWN_NO_DEMAND_BASELINE"
    elif cover < lead:
        level = "HIGH"
    elif cover <= lead * 1.2:
        level = "MEDIUM"
    else:
        level = "LOW"
    return {"days_of_inventory": cover, "lead_time_days": lead,
            "risk_level": level, "basis": "on-hand cover compared with supplied lead time; no uncertainty model"}


def abc_xyz_classification(items: list[dict]) -> list[dict]:
    """ABC by annual consumption value; XYZ by population CV of demand history."""
    if not items:
        return []
    normalized = []
    for item in items:
        sku = str(item.get("sku", "")).strip()
        if not sku:
            raise ValueError("each item requires a non-empty sku")
        value = _positive("annual_consumption_value", item.get("annual_consumption_value", 0), True)
        history = [_positive("demand", x, True) for x in item.get("demand_history", [])]
        cv = (pstdev(history) / mean(history)) if history and mean(history) else None
        normalized.append({"sku": sku, "annual_consumption_value": value, "cv": cv})
    total = sum(x["annual_consumption_value"] for x in normalized)
    ordered = sorted(normalized, key=lambda x: (-x["annual_consumption_value"], x["sku"]))
    cumulative = 0.0
    result = []
    for item in ordered:
        share = item["annual_consumption_value"] / total if total else 0.0
        cumulative += share
        abc = "A" if cumulative - share < 0.8 else ("B" if cumulative - share < 0.95 else "C")
        cv = item["cv"]
        xyz = "X" if cv is not None and cv <= 0.5 else ("Y" if cv is not None and cv <= 1.0 else ("Z" if cv is not None else "UNCLASSIFIED"))
        result.append({"sku": item["sku"], "abc": abc, "xyz": xyz,
                       "annual_value_share": round(share, 4),
                       "coefficient_of_variation": round(cv, 4) if cv is not None else None})
    return result
