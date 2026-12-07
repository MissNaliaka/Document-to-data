import csv
from pathlib import Path

with Path("data/outputs/usage.csv").open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

docs = {r["document"] for r in rows}


def total(col: str) -> float:
    return sum(float(r[col] or 0) for r in rows)


print(f"documents: {len(docs)}   model calls: {len(rows)}")
print(f"avg calls per document:         {len(rows) / len(docs):.2f}")
print(f"avg seconds per document:       {total('seconds') / len(docs):.1f}")
print(f"avg prompt tokens per document: {total('prompt_tokens') / len(docs):,.0f}")
print(f"avg output tokens per document: {total('output_tokens') / len(docs):,.0f}")
print(f"avg thought tokens per document:{total('thought_tokens') / len(docs):,.0f}")