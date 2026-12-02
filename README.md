# university-helpdesk-rag
# University Helpdesk RAG Chatbot

A chatbot that answers student questions **only from uploaded university PDFs**, cites the file and page it used, and says so when the answer isn't in the documents.

<img width="948" height="434" alt="image" src="https://github.com/user-attachments/assets/f7b9235d-89f9-4aa9-834c-e0dc48439193" />


## Features
- PDF upload, text extraction and chunking
- Semantic search with Sentence Transformers + ChromaDB
- Answers from a free hosted LLM (Groq), grounded in the retrieved text
- Source citations (file + page)
- Conversation history with follow-up question rewriting
- Fallback when the answer isn't in the documents
- Retrieval evaluation script (Hit@k, MRR)

## Tech stack
Python, FastAPI, Streamlit, Sentence Transformers (`all-MiniLM-L6-v2`), ChromaDB, Groq API

## How it works
PDF → text → chunks → embeddings → ChromaDB.
Question → rewrite (if follow-up) → top 4 chunks → LLM answers only from them → answer + sources.

## Quick start
```
git clone <your-repo-url>
cd helpdesk-rag
python -m venv venv
venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

Create a `.env` file (get a free key at console.groq.com):
```
LLM_API_KEY=****************
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-120b
```
Run `python app/list_models.py` to pick a valid chat model ID.

Add PDFs to `data/pdfs/`, then:
```
python app/store.py
uvicorn main:app --app-dir app        # terminal 1: backend
streamlit run app/ui.py               # terminal 2: frontend
```
Open http://localhost:8501

## Results
On 28 test questions: Hit@1 79%, Hit@3 86%, MRR 0.82.

## Limitations
- English only, text PDFs only 
- Citations are written by the LLM, so spot-check them

