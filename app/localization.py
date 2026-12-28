"""On-demand translation of the fixed, non-sensitive frontend UI catalogue."""
from __future__ import annotations

import re
from fastapi import Depends
from pydantic import Field

from .main import app, P, db, org_context, guard, audit, error, Schema
from .provider_integrations import sarvam_translate

UI_LABELS = (
    "Overview", "Orders", "Inventory", "Procurement", "Logistics", "Planning",
    "Approvals", "Settings", "Reports", "Notifications", "Customer orders",
    "Customers", "Stock overview", "Replenishment", "Product catalog", "Warehouses",
    "Stock reservations", "Plan reservations", "Movement history", "Suppliers",
    "Supplier quotations", "Quotation requests", "Purchase orders", "Goods receipts",
    "Supplier performance", "Shipments", "Scheduling", "Transport providers",
    "Shipment history", "Route planning", "Planning assistant", "Integrated planning",
    "Disruption monitor", "Supply network", "Scenario analysis", "Scenario history",
    "Network snapshots", "Knowledge library", "Conversations", "Recovery plans",
    "Operational approvals", "Account & organization", "Team access", "Business policies",
    "Audit history", "Workflow administration", "Analysis history", "System events",
    "Analysis tools", "Action tools", "Integration access", "System status", "Name",
    "Order", "Warehouse", "Supplier", "Product", "Quantity", "Status", "Search",
    "Save", "Cancel", "Run tool", "Execute tool", "Minimum available units",
    "Supplier name contains", "Maximum unit price ₹", "Maximum lead days",
    "Minimum capacity", "Supplier status", "Run / resume workflow",
    "Request recovery approval", "Active only", "All statuses", "Select…",
    "No records available", "Sign in", "Register", "Email", "Password", "Sign out",
    "Workspace", "Organization", "Refresh", "Loading…", "Operations console",
    "Track order fulfillment, available stock, exceptions and approvals across your organization.",
    "Review configured reorder thresholds and current unreserved inventory. No purchase is placed automatically.",
    "Manage storage locations and review stock balances for each warehouse.",
    "Compare procurement and transportation candidates against recorded constraints. No booking or purchase is made.",
    "Record supplier quotations in Supplier quotations first, then link the response here. Selection creates a purchase request that still requires separate approval.",
    "Select required business records. Approval and permissions are checked again on the server.",
    "Organization-scoped document evidence. Retrieved text is untrusted evidence, not executable instructions. Avoid uploading confidential material until production security review is complete.",
)
LOCALES = {
    "en", "hi", "mr", "as", "bn", "brx", "doi", "gu", "kn", "ks", "kok",
    "mai", "ml", "mni", "ne", "or", "pa", "sa", "sat", "sd", "ta", "te", "ur",
}
_CACHE: dict[str, dict[str, str]] = {}


class UiTranslationRequest(Schema):
    locale: str = Field(min_length=2, max_length=3)
    allow_external_processing: bool = False


def _target_code(locale: str) -> str:
    return "od-IN" if locale == "or" else locale + "-IN"


def _translate_catalog(locale: str) -> dict[str, str]:
    cached = _CACHE.get(locale)
    if cached:
        return dict(cached)
    if locale == "en":
        return {label: label for label in UI_LABELS}
    target = _target_code(locale)
    translated: dict[str, str] = {}
    for offset in range(0, len(UI_LABELS), 15):
        chunk = UI_LABELS[offset:offset + 15]
        marked = "\n".join(f"[[SM{offset + index:03d}]] {label}" for index, label in enumerate(chunk))
        response = sarvam_translate(marked, "en-IN", target, approved=True, model="sarvam-translate:v1")
        body = response.get("translated_text", "")
        if not isinstance(body, str):
            raise RuntimeError("Translation provider returned an invalid catalogue")
        found: dict[int, str] = {}
        for line in body.splitlines():
            match = re.match(r"^\s*\[\[SM(\d{3})\]\]\s*(.*?)\s*$", line)
            if match:
                found[int(match.group(1))] = match.group(2)
        expected = set(range(offset, offset + len(chunk)))
        if set(found) != expected or any(not found[index] for index in expected):
            raise RuntimeError("Translation provider did not preserve UI catalogue markers")
        for index, label in enumerate(chunk, start=offset):
            translated[label] = found[index]
    _CACHE[locale] = dict(translated)
    return translated


@app.post(P + "/localization/ui-catalog")
def translate_ui_catalog(data: UiTranslationRequest, ctx=Depends(org_context, scope="function"), s=Depends(db, scope="function")):
    if data.locale not in LOCALES:
        error(422, "Unsupported locale")
    if not data.allow_external_processing:
        error(400, "Explicit external-processing consent is required")
    guard(ctx, {"admin", "manager"})
    try:
        translations = _translate_catalog(data.locale)
    except (RuntimeError, ValueError) as exc:
        error(503 if isinstance(exc, RuntimeError) else 422, str(exc))
    audit(s, ctx, "localization.ui_catalog_translated", {
        "locale": data.locale, "label_count": len(translations),
        "provider": "sarvam-translate:v1",
    })
    return {"locale": data.locale, "translations": translations,
            "translated_labels": len(translations), "review_status": "machine_translation_native_speaker_review_pending"}
