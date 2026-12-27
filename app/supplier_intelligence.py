"""Transparent supplier scorecards built only from supplied historical observations."""
from __future__ import annotations

from math import isfinite


def supplier_scorecard(deliveries: list[dict], quality_events: list[dict] | None = None) -> dict:
    if not deliveries:
        raise ValueError("At least one delivery observation is required")
    lead_times = []
    on_time = 0
    total = 0
    for row in deliveries:
        lead = float(row["actual_lead_days"])
        promised = float(row["promised_lead_days"])
        if not all(isfinite(x) and x >= 0 for x in (lead, promised)):
            raise ValueError("Lead times must be finite and non-negative")
        total += 1
        on_time += int(lead <= promised)
        lead_times.append(lead)
    quality_events = quality_events or []
    inspected = sum(int(x.get("inspected_units", 0)) for x in quality_events)
    defects = sum(int(x.get("defective_units", 0)) for x in quality_events)
    if inspected < 0 or defects < 0 or defects > inspected:
        raise ValueError("Quality event counts are inconsistent")
    avg_lead = sum(lead_times) / len(lead_times)
    return {
        "delivery_observations": total,
        "on_time_delivery_rate": round(on_time / total, 4),
        "average_actual_lead_days": round(avg_lead, 4),
        "lead_time_range_days": [min(lead_times), max(lead_times)],
        "quality_inspected_units": inspected,
        "quality_defective_units": defects,
        "defect_rate": round(defects / inspected, 4) if inspected else None,
        "limitations": ["scorecard reflects only supplied observations",
                        "does not infer future reliability or verify source records"],
    }
