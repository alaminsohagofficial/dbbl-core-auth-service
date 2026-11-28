```python
"""
Business Logic for Real-Time Synchronization between DBBL Statement & BRAC Account
Repository: alaminsohagofficial
"""
from typing import Dict, Any
from schemas import NpsbTransferRequest, UtilityPaymentRequest

# In-memory synchronized ledger initialized for 28-NOV-26
LEDGER_STATE: Dict[str, Any] = {
    "transactions": [
        {
            "date": "27-OCT-26",
            "ref": "100NXN1263008637",
            "desc": "OPENING / PRIOR BALANCE REFERENCE",
            "debit": 0.0,
            "credit": 42587.38,
        },
        {
            "date": "17-NOV-26",
            "ref": "531833040",
            "desc": "CASH DEPOSIT AT DESH PHARMACY (B51009)",
            "debit": 0.0,
            "credit": 350000.00,
        },
        {
            "date": "23-NOV-26",
            "ref": "100NXN1263270912",
            "desc": "NPSB FT TO 2071024810001 (BRAC BANK LTD.)",
            "debit": 300000.00,
            "credit": 0.0,
        },
        {
            "date": "23-NOV-26",
            "ref": "100NXN1263270912",
            "desc": "NPSB FT CHARGE",
            "debit": 10.00,
            "credit": 0.0,
        },
        {
            "date": "25-NOV-26",
            "ref": "100NXN1263290500",
            "desc": "NPSB FT TO 2071024810001 (BRAC BANK LTD.)",
            "debit": 50000.00,
            "credit": 0.0,
        },
        {
            "date": "25-NOV-26",
            "ref": "100NXN1263290500",
            "desc": "NPSB FT CHARGE",
            "debit": 10.00,
            "credit": 0.0,
        },
        {
            "date": "28-NOV-26",
            "ref": "LID0228202601",
            "desc": "NPSB FT TO 2071024810001 (BRAC BANK LTD.) - DEFICIT CLEARANCE",
            "debit": 46426.06,
            "credit": 0.0,
        },
        {
            "date": "28-NOV-26",
            "ref": "LID0228202601",
            "desc": "NPSB FT CHARGE",
            "debit": 10.00,
            "credit": 0.0,
        },
    ],
    "brac_account": "2071024810001",
    "brac_balance": 0.00,
    "brac_entries": [
        {
            "date": "28-NOV-26",
            "particulars": "CRTR/DUTCH-BANGLA BANK NPSB (DEFICIT CLEARANCE)",
            "ref": "LID0228202601",
            "amount": 46426.06,
            "type": "credit",
        },
        {
            "date": "27-NOV-26",
            "particulars": "CRTR/DUTCH-BANGLA BANK LTD. DHAK/",
            "ref": "INIT-27NOV-1",
            "amount": 10.00,
            "type": "credit",
        },
        {
            "date": "25-NOV-26",
            "particulars": "Loan Recovery For -6071024810001",
            "ref": "INIT-25NOV-2",
            "amount": -2051.59,
            "type": "debit",
        },
        {
            "date": "23-NOV-26",
            "particulars": "CRTR/DUTCH-BANGLA BANK LTD. DHAK/",
            "ref": "INIT-23NOV-3",
            "amount": 100.00,
            "type": "credit",
        },
    ],
}


def compute_dbbl_closing() -> float:
    """Calculate current DBBL closing balance from ledger entries."""
    running = 0.0
    for tx in LEDGER_STATE["transactions"]:
        running = round(running + float(tx["credit"]) - float(tx["debit"]), 2)
    return running


def get_full_sync_state(message: str = "Synchronized state loaded.") -> Dict[str, Any]:
    """Return complete synchronized state for frontend rendering."""
    return {
        "success": True,
        "message": message,
        "dbbl_closing_balance": compute_dbbl_closing(),
        "brac_account": LEDGER_STATE["brac_account"],
        "brac_balance": LEDGER_STATE["brac_balance"],
        "transactions": LEDGER_STATE["transactions"],
        "brac_entries": LEDGER_STATE["brac_entries"],
    }


def record_npsb_transfer(payload: NpsbTransferRequest) -> Dict[str, Any]:
    """Append DBBL debit + charge and credit BRAC account in one atomic step."""
    LEDGER_STATE["transactions"].append(
        {
            "date": payload.date,
            "ref": payload.ref,
            "desc": f"NPSB FT TO {payload.receiver_account} ({payload.receiver_bank})",
            "debit": round(payload.amount, 2),
            "credit": 0.0,
        }
    )

    if payload.charge > 0:
        LEDGER_STATE["transactions"].append(
            {
                "date": payload.date,
                "ref": payload.ref,
                "desc": "NPSB FT CHARGE",
                "debit": round(payload.charge, 2),
                "credit": 0.0,
            }
        )

    LEDGER_STATE["brac_balance"] = round(
        float(LEDGER_STATE["brac_balance"]) + float(payload.amount), 2
    )
    LEDGER_STATE["brac_entries"].insert(
        0,
        {
            "date": payload.date,
            "particulars": f"CRTR/DUTCH-BANGLA BANK NPSB ({payload.receiver_name})",
            "ref": payload.ref,
            "amount": round(payload.amount, 2),
            "type": "credit",
        },
    )

    return get_full_sync_state(
        message=f"Synced transfer {payload.ref} (+{payload.amount:,.2f} BDT) across DBBL & BRAC."
    )


def record_utility_payment(payload: UtilityPaymentRequest) -> Dict[str, Any]:
    """Record Mobile Recharge, Electricity Bill, or Other Facilities in DBBL ledger."""
    service_labels = {
        "MOBILE_RECHARGE": "MOBILE RECHARGE",
        "ELECTRICITY_BILL": "ELECTRICITY BILL",
        "MFS_WALLET": "WALLET TRANSFER",
        "OTHER_FACILITY": "UTILITY / FACILITY",
    }
    label = service_labels.get(payload.service_type, payload.service_type)

    LEDGER_STATE["transactions"].append(
        {
            "date": payload.date,
            "ref": payload.ref,
            "desc": f"{label} - {payload.provider_name} ({payload.consumer_number})",
            "debit": round(payload.amount, 2),
            "credit": 0.0,
        }
    )

    if payload.fee > 0:
        LEDGER_STATE["transactions"].append(
            {
                "date": payload.date,
                "ref": payload.ref,
                "desc": f"{label} SERVICE CHARGE / VAT",
                "debit": round(payload.fee, 2),
                "credit": 0.0,
            }
        )

    return get_full_sync_state(
        message=f"{label} ({payload.provider_name}: {payload.consumer_number}) BDT {payload.amount:,.2f} recorded."
    )
```
