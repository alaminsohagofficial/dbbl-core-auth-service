from pydantic import BaseModel

class TransactionRequest(BaseModel):
    employee_id: str
    recipient_account: str
    amount: float
    bank_name: str

@app.post("/api/v1/transaction/transfer")
def process_realtime_transaction(payload: TransactionRequest, token: str = Depends(verify_otp), db: Session = Depends(get_db)):
    """Process real-time fund transfer securely after authentication."""
    # এখানে রিয়েল-টাইম ট্রানজ্যাকশন লজিক এবং ব্যাংক এপিআই কানেক্টিভিটি হ্যান্ডেল হবে
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid transaction amount")
    
    # ট্রানজ্যাকশন সফল হলে লেজার বা ডেটাবেজে রেকর্ড সংরক্ষণ করা
    return {
        "status": "SUCCESS",
        "transaction_id": "TXN" + datetime.utcnow().strftime("%Y%m%d%H%M%S"),
        "recipient_account": payload.recipient_account,
        "amount": payload.amount,
        "bank": payload.bank_name,
        "timestamp": datetime.utcnow()
    }
    
