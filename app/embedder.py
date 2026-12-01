import numpy as np
from sentence_transformers import SentenceTransformer

from chunker import chunk_documents
from loader import load_all_pdfs

MODEL_NAME = "all-MiniLM-L6-v2"
_model = None


def get_model() -> SentenceTransformer:
    """Load the model once and reuse it."""
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: list[str]) -> np.ndarray:
    """Turn a list of texts into a matrix of normalized vectors (one row per text)."""
    return get_model().encode(texts, normalize_embeddings=True, show_progress_bar=False)


if __name__ == "__main__":
    pages = load_all_pdfs("data/pdfs")
    chunks = chunk_documents(pages)
    chunk_vectors = embed_texts([c["text"] for c in chunks])

    print("Matrix shape (chunks, dimensions):", chunk_vectors.shape)
    print("First 5 numbers of chunk 0:", np.round(chunk_vectors[0][:5], 3))
    print("Length of that vector:", round(float(np.linalg.norm(chunk_vectors[0])), 3))

    questions = [
        "What is the attendance requirement?",
        "How can I pause my studies for a term?",
        "What is the recipe for biryani?",
    ]

    for q in questions:
        q_vec = embed_texts([q])[0]
        scores = chunk_vectors @ q_vec          # cosine similarity with every chunk
        top = np.argsort(scores)[::-1][:3]      # indexes of the 3 highest scores

        print(f"\nQUESTION: {q}")
        for rank, idx in enumerate(top, start=1):
            c = chunks[idx]
            preview = c["text"][:90].replace("\n", " ")
            print(f"  {rank}. score {scores[idx]:.3f} | {c['source']} p{c['page']} | {preview}...")