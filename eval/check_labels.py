import json
from pathlib import Path

REQUIRED = ["meeting_month", "decision", "change_bps", "cbr_after_pct"]

docs = []
for path in sorted(Path("data/labels").glob("*.json")):
    try:
        label = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        print(f"BROKEN JSON  {path.name}: {err}")
        continue
    if label["statement_number"] is None:
        continue  # not started
    docs.append((label["statement_number"], path.stem, label))
docs.sort(key=lambda item: item[0])

prev_rate = None
prev_number = None
for number, name, label in docs:
    if prev_number is not None and number != prev_number + 1:
        prev_rate = None  # gap in the labeled series, so don't compare across it
    prev_number = number

    for field in ("period_end_month", "overall_inflation_end_pct"):
        if label[field] is None:
            print(f"INCOMPLETE   {name}: {field} is null")

    for d in label["decisions"]:
        missing = [f for f in REQUIRED if d.get(f) is None]
        if missing:
            print(f"INCOMPLETE   {name}: decision {d.get('meeting_month')} has null {', '.join(missing)}")
            prev_rate = None
            continue
        if d.get("meeting_date") and not d["meeting_date"].startswith(d["meeting_month"]):
            print(f"CHECK        {name}: date {d['meeting_date']} does not match month {d['meeting_month']}")
        if prev_rate is not None:
            expected = round(prev_rate + d["change_bps"] / 100, 2)
            if abs(expected - d["cbr_after_pct"]) > 0.001:
                print(f"CHECK        {name} {d['meeting_month']}: rate {d['cbr_after_pct']}, "
                      f"but {prev_rate} + {d['change_bps']} bps = {expected}")
        prev_rate = d["cbr_after_pct"]

print("done")