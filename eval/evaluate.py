import json
from pathlib import Path

LABELS = Path("data/labels")
OUTPUTS = Path("data/outputs")

DOC_FIELDS = ["statement_number", "period_end_month", "overall_inflation_end_pct"]
DECISION_FIELDS = ["decision", "change_bps", "cbr_after_pct", "meeting_date"]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def same(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) < 0.001
    return a == b

def compare(label: dict, output: dict) -> list[tuple[str, bool]]:
    results = [(f, same(output.get(f), label[f])) for f in DOC_FIELDS]

    predicted_list = output.get("decisions", [])
    results.append(("decision_count", len(predicted_list) == len(label["decisions"])))

    predicted = {d["meeting_month"]: d for d in predicted_list}
    for expected in label["decisions"]:
        got = predicted.get(expected["meeting_month"])
        for field in DECISION_FIELDS:
            ok = got is not None and same(got.get(field), expected.get(field))
            results.append((f"decision.{field}", ok))
    return results


def main() -> None:
    totals: dict[str, tuple[int, int]] = {}
    no_output = []

    for label_path in sorted(LABELS.glob("*.json")):
        label = load(label_path)
        if label["statement_number"] is None:
            print(f"{label_path.stem}: not labeled yet, skipped")
            continue

        out_path = OUTPUTS / label_path.name
        if not out_path.exists():
            print(f"{label_path.stem}: NO OUTPUT, not scored")
            no_output.append(label_path.stem)
            continue

        wrong = []
        for field, ok in compare(label, load(out_path)):
            right, n = totals.get(field, (0, 0))
            totals[field] = (right + ok, n + 1)
            if not ok:
                wrong.append(field)
        print(f"{label_path.stem}: {'all correct' if not wrong else 'WRONG: ' + ', '.join(wrong)}")

    print()
    for field, (right, n) in sorted(totals.items()):
        print(f"{field:28} {right}/{n}  {right / n:.0%}")
    if totals:
        all_right = sum(r for r, _ in totals.values())
        all_n = sum(n for _, n in totals.values())
        print(f"{'OVERALL':28} {all_right}/{all_n}  {all_right / all_n:.0%}")
    if no_output:
        print(f"\n{len(no_output)} labeled document(s) had no output and were not scored.")


if __name__ == "__main__":
    main()