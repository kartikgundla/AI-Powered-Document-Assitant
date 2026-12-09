import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES_DIR = ROOT / "data" / "pages"

DEVA = re.compile(r"[\u0900-\u097F]")
BAD_START = re.compile(r"^[\u0900-\u0903\u093A-\u094F]")   # matra/sign at word start
STRIP = ".,;:()[]{}\"'“”‘’!?|-–—/\\"

rows = []
for f in sorted(PAGES_DIR.glob("*.json")):
    for p in json.loads(f.read_text(encoding="utf-8")):
        toks = [t.strip(STRIP) for t in p["text"].split()]
        deva = [t for t in toks if t and DEVA.search(t)]
        bad = [t for t in deva if BAD_START.match(t)]
        rows.append((p["gr_id"], p["page"], len(deva), len(bad),
                     len(bad) / max(len(deva), 1)))

by_year = defaultdict(list)
for r in rows:
    by_year[r[0][:4]].append(r)

print(f"{'year':6}{'pages':>6}{'avg bad %':>11}{'pages >3%':>11}")
for y in sorted(by_year):
    v = by_year[y]
    print(f"{y:6}{len(v):>6}{100 * sum(r[4] for r in v) / len(v):>11.1f}"
          f"{sum(r[4] > 0.03 for r in v):>11}")

print("\nWorst 12 pages:")
for r in sorted(rows, key=lambda r: -r[4])[:12]:
    print(f"{r[0]} p{r[1]}  bad={r[3]}/{r[2]}  ({100 * r[4]:.1f}%)")

flagged = sum(r[4] > 0.03 for r in rows)
print(f"\nPages flagged (>3% bad-start words): {flagged} of {len(rows)}")