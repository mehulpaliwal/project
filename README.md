# StudyGPT 📚

An AI-powered study assistant. Upload any PDF and ask questions — the AI answers using only your documents (RAG-based).

## Tech Stack
| Layer | Tech |
|-------|------|
| **LLM** | Google Gemini (`gemini-3.5-flash-lite`) via `google-genai` |
| **Embeddings** | Google Gemini (`gemini-embedding-001`) via `google-genai` |
| **Vector Search** | Local NumPy cosine similarity (`vector_store.json`) |
| **PDF Parsing** | PyMuPDF |
| **Backend** | FastAPI + Uvicorn (Python) |
| **Frontend** | React + Vite |

---

## Project Structure
```text
├── .gitignore
├── README.md
├── start_backend.ps1
├── start_frontend.ps1
└── studygpt/
    ├── backend/
    │   ├── .env.example
    │   ├── main.py
    │   └── requirements.txt
    └── frontend/
        ├── index.html
        ├── package.json
        ├── vite.config.js
        ├── public/
        └── src/
```

---

## Setup

### 1. Install Dependencies

**Backend:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r studygpt\backend\requirements.txt
```

**Frontend:**
```powershell
cd studygpt\frontend
npm install
```

### 2. Configure Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey) → **Create API Key**.
2. Copy `studygpt/backend/.env.example` to `studygpt/backend/.env` and add your key:
```env
GEMINI_API_KEY=your_actual_key_here
HF_HUB_DISABLE_SYMLINKS_WARNING=1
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

## API Endpoints
| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/upload` | Upload and index a PDF |
| `GET` | `/documents` | List indexed documents |
| `DELETE` | `/documents/{id}` | Remove a document |
| `POST` | `/chat` | Ask a question |
| `GET` | `/health` | Health check |
