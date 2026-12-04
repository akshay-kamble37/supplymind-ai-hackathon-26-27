# Mandatory business tool audit

Derived from section 12 of `docs/original-requirements.md`. Name coverage is not equivalent to full semantics. Read tools share explicit organization-member scope and typed input/output contracts, with nested operational evidence represented as JSON records. Write tools use separate typed action inputs and existing server-side permissions and approvals. No external purchase or carrier action is enabled.

| # | Original tool | Registry | Implementation scope / gap |
|---|---|---|---|
| 1 | `get_inventory` | Read | Order-selected product across recorded warehouses; arbitrary warehouse/product selector pending. |
| 2 | `check_stock_availability` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 3 | `detect_stock_shortage` | Read | Order-based shortage; separate reorder threshold tool. |
| 4 | `calculate_reorder_level` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 5 | `reserve_inventory` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 6 | `transfer_inventory` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 7 | `release_inventory` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 8 | `search_suppliers` | Read | Selected-order SKU offers, not free-form search. |
| 9 | `compare_supplier_quotes` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 10 | `evaluate_supplier_risk` | Read | Recorded delivery observations, not calibrated predictive risk. |
| 11 | `check_supplier_capacity` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 12 | `create_purchase_order` | Governed action | Persistent internal procurement operation draft. |
| 13 | `submit_purchase_order` | Governed action | Internal commitment only; external dispatch disabled. |
| 14 | `cancel_purchase_order` | Governed action | Draft cancellation plus a separate approved outstanding-unit cancellation operation; no external supplier cancellation. |
| 15 | `request_supplier_quotation` | Governed action | Persisted internal request; no supplier dispatch. |
| 16 | `get_shipment_status` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 17 | `calculate_delivery_eta` | Read | Configured carrier lead time, not real-time ETA. |
| 18 | `optimize_delivery_route` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 19 | `compare_transport_options` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 20 | `create_shipment` | Governed action | Shipment created atomically by approved recovery; tool retrieves that record. |
| 21 | `reschedule_shipment` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 22 | `track_delivery` | Read | Recorded internal updates, no live carrier adapter. |
| 23 | `detect_disruption` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 24 | `analyze_root_cause` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 25 | `get_affected_orders` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 26 | `calculate_disruption_impact` | Read | Quantity and shortage; financial/delay exposure incomplete. |
| 27 | `generate_recovery_plans` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 28 | `create_disruption_ticket` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 29 | `optimize_procurement` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 30 | `optimize_inventory_allocation` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 31 | `optimize_warehouse_selection` | Read | Zero incremental stock-cost assumption. |
| 32 | `optimize_supply_chain_plan` | Read | Single-order and selected-portfolio joint optimization connected to separate approval and verified internal execution. |
| 33 | `validate_constraints` | Read | Implemented procurement constraints only. |
| 34 | `rank_recovery_plans` | Read | Offer-exclusion candidates and configured cost/time ordering. |
| 35 | `create_simulation` | Governed action | Stored isolated order-level scenario. |
| 36 | `simulate_supplier_failure` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 37 | `simulate_demand_surge` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 38 | `simulate_recovery_plan` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 39 | `compare_simulation_results` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 40 | `calculate_performance_metrics` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 41 | `calculate_procurement_cost` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 42 | `calculate_transportation_cost` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 43 | `calculate_penalty_cost` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 44 | `calculate_cost_savings` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 45 | `validate_budget` | Read | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 46 | `validate_business_policy` | Read | Demo/approval policy, not a full policy engine. |
| 47 | `request_human_approval` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 48 | `execute_recovery_plan` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |
| 49 | `send_notification` | Governed action | In-app only. |
| 50 | `verify_execution` | Governed action | Callable source implementation; exact original semantics require dedicated acceptance verification. |

Additional registered entries: `receive_inventory`, `update_shipment_status`, `request_shipment_schedule`.
