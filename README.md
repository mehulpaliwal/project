# StudyGPT 📚

An AI-powered study assistant. Upload any PDF and ask questions — the AI answers using only your documents (RAG-based).

## Tech Stack
| Layer | Tech |
|-------|------|
| **LLM** | Google Gemini 1.5 Flash |
| **Embeddings** | `sentence-transformers` (all-MiniLM-L6-v2) |
| **Vector DB** | ChromaDB (local, persistent) |
| **Backend** | FastAPI + Python |
| **Frontend** | React + Vite |

---

## Setup

### 1. Get a Gemini API Key
Go to [Google AI Studio](https://aistudio.google.com/app/apikey) → **Create API Key**.

### 2. Add the key to `.env`
Edit `studygpt/backend/.env`:
```
GEMINI_API_KEY=your_actual_key_here
```

### 3. Run the Backend
Open a PowerShell terminal in the project root:
```powershell
.\start_backend.ps1
```
> API will be available at http://localhost:8000

### 4. Run the Frontend
Open **another** PowerShell terminal in the project root:
```powershell
.\start_frontend.ps1
```
> UI will be available at http://localhost:5173

---

## Usage
1. **Upload a PDF** using the sidebar button
2. Click the document to focus on it (or leave unselected to search all docs)
3. **Type your question** and hit Send
4. StudyGPT answers using only your document content

## API Endpoints
| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/upload` | Upload a PDF |
| `GET` | `/documents` | List indexed documents |
| `DELETE` | `/documents/{id}` | Remove a document |
| `POST` | `/chat` | Ask a question |
| `GET` | `/health` | Health check |
