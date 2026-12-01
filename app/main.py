import re
import uuid
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from chat import chat_turn
from chunker import chunk_documents
from embedder import get_model
from loader import load_pdf
from store import delete_source, get_collection, index_chunks

PDF_DIR = Path("data/pdfs")
MAX_UPLOAD_BYTES = 20 * 1024 * 1024        # 20 MB
MAX_STORED_MESSAGES = 20                   # per session

SESSIONS: dict[str, list[dict]] = {}       # session_id -> conversation history


@asynccontextmanager
async def lifespan(app: FastAPI):
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    get_model()                            # load the embedding model once at startup
    yield


app = FastAPI(title="University Helpdesk RAG", lifespan=lifespan)


# ---------- request / response shapes ----------

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    session_id: str | None = None


class SourceOut(BaseModel):
    n: int
    source: str
    page: int
    score: float


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    standalone_question: str
    reason: str                            # answered / low_score / llm_not_found
    best_score: float
    sources: list[SourceOut]


# ---------- helpers ----------

def safe_pdf_name(raw_name: str | None) -> str:
    name = Path(raw_name or "").name                       # drop any folder parts
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip()
    if not name.lower().endswith(".pdf") or len(name) < 5:
        raise HTTPException(400, "Please upload a file with a .pdf name.")
    return name


def list_sources() -> dict[str, int]:
    data = get_collection().get(include=["metadatas"])
    return dict(Counter(m["source"] for m in data["metadatas"]))


# ---------- endpoints ----------

@app.get("/health")
def health():
    return {"status": "ok", "chunks_indexed": get_collection().count()}


@app.get("/documents")
def documents():
    sources = list_sources()
    return {"documents": [{"filename": f, "chunks": n} for f, n in sorted(sources.items())]}


@app.post("/upload")
def upload(file: UploadFile = File(...)):
    name = safe_pdf_name(file.filename)

    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is too large (limit is 20 MB).")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "That file does not look like a real PDF.")

    path = PDF_DIR / name
    path.write_bytes(data)

    try:
        pages = load_pdf(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise HTTPException(422, "Could not read this PDF. It may be damaged or password-protected.")

    if sum(len(p["text"]) for p in pages) < 50:
        path.unlink(missing_ok=True)
        raise HTTPException(422, "No readable text found. It may be a scanned PDF (images only).")

    chunks = chunk_documents(pages)
    delete_source(name)                    # remove old chunks if this name was uploaded before
    total = index_chunks(chunks)
    return {"filename": name, "pages": len(pages), "chunks": len(chunks),
            "total_chunks_in_db": total}


@app.delete("/documents/{filename}")
def delete_document(filename: str):
    if filename not in list_sources():
        raise HTTPException(404, "No such document is indexed.")
    delete_source(filename)
    (PDF_DIR / Path(filename).name).unlink(missing_ok=True)
    return {"deleted": filename}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    history = SESSIONS.setdefault(session_id, [])

    try:
        result, standalone = chat_turn(history, req.question)
    except Exception as e:
        print("Chat error:", repr(e))      # details stay in the server log
        raise HTTPException(502, "The answer service is temporarily unavailable. Please try again.")

    del history[:-MAX_STORED_MESSAGES]     # keep only the most recent messages
    return ChatResponse(
        session_id=session_id,
        answer=result["answer"],
        standalone_question=standalone,
        reason=result["reason"],
        best_score=result["best_score"],
        sources=[SourceOut(**s) for s in result["sources"]],
    )


@app.delete("/sessions/{session_id}")
def clear_session(session_id: str):
    SESSIONS.pop(session_id, None)
    return {"cleared": session_id}