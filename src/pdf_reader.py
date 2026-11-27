from pathlib import Path
import pymupdf

def read_pages(pdf_path: str | Path) -> list[tuple[int, str]]:
    """Return [(pdf_page_number, text), ...] with page numbers starting at 1"""
    pages = []
    with pymupdf.open(pdf_path) as doc:
        for number, page in enumerate(doc, start=1):
            pages.append((number, page.get_text()))
    return pages


def format_for_llm(pages: list[tuple[int, str]], wanted: set[int] | None = None) -> str:
    """Join pages into one string with a marker be fore each page.

    If `wanted` is given, only those page numbers are included.
    """
    chunks = []
    for number, text in pages:
        if wanted is not None and number not in wanted:
            continue
        chunks.append(f"[PDF PAGE {number}]\n{text.strip()}")
    return "\n\n".join(chunks)

if __name__=="__main__":
        # quick manual check
    pdf = Path("data/raw/58th Monetary Policy Statement, June 2026.pdf")
    pages = read_pages(pdf)
    print(f"{len(pages)} pages")
    print(format_for_llm(pages, wanted={9})[:1500])