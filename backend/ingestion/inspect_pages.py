import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES_DIR = ROOT / "data" / "pages"

DEVA = re.compile(r"[\u0900-\u097F]")
LETTER = re.compile(r"[A-Za-z\u0900-\u097F]")
LATIN1 = re.compile(r"[\u00A0-\u00FF]")   # symbols typical of old-font garbage

rows = []
for f in sorted(PAGES_DIR.glob("*.json")):
    for p in json.loads(f.read_text(encoding="utf-8")):
        t = p["text"]
        letters = len(LETTER.findall(t)) or 1
        rows.append({
            "gr_id": p["gr_id"], "page": p["page"], "chars": len(t),
            "deva": len(DEVA.findall(t)) / letters,
            "latin1": len(LATIN1.findall(t)) / max(len(t), 1),
            "preview": t[:80].replace("\n", " "),
        })

print("Pages checked:", len(rows))
print("\nLowest Marathi ratio:")
for r in sorted(rows, key=lambda r: r["deva"])[:8]:
    print(f"{r['gr_id']} p{r['page']} deva={r['deva']:.2f} chars={r['chars']} | {r['preview']}")

print("\nMost old-font symbols:")
for r in sorted(rows, key=lambda r: -r["latin1"])[:8]:
    print(f"{r['gr_id']} p{r['page']} latin1={r['latin1']:.3f} | {r['preview']}")