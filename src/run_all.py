from pathlib import Path

from src.extract import extract

RAW = Path("data/raw")
OUT = Path("data/outputs")


def run_all() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for pdf in sorted(RAW.glob("*.pdf")):
        try:
            result = extract(pdf)
            (OUT / f"{pdf.stem}.json").write_text(
                result.model_dump_json(indent=2), encoding="utf-8"
            )
            print(f"OK    {pdf.name}")
        except Exception as err:  # keep going, since failures are what you want to study
            (OUT / f"{pdf.stem}.error.txt").write_text(str(err), encoding="utf-8")
            print(f"FAIL  {pdf.name}: {type(err).__name__}")


if __name__ == "__main__":
    run_all()