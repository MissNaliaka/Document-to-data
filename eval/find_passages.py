import re
import sys
from pathlib import Path

from src.pdf_reader import read_pages

KEYWORDS = ("CBR", "Central Bank Rate", "basis points", "overall inflation",
            "MPC meeting", "Monetary Policy Committee")


def main(name_part: str) -> None:
    pdf = next(Path("data/raw").glob(f"*{name_part}*.pdf"))
    for number, text in read_pages(pdf):
        if number > 14:
            break
        flat = re.sub(r"\s+", " ", text)
        for sentence in re.split(r"(?<=[.!?])\s+", flat):
            if any(k in sentence for k in KEYWORDS):
                print(f"[PDF p.{number}] {sentence}\n")

if __name__ == "__main__":
    main(sys.argv[1])