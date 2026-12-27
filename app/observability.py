"""Optional Langfuse v5 tracing with strict payload minimization."""
from __future__ import annotations
import logging
import os

log = logging.getLogger("supplymind.observability")

def trace_operation(name: str, organization_id: str, operation: str,
                   input_summary: dict, output_summary: dict) -> str | None:
    if os.getenv("ENABLE_LANGFUSE", "false").lower() != "true":
        return None
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        return None
    try:
        # The SDK reads LANGFUSE_BASE_URL; accept the older project variable too.
        if os.getenv("LANGFUSE_HOST") and not os.getenv("LANGFUSE_BASE_URL"):
            os.environ["LANGFUSE_BASE_URL"] = os.environ["LANGFUSE_HOST"]
        from langfuse import get_client
        client = get_client()
        with client.start_as_current_observation(
            as_type="span", name=name,
            input={"organization_id": organization_id, **input_summary},
            metadata={"operation": operation, "service": "supplymind-ai"},
        ) as span:
            span.update(output=output_summary)
            trace_id = getattr(span, "trace_id", None)
        client.flush()
        return trace_id
    except Exception as exc:
        # Observability must never make a business operation fail.
        log.warning("langfuse_trace_failed error_type=%s", type(exc).__name__)
        return None
