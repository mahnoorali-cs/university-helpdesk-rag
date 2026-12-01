import chromadb

from chunker import chunk_documents
from embedder import embed_texts
from loader import load_all_pdfs

DB_PATH = "data/chroma_db"
COLLECTION_NAME = "helpdesk"


def get_collection():
    """Open (or create) the persistent collection on disk."""
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},   # use cosine distance
    )


def index_chunks(chunks: list[dict]) -> int:
    """Embed chunks and store them. Safe to run repeatedly (upsert)."""
    collection = get_collection()
    vectors = embed_texts([c["text"] for c in chunks])
    collection.upsert(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        embeddings=vectors.tolist(),
        metadatas=[{"source": c["source"], "page": c["page"]} for c in chunks],
    )
    return collection.count()


def search(question: str, k: int = 3) -> list[dict]:
    """Return the k most similar chunks, each with a cosine similarity score."""
    collection = get_collection()
    result = collection.query(
        query_embeddings=embed_texts([question]).tolist(),
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    for doc, meta, dist in zip(result["documents"][0],
                               result["metadatas"][0],
                               result["distances"][0]):
        hits.append({
            "text": doc,
            "source": meta["source"],
            "page": meta["page"],
            "score": 1 - dist,      # cosine distance -> similarity
        })
    return hits


def delete_source(filename: str) -> None:
    """Remove all chunks of one file (we'll need this when users re-upload)."""
    get_collection().delete(where={"source": filename})


if __name__ == "__main__":
    pages = load_all_pdfs("data/pdfs")
    chunks = chunk_documents(pages)
    total = index_chunks(chunks)
    print(f"Indexed {len(chunks)} chunks. Collection now holds {total} items.")
