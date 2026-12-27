# SupplyMind AI — Agentic Intelligence Foundation

## Delivered in this change

This branch adds deterministic, dependency-light business calculation primitives:

- Demand baselines: moving average, weighted moving average and explicitly requested seasonal-naive forecasting.
- Forecast evaluation: MAE, RMSE, MAPE (zero actuals excluded and counted) and expanding-origin rolling backtests.
- Inventory calculations: safety stock, reorder point, EOQ, days of inventory, simple stockout-risk classification and ABC/XYZ segmentation.
- Unit tests for the calculation contracts.

## Deliberate boundaries

These are calculation services, not autonomous production agents. Callers must fetch tenant-authorized data, validate organization membership and permissions, and persist execution/audit records. No service here changes stock, creates purchase orders, contacts suppliers, sends messages or books transport.

The forecast baselines are intentionally simple. They do not claim causal forecasting, confidence intervals, external-variable support or a trained seasonal model. Seasonal-naive forecasting must be requested with an appropriate season length. The stockout classification compares supplied on-hand cover to supplied lead time; it is not a probabilistic stockout model. ABC/XYZ thresholds are transparent conventional heuristics and should be configurable for each organization before operational use.

## Next integration steps

1. Wire these services into the authorized business-service layer and add SKU/location/date-series data contracts.
2. Add persistence for forecast runs, model version, source-data watermark, metrics and user approvals.
3. Register tools in the existing allowlisted registry with organization-scoped input validation.
4. Add agent nodes and workflows that call these deterministic services and explain results without inventing facts.
5. Add Excel/CSV ingestion with safe parsing, limits, formula handling and export tests.
6. Add durable job/outbox processing before enabling external provider actions.
7. Add integration adapters for Langfuse, n8n, Resend, Twilio, Sarvam and Exotel. Credentials and provider-side account setup must be supplied privately by the project owner.
8. Complete CI, PostgreSQL, browser, security and deployment verification before enabling public production.

## Run tests

From repository root:

```bash
python -m pytest -q tests/test_agentic_intelligence.py
```
