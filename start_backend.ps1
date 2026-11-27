# ── Start Backend (PowerShell) ──────────────────────────────────────────────
# Run this from the project root:
#   .\start_backend.ps1

Set-Location "$PSScriptRoot"
.\.venv\Scripts\Activate.ps1
Set-Location "studygpt\backend"
uvicorn main:app --reload --host 0.0.0.0 --port 8000
