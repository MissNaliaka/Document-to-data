import json
from pathlib import Path

RAW = Path("data/raw")
LABELS = Path("data/labels")

TEMPLATE = {
    "statement_number": None,
    "period_end_month": None,
    "decisions": [
        {"meeting_month": None, "meeting_date": None, "decision": None,
         "change_bps": None, "cbr_after_pct": None}
    ],
    "overall_inflation_end_pct": None,
    "_notes": "",
}

LABELS.mkdir(parents=True, exist_ok=True)
for pdf in sorted(RAW.glob("*.pdf")):
    target = LABELS / f"{pdf.stem}.json"
    if target.exists():
        print(f"SKIP {target.name}")
        continue
    target.write_text(json.dumps(TEMPLATE, indent=2), encoding="utf-8")
    print(f"MADE {target.name}")