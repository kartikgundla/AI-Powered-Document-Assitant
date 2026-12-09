import io
import os
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "data" / "pdfs"
OUT_DIR = ROOT / "data" / "compare"
OUT_DIR.mkdir(parents=True, exist_ok=True)

YEARS = ["2018", "2020", "2023", "2025", "2026"]
DPI = 300
STRIP = ".,;:()[]{}\"'“”‘’!?|-–—/\\"

if os.getenv("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_CMD")


def words(text):
    out = [w.strip(STRIP) for w in text.split()]
    return [w for w in out if w]


def overlap(a, b):
    A, B = set(a), set(b)
    return len(A & B) / max(len(A), len(B)) if A and B else 0.0


def ocr_page(page):
    pix = page.get_pixmap(dpi=DPI)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(img, lang="mar+eng")


def main():
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    chosen = []
    for year in YEARS:
        match = [p for p in pdfs if p.stem.startswith(year)]
        if match:
            chosen.append(match[0])

    print(f"{'GR':20} {'page':4} {'word overlap':>12} {'char sim':>9}")
    for pdf in chosen:
        with pymupdf.open(pdf) as doc:
            for i in range(min(2, len(doc))):
                layer = doc[i].get_text("text")
                ocr = ocr_page(doc[i])
                wo = overlap(words(layer), words(ocr))
                cs = fuzz.ratio("".join(layer.split()), "".join(ocr.split())) / 100
                tag = f"{pdf.stem}_p{i + 1}"
                (OUT_DIR / f"{tag}_layer.txt").write_text(layer, encoding="utf-8")
                (OUT_DIR / f"{tag}_ocr.txt").write_text(ocr, encoding="utf-8")
                print(f"{pdf.stem:20} {i + 1:<4} {wo:>12.2f} {cs:>9.2f}", flush=True)
    print("\nText files saved in", OUT_DIR)


if __name__ == "__main__":
    main()