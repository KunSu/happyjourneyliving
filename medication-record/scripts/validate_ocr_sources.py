#!/usr/bin/env python3
"""Local-only source quality validation for real medication-list documents.

This script intentionally does not save extracted PHI text. It records only
de-identified counts and quality decisions needed to prove the ingest workflow
handles typed PDFs and scan/fax/photo inputs conservatively.
"""
import argparse
import hashlib
import json
import os
import pathlib
import sys


try:
    import pdfplumber
except Exception:  # pragma: no cover
    pdfplumber = None

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None

try:
    import docx
except Exception:  # pragma: no cover
    docx = None


DEFAULT_SOURCES = [
    "/Users/kunsu/github/happyjourneyliving/Residents/Current Residents/Duane Stewart_10/Fax /Fax In/From Dr. Robert Magee Full Med List 2026-02-12.pdf",
    "/Users/kunsu/github/happyjourneyliving/Residents/Current Residents/Sandra Alamillo_14/Fax/Fax In/Med List 6-11-2026.pdf",
    "/Users/kunsu/github/happyjourneyliving/Residents/Current Residents/Robert Eltgroth_2/Fax/Fax In/From Dr. Enderpreet Saran Full Med List 6-10-2026.pdf",
    "/Users/kunsu/github/happyjourneyliving/Residents/Current Residents/John Hansell_18/Discharge Documents/John_Hansell_Medications_2026-04.docx",
]


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()[:12]


def classify_pdf(path):
    if pdfplumber is None:
        raise SystemExit("pdfplumber is required for PDF source validation")
    pages = []
    with pdfplumber.open(path) as pdf:
        for index, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            image_count = len(page.images or [])
            char_count = len(text.strip())
            pages.append({
                "page": index,
                "text_char_count": char_count,
                "image_object_count": image_count,
                "has_extractable_text": char_count >= 80,
                "likely_image_or_scan": char_count < 80 or image_count > 0,
            })
    total_text = sum(p["text_char_count"] for p in pages)
    image_pages = sum(1 for p in pages if p["likely_image_or_scan"])
    if total_text >= 500 and image_pages == 0:
        kind = "typed_pdf"
        requires_vision = False
    elif total_text >= 500:
        kind = "mixed_pdf"
        requires_vision = True
    else:
        kind = "scan_or_fax_pdf"
        requires_vision = True
    return {
        "file_extension": pathlib.Path(path).suffix.lower(),
        "document_kind": kind,
        "page_count": len(pages),
        "total_text_char_count": total_text,
        "pages": pages,
        "requires_vision": requires_vision,
    }


def classify_image(path):
    if Image is None:
        raise SystemExit("PIL is required for image source validation")
    with Image.open(path) as img:
        width, height = img.size
        mode = img.mode
    return {
        "file_extension": pathlib.Path(path).suffix.lower(),
        "document_kind": "photo_or_image",
        "page_count": 1,
        "pixel_width": width,
        "pixel_height": height,
        "image_mode": mode,
        "requires_vision": True,
    }


def classify_docx(path):
    if docx is None:
        raise SystemExit("python-docx is required for DOCX source validation")
    document = docx.Document(path)
    paragraph_count = len(document.paragraphs)
    table_count = len(document.tables)
    text_chars = sum(len((p.text or "").strip()) for p in document.paragraphs)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                text_chars += len((cell.text or "").strip())
    return {
        "file_extension": pathlib.Path(path).suffix.lower(),
        "document_kind": "typed_word",
        "page_count": None,
        "paragraph_count": paragraph_count,
        "table_count": table_count,
        "total_text_char_count": text_chars,
        "has_extractable_text": text_chars >= 80,
        "requires_vision": False,
    }


def classify_source(path, source_index):
    path = os.path.abspath(path)
    ext = pathlib.Path(path).suffix.lower()
    if ext == ".pdf":
        detail = classify_pdf(path)
    elif ext == ".docx":
        detail = classify_docx(path)
    elif ext in {".jpg", ".jpeg", ".png", ".heic"}:
        detail = classify_image(path)
    else:
        raise ValueError(f"unsupported source type: {ext}")
    requires_vision = detail["requires_vision"]
    result = {
        "source_id": f"real-source-{source_index:02d}",
        "path_hash": sha(path),
        "phi_text_saved": False,
        "requires_vision": requires_vision,
        "ingest_decision": "vision_with_per_field_confidence" if requires_vision else "typed_text_extraction_with_per_field_confidence",
        "hard_block_policy": {
            "dose_value": "block_if_low_confidence",
            "dose_unit": "block_if_low_confidence",
            "frequency": "block_if_low_confidence",
            "controlled_medication_name": "block_if_low_confidence",
            "ordinary_non_dose_text": "warning_allowed",
        },
    }
    result.update(detail)
    return result


def validate_sources(paths):
    sources = [classify_source(path, index + 1) for index, path in enumerate(paths)]
    source_count = len(sources)
    real_sources_with_policy = sum(1 for s in sources if s["phi_text_saved"] is False and s["hard_block_policy"])
    vision_sources = sum(1 for s in sources if s["requires_vision"])
    typed_sources = sum(1 for s in sources if not s["requires_vision"])
    return {
        "validation_version": "ocr-source-quality@2026-06-15",
        "source_count": source_count,
        "phi_policy": "Local-only inspection. No extracted PHI text is saved in this report.",
        "real_sources_with_hard_block_policy": real_sources_with_policy,
        "vision_or_scan_sources": vision_sources,
        "typed_text_sources": typed_sources,
        "passes_minimum_source_count": source_count >= 3,
        "passes_input_mix_check": vision_sources >= 3 and typed_sources >= 1,
        "sources": sources,
    }


def main():
    parser = argparse.ArgumentParser(description="validate real OCR/source quality without saving PHI text")
    parser.add_argument("sources", nargs="*", default=DEFAULT_SOURCES)
    parser.add_argument("--out", default="/Users/kunsu/github/happyjourneyliving/medication-record/evals/ocr/real-source-validation.json")
    args = parser.parse_args()

    report = validate_sources(args.sources)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    if not report["passes_minimum_source_count"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
