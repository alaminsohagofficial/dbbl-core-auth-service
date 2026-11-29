```python
from typing import Dict, Any
from schemas import NpsbTransferRequest, UtilityPaymentRequest

# In-memory synchronized ledger initialized with verified 29-NOV-26 figures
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
            "date": "29-NOV-26",
            "ref": "LID02291826312",
            "desc": "NPSB FT TO 2071024810001 (BRAC BANK LTD.) - SOHAG MISTANNO VANDE",
            "debit": 50000.00,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID02291826312",
            "desc": "NPSB FT CHARGE",
            "debit": 10.00,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID0924507297",
            "desc": "ELECTRICITY BILL - Palli Bidyut (103010325247) [BREB: 1470638177]",
            "debit": 5272.00,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID0924507297",
            "desc": "ELECTRICITY BILL SERVICE CHARGE / VAT",
            "debit": 12.50,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID0924634174",
            "desc": "ELECTRICITY BILL - Palli Bidyut (103010325215) [BREB: 8077418351]",
            "debit": 13596.00,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID0924634174",
            "desc": "ELECTRICITY BILL SERVICE CHARGE / VAT",
            "debit": 12.50,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID0924777335",
            "desc": "ELECTRICITY BILL - Palli Bidyut (103010325343) [BREB: 4637749656]",
            "debit": 12016.00,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID0924777335",
            "desc": "ELECTRICITY BILL SERVICE CHARGE / VAT",
            "debit": 12.50,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID02611493522",
            "desc": "NAME CLEARANCE FEE (INV 1795893156400 / TXN MERU6M6E1795928705)",
            "debit": 500.00,
            "credit": 0.0,
        },
        {
            "date": "29-NOV-26",
            "ref": "LID02611493522",
            "desc": "NAME CLEARANCE VAT 15% (INV 1795893156400 / TXN MERU6M6E1795928705)",
            "debit": 75.00,
            "credit": 0.0,
        },
    ],
    "brac_account": "2071024810001",
    "brac_balance": 3573.94,
    "brac_entries": [
        {
            "date": "29-NOV-26",
            "particulars": "CRTR/DUTCH-BANGLA BANK LTD. DHAK/",
            "ref": "LID02291826312",
            "amount": 50000.00,
            "type": "credit",
        },
        {
            "date": "27-NOV-26",
            "particulars": "Loan Recovery For -6071024810001",
            "ref": "INIT-27NOV-0",
            "amount": -10.00,
            "type": "debit",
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
            "ref": "INIT-25NOV-0",
            "amount": -2051.59,
            "type": "debit",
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


def _has_duplicate_entry(ref: str, desc_prefix: str, amount: float) -> bool:
    """Check if an identical debit entry with the same reference already exists."""
    target_amt = round(float(amount), 2)
    for tx in LEDGER_STATE["transactions"]:
        if (
            str(tx.get("ref", "")).strip() == str(ref).strip()
            and str(tx.get("desc", "")).startswith(desc_prefix)
            and round(float(tx.get("debit", 0.0)), 2) == target_amt
        ):
            return True
    return False


def record_npsb_transfer(payload: NpsbTransferRequest) -> Dict[str, Any]:
    """Append DBBL debit + charge and credit BRAC account in one atomic step."""
    main_desc = f"NPSB FT TO {payload.receiver_account} ({payload.receiver_bank})"
    if _has_duplicate_entry(payload.ref, main_desc, payload.amount):
        return get_full_sync_state(
            message=f"Duplicate skipped: transfer {payload.ref} already recorded."
        )

    LEDGER_STATE["transactions"].append(
        {
            "date": payload.date,
            "ref": payload.ref,
            "desc": f"{main_desc} - {payload.receiver_name}",
            "debit": round(payload.amount, 2),
            "credit": 0.0,
        }
    )

    if payload.charge > 0 and not _has_duplicate_entry(payload.ref, "NPSB FT CHARGE", payload.charge):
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
    main_desc = f"{label} - {payload.provider_name} ({payload.consumer_number})"

    if _has_duplicate_entry(payload.ref, main_desc, payload.amount):
        return get_full_sync_state(
            message=f"Duplicate skipped: {label} ({payload.ref}) already recorded."
        )

    LEDGER_STATE["transactions"].append(
        {
            "date": payload.date,
            "ref": payload.ref,
            "desc": main_desc,
            "debit": round(payload.amount, 2),
            "credit": 0.0,
        }
    )

    charge_desc = f"{label} SERVICE CHARGE / VAT"
    if payload.fee > 0 and not _has_duplicate_entry(payload.ref, charge_desc, payload.fee):
        LEDGER_STATE["transactions"].append(
            {
                "date": payload.date,
                "ref": payload.ref,
                "desc": charge_desc,
                "debit": round(payload.fee, 2),
                "credit": 0.0,
            }
        )

    return get_full_sync_state(
        message=f"{label} ({payload.provider_name}: {payload.consumer_number}) BDT {payload.amount:,.2f} recorded."
    )
```
