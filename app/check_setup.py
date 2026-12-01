from sentence_transformers import SentenceTransformer
import chromadb

# 1. Load the embedding model (downloads ~90 MB the first time)
model = SentenceTransformer("all-MiniLM-L6-v2")

docs = [
    "Students must maintain at least 75 percent attendance.",
    "A semester freeze request must be submitted to the registrar.",
    "Admission requires transcripts and a copy of the national ID.",
]
embeddings = model.encode(docs).tolist()
print("Embedding length:", len(embeddings[0]))

# 2. Store them in an in-memory ChromaDB collection
client = chromadb.Client()
collection = client.create_collection("test")
collection.add(
    ids=["1", "2", "3"],
    documents=docs,
    embeddings=embeddings,
)

# 3. Ask a question and search by meaning
question = "How do I pause my studies for a term?"
result = collection.query(
    query_embeddings=model.encode([question]).tolist(),
    n_results=1,
)
print("Question:", question)
print("Best match:", result["documents"][0][0])