"""Bounded, non-executing PDF document extraction for supply-chain paperwork."""
from __future__ import annotations
import hashlib
import re

MAX_PDF_BYTES=10*1024*1024
MAX_PAGES=100
MAX_TEXT_CHARS=500_000
MAX_OCR_IMAGES=20

def extract_document(data: bytes, filename: str, allow_local_ocr: bool = False) -> dict:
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
        ocr_images_processed=0
        if not text.strip() and allow_local_ocr:
            import os
            if os.getenv("ENABLE_LOCAL_OCR","false").lower()!="true":
                raise ValueError("Local OCR requires ENABLE_LOCAL_OCR=true")
            try:
                from PIL import Image
                import pytesseract
                import io as image_io
                command=os.getenv("TESSERACT_CMD","").strip()
                if command:
                    pytesseract.pytesseract.tesseract_cmd=command
                extracted=[]
                for page in reader.pages:
                    for image_file in page.images:
                        if ocr_images_processed>=MAX_OCR_IMAGES or sum(len(x) for x in extracted)>=MAX_TEXT_CHARS:
                            break
                        try:
                            with Image.open(image_io.BytesIO(image_file.data)) as image:
                                image=image.convert("RGB")
                                image.thumbnail((2400,2400))
                                extracted.append(pytesseract.image_to_string(image,timeout=15))
                                ocr_images_processed+=1
                        except Exception:
                            continue
                text="\n".join(extracted)[:MAX_TEXT_CHARS]
            except ImportError:
                raise ValueError("Install Pillow and pytesseract to enable local OCR") from None
            except Exception as exc:
                if type(exc).__name__=="TesseractNotFoundError":
                    raise ValueError("Tesseract OCR binary is not installed or configured") from None
                raise ValueError("Local OCR could not process this document") from None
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
    return {"filename":filename[:180],"document_type":kind,"pages":len(pages),"character_count":len(text),"ocr_images_processed":ocr_images_processed,"content_sha256":hashlib.sha256(data).hexdigest(),"extracted_fields":fields,"text_preview":text[:1200],"limitations":["Scanned-document OCR is optional, local-only and requires Tesseract; extracted values need human verification","Extracted fields are suggestions and require human verification","No financial or purchasing action is performed"]}
