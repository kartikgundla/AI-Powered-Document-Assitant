import csv
import json
import re
import sys
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "data" / "pdfs"
PAGES_DIR = ROOT / "data" / "pages"
REPORT = ROOT / "data" / "extraction_report.csv"
PAGES_DIR.mkdir(parents=True, exist_ok=True)

DEVA = re.compile(r"[\u0900-\u097F]")
LATIN = re.compile(r"[A-Za-z]")
ENGLISH = re.compile(r"\b(the|of|and|to|in|for|is|government|department)\b", re.I)


def analyse(text):
    """Return (language, reasons). Reasons non-empty means the page needs OCR."""
    t = text.strip()
    n = len(t)
    deva = len(DEVA.findall(t))
    latin = len(LATIN.findall(t))
    letters = deva + latin
    reasons = []

    if n < 30:
        reasons.append("empty_or_scanned")
    else:
        if t.count("\ufffd") / n > 0.02:
            reasons.append("replacement_chars")
        if letters and deva / letters < 0.05 and not ENGLISH.search(t):
            reasons.append("suspect_font")

    language = "mr" if deva > latin else "en"
    return language, reasons


def extract_gr(pdf_path):
    gr_id = pdf_path.stem
    records = []
    with fitz.open(pdf_path) as doc:
        for number, page in enumerate(doc, start=1):   # pages start at 1
            text = page.get_text("text").strip()
            language, reasons = analyse(text)
            records.append({
                "gr_id": gr_id,
                "page": number,
                "text": text,
                "source": "text",
                "language": language,
                "ocr_confidence": None,
                "needs_ocr": bool(reasons),
                "ocr_reason": ",".join(reasons),
            })
    return records


def main(force=False):
    rows = []
    for pdf_path in sorted(PDF_DIR.glob("*.pdf")):
        out = PAGES_DIR / f"{pdf_path.stem}.json"
        if out.exists() and not force:
            continue
        try:
            records = extract_gr(pdf_path)
            out.write_text(json.dumps(records, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            ocr_pages = sum(r["needs_ocr"] for r in records)
            rows.append([pdf_path.stem, len(records), ocr_pages, "ok"])
            print(f"{pdf_path.stem}: {len(records)} pages, {ocr_pages} need OCR")
        except Exception as e:
            rows.append([pdf_path.stem, 0, 0, f"failed: {e}"])
            print(f"{pdf_path.stem}: FAILED {e}")

    with open(REPORT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["gr_id", "pages", "ocr_pages", "status"])
        w.writerows(rows)

    total = sum(r[1] for r in rows)
    ocr = sum(r[2] for r in rows)
    print(f"\nPages: {total}, need OCR: {ocr} ({100 * ocr / max(total, 1):.1f}%)")


if __name__ == "__main__":
    main(force="--force" in sys.argv)