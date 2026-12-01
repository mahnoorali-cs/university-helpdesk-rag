import re

from loader import load_all_pdfs


def reflow(text: str) -> list[str]:
    """Rejoin lines broken mid-sentence. A new block starts at a bullet or numbered heading."""
    blocks = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        starts_new = line.startswith("-") or re.match(r"^\d+(\.\d+)*\.?\s", line)
        if starts_new or not blocks:
            blocks.append(line)
        else:
            blocks[-1] += " " + line
    return blocks


def split_long(block: str, chunk_size: int) -> list[str]:
    """If a single block is longer than chunk_size, split it on word boundaries."""
    if len(block) <= chunk_size:
        return [block]
    pieces, current = [], ""
    for word in block.split():
        if current and len(current) + 1 + len(word) > chunk_size:
            pieces.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        pieces.append(current)
    return pieces


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """Pack blocks into chunks of up to chunk_size characters, with overlap."""
    chunks, current = [], []
    for block in reflow(text):
        for piece in split_long(block, chunk_size):
            if current and len("\n".join(current + [piece])) > chunk_size:
                chunks.append("\n".join(current))
                # carry the last few blocks into the next chunk as overlap
                carry, total = [], 0
                for b in reversed(current):
                    if total + len(b) > overlap:
                        break
                    carry.insert(0, b)
                    total += len(b)
                current = carry
            current.append(piece)
    if current:
        chunks.append("\n".join(current))
    return chunks


def chunk_documents(pages: list[dict], chunk_size: int = 800, overlap: int = 150) -> list[dict]:
    """Turn loaded pages into chunks that remember where they came from."""
    all_chunks = []
    for page in pages:
        for i, text in enumerate(chunk_text(page["text"], chunk_size, overlap)):
            all_chunks.append({
                "id": f"{page['source']}::p{page['page']}::c{i}",
                "source": page["source"],
                "page": page["page"],
                "text": text,
            })
    return all_chunks


if __name__ == "__main__":
    pages = load_all_pdfs("data/pdfs")
    chunks = chunk_documents(pages)

    lengths = [len(c["text"]) for c in chunks]
    print(f"Total chunks: {len(chunks)}")
    print(f"Length (characters): min {min(lengths)}, "
          f"avg {sum(lengths) // len(lengths)}, max {max(lengths)}")

    for c in chunks[:3]:
        print(f"\n--- {c['id']} ({len(c['text'])} chars) ---")
        print(c["text"])
