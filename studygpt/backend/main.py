import json
import math
import os
import shutil
import uuid
from pathlib import Path

import pymupdf as fitz  # PyMuPDF
from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google import genai as google_genai
from google.genai import types
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

IS_VERCEL = bool(os.getenv("VERCEL"))


# ─── Config ───────────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMS = 768
LLM_MODEL = "gemini-3.5-flash-lite"

DATA_DIR = Path("/tmp/studygpt") if IS_VERCEL else BASE_DIR
UPLOAD_DIR = DATA_DIR / "uploads"
VECTOR_STORE_PATH = DATA_DIR / "vector_store.json"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ─── Pure-Python persistent vector store ─────────────────────────────────────
# Format: { "chunks": [ { "id", "file_id", "filename", "page", "text", "embedding": [...] } ] }


def load_store() -> list[dict]:
    if VECTOR_STORE_PATH.exists():
        with open(VECTOR_STORE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("chunks", [])
    return []


def save_store(chunks: list[dict]):
    with open(VECTOR_STORE_PATH, "w", encoding="utf-8") as f:
        json.dump({"chunks": chunks}, f)


vector_index: list[dict] = load_store()

# ─── FastAPI app ──────────────────────────────────────────────────────────────
app = FastAPI(title="StudyGPT API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Helpers ──────────────────────────────────────────────────────────────────
def is_gemini_configured() -> bool:
    return bool(GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here")


def get_genai_client() -> google_genai.Client:
    if not is_gemini_configured():
        raise HTTPException(
            status_code=503,
            detail="Gemini API key not configured. Set GEMINI_API_KEY in environment variables.",
        )
    return google_genai.Client(api_key=GEMINI_API_KEY)


def extract_text_from_pdf(pdf_path: Path) -> list[dict]:
    pages = []
    with fitz.open(str(pdf_path)) as doc:
        for i, page in enumerate(doc):
            text = page.get_text().strip()
            if text:
                pages.append({"page": i + 1, "text": text})
    return pages


def chunk_text(text: str, chunk_size: int = 400, overlap: int = 60) -> list[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start += chunk_size - overlap
    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    client = get_genai_client()
    all_embeddings: list[list[float]] = []
    batch_size = 50
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        res = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMS),
        )
        all_embeddings.extend(list(item.values) for item in res.embeddings)
    return all_embeddings


def embed_document(file_id: str, filename: str, pages: list[dict]):
    global vector_index
    new_chunks = []
    all_texts = []
    metas = []

    for page in pages:
        for j, chunk in enumerate(chunk_text(page["text"])):
            all_texts.append(chunk)
            metas.append({
                "id": f"{file_id}_p{page['page']}_c{j}",
                "file_id": file_id,
                "filename": filename,
                "page": page["page"],
                "text": chunk,
            })

    if not all_texts:
        return

    embeddings = embed_texts(all_texts)
    for meta, emb in zip(metas, embeddings):
        meta["embedding"] = emb
        new_chunks.append(meta)

    vector_index.extend(new_chunks)
    save_store(vector_index)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b + 1e-9)


def retrieve_context(query: str, file_id: str | None = None, top_k: int = 5) -> str:
    if not vector_index:
        return ""

    pool = [c for c in vector_index if c["file_id"] == file_id] if file_id else vector_index
    pool = [c for c in pool if len(c.get("embedding", [])) == EMBEDDING_DIMS]
    if not pool:
        return ""

    q_emb = embed_texts([query])[0]
    scored = [(cosine_similarity(q_emb, c["embedding"]), c) for c in pool]
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:top_k]

    parts = []
    for _, chunk in top:
        parts.append(f"[{chunk['filename']} — Page {chunk['page']}]\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


def ask_gemini(context: str, question: str) -> str:
    client = get_genai_client()
    prompt = (
        "You are StudyGPT, an intelligent study assistant. "
        "Use ONLY the context below to answer the question accurately and concisely. "
        "If the answer is not found in the context, say so clearly.\n\n"
        f"=== CONTEXT ===\n{context}\n\n"
        f"=== QUESTION ===\n{question}\n\n"
        "=== ANSWER ==="
    )
    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
    )
    return (response.text or "").strip() or "No response generated."


# ─── Routes ───────────────────────────────────────────────────────────────────
api_router = APIRouter(prefix="/api")


@app.get("/")
@api_router.get("/")
async def root():
    return {"message": "StudyGPT API is running 🚀"}


@api_router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_id = str(uuid.uuid4())
    save_path = UPLOAD_DIR / f"{file_id}.pdf"

    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    pages = extract_text_from_pdf(save_path)
    if not pages:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="Could not extract text from PDF.")

    try:
        embed_document(file_id, file.filename, pages)
    except HTTPException:
        save_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=502, detail=f"Embedding error: {exc}") from exc

    return {
        "file_id": file_id,
        "filename": file.filename,
        "pages_indexed": len(pages),
        "message": f"✅ '{file.filename}' uploaded and indexed successfully.",
    }


@api_router.get("/documents")
async def list_documents():
    seen = {}
    for chunk in vector_index:
        fid = chunk.get("file_id")
        if fid and fid not in seen:
            seen[fid] = {"file_id": fid, "filename": chunk.get("filename", "Unknown")}
    return {"documents": list(seen.values())}


@api_router.delete("/documents/{file_id}")
async def delete_document(file_id: str):
    global vector_index
    before = len(vector_index)
    vector_index = [c for c in vector_index if c["file_id"] != file_id]
    if len(vector_index) == before:
        raise HTTPException(status_code=404, detail="Document not found.")
    save_store(vector_index)

    pdf_path = UPLOAD_DIR / f"{file_id}.pdf"
    pdf_path.unlink(missing_ok=True)

    return {"message": f"Document {file_id} deleted successfully."}


class ChatRequest(BaseModel):
    question: str
    file_id: str | None = None


@api_router.post("/chat")
async def chat(req: ChatRequest):
    if not is_gemini_configured():
        raise HTTPException(
            status_code=503,
            detail="Gemini API key not configured. Set GEMINI_API_KEY in .env",
        )

    try:
        context = retrieve_context(req.question, file_id=req.file_id)
        if not context:
            return {
                "answer": "I couldn't find relevant content in the uploaded documents. Please upload a PDF first.",
                "context_used": False,
            }
        answer = ask_gemini(context, req.question)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Gemini API error: {exc}") from exc

    return {"answer": answer, "context_used": True}


@app.get("/health")
@api_router.get("/health")
async def health():
    return {
        "status": "ok",
        "gemini_configured": is_gemini_configured(),
        "documents_indexed": len(set(c["file_id"] for c in vector_index)),
        "total_chunks": len(vector_index),
    }


app.include_router(api_router)
