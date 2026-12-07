import csv
from pathlib import Path

from google.genai import errors

from src.extract import USAGE, extract

RAW = Path("data/raw")
OUT = Path("data/outputs")
USAGE_CSV = OUT / "usage.csv"


def log_usage(pdf_name: str) -> None:
    new_file = not USAGE_CSV.exists()
    with USAGE_CSV.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["document", "call", "seconds", "prompt_tokens",
                             "output_tokens", "thought_tokens"])
        for i, row in enumerate(USAGE, start=1):
            writer.writerow([pdf_name, i, row["seconds"], row["prompt_tokens"],
                             row["output_tokens"], row["thought_tokens"]])
    USAGE.clear()


def run_all() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for pdf in sorted(RAW.glob("*.pdf")):
        target = OUT / f"{pdf.stem}.json"
        error_file = OUT / f"{pdf.stem}.error.txt"
        if target.exists():
            print(f"SKIP  {pdf.name} (already done)")
            continue
        try:
            result = extract(pdf)
            target.write_text(result.model_dump_json(indent=2), encoding="utf-8")
            error_file.unlink(missing_ok=True)
            print(f"OK    {pdf.name}")
        except errors.ClientError as err:
            error_file.write_text(str(err), encoding="utf-8")
            print(f"FAIL  {pdf.name}: {err.code}")
            if err.code == 429:
                print("Quota exhausted, stopping the batch.")
                break
        except Exception as err:
            error_file.write_text(str(err), encoding="utf-8")
            print(f"FAIL  {pdf.name}: {type(err).__name__}")
        finally:
            log_usage(pdf.name)


if __name__ == "__main__":
    run_all()