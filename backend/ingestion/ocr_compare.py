import csv
import io
import os
import re
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "data" / "pdfs"
OUT = ROOT / "data" / "ocr_compare.csv"
DPI = 200
CHARS = 1500          # compare the first 1500 characters of each page

if os.getenv("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_CMD")


def norm(text):
    return re.sub(r"\s+", "", text)[:CHARS]


def ocr_page(page):
    pix = page.get_pixmap(dpi=DPI)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(img, lang="mar+eng")


def main(all_pages=False):
    rows = []
    for pdf in sorted(PDF_DIR.glob("*.pdf")):
        with pymupdf.open(pdf) as doc:
            pages = range(len(doc)) if all_pages else range(min(2, len(doc)))
            for i in pages:
                layer = doc[i].get_text("text")
                ocr = ocr_page(doc[i])
                a, b = norm(layer), norm(ocr)
                ratio = SequenceMatcher(None, a, b).ratio() if a and b else 0.0
                rows.append([pdf.stem, i + 1, len(layer), len(ocr), round(ratio, 3)])
                print(f"{pdf.stem} p{i + 1}: similarity {ratio:.2f}", flush=True)

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["gr_id", "page", "layer_chars", "ocr_chars", "similarity"])
        w.writerows(rows)

    by_year = defaultdict(list)
    for r in rows:
        by_year[r[0][:4]].append(r[4])
    print("\nAverage similarity by year:")
    for year in sorted(by_year):
        v = by_year[year]
        print(f"{year}: {sum(v) / len(v):.2f}  ({len(v)} pages)")


if __name__ == "__main__":
    main(all_pages="--all" in sys.argv)