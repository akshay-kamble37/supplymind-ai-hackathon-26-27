"""Bounded, non-executing PDF document extraction for supply-chain paperwork."""
from __future__ import annotations
import hashlib
import re

MAX_PDF_BYTES=10*1024*1024
MAX_PAGES=100
MAX_TEXT_CHARS=500_000

def extract_document(data: bytes, filename: str) -> dict:
    if not data or len(data)>MAX_PDF_BYTES:
        raise ValueError("PDF must be between 1 byte and 10 MiB")
    if not filename.lower().endswith(".pdf") or not data.startswith(b"%PDF-"):
        raise ValueError("Only valid PDF documents are supported")
    try:
        from pypdf import PdfReader
        import io
        reader=PdfReader(io.BytesIO(data),strict=True)
        if len(reader.pages)>MAX_PAGES:
            raise ValueError("PDF exceeds the 100-page limit")
        pages=[]
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        text="\n".join(pages)[:MAX_TEXT_CHARS]
    except ValueError:
        raise
    except Exception:
        raise ValueError("PDF could not be safely parsed; scanned PDFs require OCR") from None
    patterns={
        "document_number":r"(?i)\b(?:invoice|po|purchase order|quotation|quote)\s*(?:no|number|#)?\s*[:.-]?\s*([A-Z0-9/-]{3,40})",
        "document_date":r"(?i)\b(?:invoice date|date)\s*[:.-]?\s*(\d{1,4}[-/ ]\d{1,2}[-/ ]\d{1,4})",
        "currency_amount":r"(?i)\b(?:grand total|total amount|net payable|amount due|total)\s*[:.-]?\s*(?:INR|₹|Rs\.?\s*)?([0-9][0-9,]*(?:\.\d{1,2})?)",
        "gstin":r"\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b",
    }
    fields={}
    for key,pattern in patterns.items():
        found=re.findall(pattern,text)
        fields[key]=found[0].strip() if found else None
    kind="invoice" if re.search(r"(?i)invoice|tax invoice",text) else "purchase_order" if re.search(r"(?i)purchase order|\bPO\b",text) else "quotation" if re.search(r"(?i)quotation|quote",text) else "unknown"
    return {"filename":filename[:180],"document_type":kind,"pages":len(pages),"character_count":len(text),"content_sha256":hashlib.sha256(data).hexdigest(),"extracted_fields":fields,"text_preview":text[:1200],"limitations":["Text-layer extraction only; scanned images need OCR","Extracted fields are suggestions and require human verification","No financial or purchasing action is performed"]}
