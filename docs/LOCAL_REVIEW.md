# Local acceptance review

Record the exact commit (`git rev-parse HEAD`), OS, Python/Node versions, database type, page URL, user role, steps, expected behavior, actual behavior and console/network error. Redact passwords, tokens, database URLs, personal data and authorization headers.

- [ ] Setup from a fresh checkout and migrate local database.
- [ ] Both localhost interfaces load and reach the same backend.
- [ ] Register, sign in, sign out, refresh, password and profile controls.
- [ ] Create organization and invite separate reviewer; test role boundaries.
- [ ] Product, warehouse, stock, supplier, customer and quotation creation/editing/search.
- [ ] Customer order and shortage calculation.
- [ ] Procurement quotation response, selection, approval, receipt and cancellation.
- [ ] Integrated planning: candidate, budget/capacity/deadline validation, separate approval, execution and replay.
- [ ] Shipment and delivery state transitions; stock reconciliation.
- [ ] Replenishment, disruptions, approval expiry and notifications.
- [ ] Planning assistant tool evidence; distinguish actual model execution from fallback.
- [ ] Digital twin graph, scenario comparison and historical snapshot.
- [ ] Document ingestion, lexical retrieval, index management, and optional semantic retrieval.
- [ ] Workflow progress, retries, optional local PostgreSQL worker and scoped read-only MCP.
- [ ] Language selections, translated labels and honest fallback.
- [ ] Report export, mobile layout, error/loading states, empty dropdowns.
- [ ] Restart servers and confirm data persistence.
- [ ] Record all failed or unimplemented functionality in the final checklist.

Do not use live confidential records or external purchasing/payment actions. Keep testing on localhost. No real SMTP or inference service is needed for the default deterministic run.
