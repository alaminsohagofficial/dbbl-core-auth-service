```python
"""
FastAPI Backend Entrypoint for Statement, Memo & BRAC Account Synchronization
Repository: alaminsohagofficial (Deployable on Render via render.yaml)
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os

from schemas import NpsbTransferRequest, UtilityPaymentRequest, SyncStateResponse
from services import get_full_sync_state, record_npsb_transfer, record_utility_payment

app = FastAPI(
    title="DBBL & BRAC Real-Time Statement Sync API",
    version="1.0.0",
)

# Enable CORS so HTML previews or mobile clients can sync seamlessly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    """Health check endpoint for Render deployment."""
    return {"status": "ok", "service": "statement-sync-api"}


@app.get("/")
def serve_statement_ui():
    """Serve the integrated HTML Statement & Memo UI if present."""
    html_path = "dbbl_statement_and_memo.html"
    if os.path.exists(html_path):
        return FileResponse(html_path)
    return {"message": "API running. Place dbbl_statement_and_memo.html in root to view UI."}


@app.get("/api/v1/sync/state", response_model=SyncStateResponse)
def read_sync_state():
    """Fetch current synchronized DBBL Statement and BRAC Account state."""
    return get_full_sync_state()


@app.post("/api/v1/sync/transfer", response_model=SyncStateResponse)
def create_synced_transfer(payload: NpsbTransferRequest):
    """Record a new NPSB transfer and synchronize DBBL + BRAC balances."""
    try:
        return record_npsb_transfer(payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/v1/sync/utility", response_model=SyncStateResponse)
def create_utility_payment(payload: UtilityPaymentRequest):
    """Record Mobile Recharge, Electricity Bill, or Other Facilities."""
    try:
        return record_utility_payment(payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
```
