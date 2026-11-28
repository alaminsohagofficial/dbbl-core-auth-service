```python
"""
Pydantic Schemas for DBBL Statement, BRAC Bank Sync & NPSB Transaction Memo
Repository: alaminsohagofficial
"""
from pydantic import BaseModel, Field
from typing import List, Optional


class NpsbTransferRequest(BaseModel):
    """Schema for incoming NPSB transfer & statement sync request."""
    date: str = Field(default="28-NOV-26", description="Statement date in DD-MMM-YY")
    ref: str = Field(..., min_length=3, description="Transaction reference / Memo ID")
    receiver_name: str = Field(..., description="Receiver account title")
    receiver_bank: str = Field(default="BRAC BANK LTD.", description="Receiver bank name")
    receiver_branch: str = Field(default="CHUADANGA", description="Receiver branch")
    receiver_account: str = Field(..., description="Receiver account number")
    amount: float = Field(..., gt=0, description="Transfer amount in BDT")
    charge: float = Field(default=10.00, ge=0, description="NPSB transaction charge")


class StatementTxnOut(BaseModel):
    """Schema for a single DBBL statement entry."""
    date: str
    ref: str
    desc: str
    debit: float
    credit: float


class BracEntryOut(BaseModel):
    """Schema for a single BRAC Bank mini statement entry."""
    date: str
    particulars: str
    ref: str
    amount: float
    type: str


class SyncStateResponse(BaseModel):
    """Full synchronized response across DBBL Statement, BRAC Account & Memo."""
    success: bool = True
    message: str
    dbbl_closing_balance: float
    brac_account: str
    brac_balance: float
    transactions: List[StatementTxnOut]
    brac_entries: List[BracEntryOut]
```
