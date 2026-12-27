"""Durable outbox dispatcher. Delivery is opt-in and never blocks a DB transaction."""
from __future__ import annotations
import os
from sqlalchemy import select
from .db import IntegrationOutbox, now
from .provider_integrations import trigger_n8n_webhook

def dispatch_due(session, limit: int = 10) -> int:
    enabled=[]
    if os.getenv("ENABLE_N8N_WEBHOOKS", "false").lower() == "true":
        enabled.append("n8n")
    if os.getenv("ENABLE_TWILIO_MESSAGING", "false").lower() == "true":
        enabled.append("twilio")
    if os.getenv("ENABLE_RESEND_OPERATIONS", "false").lower() == "true" and all(os.getenv(name) for name in ("RESEND_API_KEY","RESEND_FROM","RESEND_WEBHOOK_SECRET")):
        enabled.append("resend")
    if not enabled:
        return 0
    rows=session.scalars(
        select(IntegrationOutbox).where(
            IntegrationOutbox.destination.in_(tuple(enabled)),
            IntegrationOutbox.status=="PENDING",
            IntegrationOutbox.next_attempt_at<=now(),
        ).order_by(IntegrationOutbox.created_at,IntegrationOutbox.id).limit(max(1,min(limit,50))).with_for_update(skip_locked=True)
    ).all()
    delivered=0
    for row in rows:
        row.attempts += 1
        try:
            if row.destination=="n8n":
                result=trigger_n8n_webhook({**row.payload,"outbox_id":row.id,"idempotency_key":row.idempotency_key},approved=True)
                response=result.get("response",{})
                row.provider_reference=str(response.get("executionId") or response.get("id") or "")[:120] or None
                row.status="SENT"
                row.delivered_at=None
                row.last_error_type=None
                delivered+=1
            elif row.destination=="resend":
                from .provider_integrations import send_resend_email
                result=send_resend_email(row.payload["to"],row.payload["subject"],row.payload["html"],approved=True,idempotency_key=row.idempotency_key)
                response=result.get("response",{})
                row.provider_reference=str(response.get("id") or "")[:120] or None
                row.status="SENT"
                row.delivered_at=None
                row.last_error_type=None
                delivered+=1
            elif row.destination=="twilio":
                # Ambiguous timeouts must not trigger duplicate customer messages.
                from .provider_integrations import send_twilio_message
                base=os.getenv("PUBLIC_BASE_URL","").rstrip("/")
                callback=(base+"/api/v1/integrations/twilio/status?outbox_id="+row.id) if base.startswith("https://") else None
                result=send_twilio_message(row.payload["to"],row.payload["body"],approved=True,status_callback=callback)
                response=result.get("response",{})
                row.provider_reference=str(response.get("sid") or "")[:120] or None
                row.status="SENT"
                row.delivered_at=None
                row.last_error_type=None
                delivered+=1
        except Exception as exc:
            row.last_error_type=type(exc).__name__
            if row.destination=="twilio" or row.attempts>=6:
                row.status="FAILED"
            else:
                row.next_attempt_at=now()+min(3600,15*(2**(row.attempts-1)))
    return delivered

def accept_callback(session, payload: dict) -> dict:
    outbox_id=payload.get("outbox_id")
    if not isinstance(outbox_id,str) or len(outbox_id)>36:
        raise ValueError("Invalid outbox reference")
    row=session.get(IntegrationOutbox,outbox_id)
    if not row or row.destination!="n8n":
        raise LookupError("Outbox event not found")
    execution_id=str(payload.get("execution_id") or "")[:120]
    if execution_id and row.provider_reference and execution_id!=row.provider_reference:
        raise ValueError("Callback execution reference does not match the dispatched workflow")
    status=payload.get("status")
    if status not in {"success","failure"}:
        raise ValueError("Callback status must be success or failure")
    if status=="success" and row.status=="SENT":
        row.status="DELIVERED"
        row.delivered_at=now()
        row.last_error_type=None
        row.provider_reference=execution_id or row.provider_reference
    elif status=="failure" and row.status=="SENT":
        row.status="FAILED"
        row.last_error_type="N8nExecutionFailure"
        row.provider_reference=execution_id or row.provider_reference
    return {"outbox_id":row.id,"status":row.status}
