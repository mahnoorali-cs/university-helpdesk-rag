import re
from collections import Counter
from pathlib import Path

from pypdf import PdfReader


def clean_text(text: str) -> str:
    """Light cleanup: bullets, spacing and blank lines. Keeps paragraph breaks."""
    text = text.replace("\r", "\n")
    # Bullet glyphs (private-use symbols and common bullet characters) -> "-"
    text = re.sub(r"[\uf000-\uf8ff\u2022\u25cf\u25aa]", "-", text)
    text = re.sub(r"[ \t]+", " ", text)      # collapse repeated spaces/tabs
    text = re.sub(r"\n{3,}", "\n\n", text)   # at most one blank line in a row
    return text.strip()


def remove_repeated_lines(pages: list[dict]) -> list[dict]:
    """Remove lines that appear on every page of a file (headers/footers)."""
    if len(pages) < 2:
        return pages

    counts = Counter()
    for p in pages:
        unique_lines = {line.strip() for line in p["text"].split("\n") if line.strip()}
        counts.update(unique_lines)

    repeated = {line for line, c in counts.items() if c == len(pages)}

    for p in pages:
        kept = [line for line in p["text"].split("\n") if line.strip() not in repeated]
        p["text"] = "\n".join(kept).strip()
    return pages


def load_pdf(path) -> list[dict]:
    """Read one PDF and return a list of pages: {source, page, text}."""
    reader = PdfReader(path)
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        pages.append({
            "source": Path(path).name,
            "page": page_number,
            "text": clean_text(raw),
        })
    return remove_repeated_lines(pages)


def load_all_pdfs(folder) -> list[dict]:
    """Load every PDF in a folder."""
    all_pages = []
    for pdf_path in sorted(Path(folder).glob("*.pdf")):
        all_pages.extend(load_pdf(pdf_path))
    return all_pages


if __name__ == "__main__":
    pages = load_all_pdfs("data/pdfs")

    files = sorted({p["source"] for p in pages})
    for name in files:
        file_pages = [p for p in pages if p["source"] == name]
        total_chars = sum(len(p["text"]) for p in file_pages)
        empty = sum(1 for p in file_pages if len(p["text"]) < 50)
        print(f"{name}: {len(file_pages)} pages, {total_chars} characters, "
              f"{empty} nearly empty pages")

    sample = next(p for p in pages if len(p["text"]) > 200)
    print(f"\n--- Preview: {sample['source']}, page {sample['page']} ---")
    print(sample["text"][:700])