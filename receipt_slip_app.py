import io
import json
import os
import random
from datetime import datetime
from fpdf import FPDF
from num2words import num2words
from PIL import Image, ImageDraw, ImageFont
import requests
import streamlit as st

st.set_page_config(page_title="DBBL Agent Banking Slip & SMS", layout="wide")

ACCOUNTS_FILE = "accounts_db.json"

DEFAULT_ACCOUNTS = {
    "7017511802593": {
        "name": "MD. AL AMIN SOHAG",
        "phone": "01719732134",
        "balance": 150290.03,
    },
    "7017741234594": {
        "name": "MD. RAHIM UDDIN",
        "phone": "01711000001",
        "balance": 45500.50,
    },
    "7017889900112": {
        "name": "FATEMA BEGUM",
        "phone": "01811000002",
        "balance": 89250.00,
    },
}

AUTO_NAME_POOL = [
    "MD. TANVIR AHMED",
    "MD. SHAKIL HOSSAIN",
    "NUSRAT JAHAN",
    "MD. FARUK ISLAM",
    "SUMAIA AKTER",
    "MD. ARIFUR RAHMAN",
    "TASNIM TABASSUM",
    "MD. NAZMUL HASAN",
]


def load_accounts() -> dict:
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and data:
                    return data
        except Exception:
            pass
    save_accounts(DEFAULT_ACCOUNTS)
    return {k: dict(v) for k, v in DEFAULT_ACCOUNTS.items()}


def save_accounts(accounts: dict):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, indent=2, ensure_ascii=False)


def get_or_generate_account(acc_no: str, accounts: dict) -> tuple[dict, bool]:
    if acc_no in accounts:
        return accounts[acc_no], False

    seed_val = sum((i + 1) * ord(ch) for i, ch in enumerate(acc_no))
    rng = random.Random(seed_val)
    generated_name = rng.choice(AUTO_NAME_POOL)
    generated_phone = "017" + "".join(str(rng.randint(0, 9)) for _ in range(8))
    generated_balance = round(rng.uniform(10000.0, 250000.0), 2)

    record = {
        "name": generated_name,
        "phone": generated_phone,
        "balance": generated_balance,
    }
    accounts[acc_no] = record
    save_accounts(accounts)
    return record, True


def format_exact_sms(
    to_account: str,
    amount_val: float,
    txn_id: str,
    fee_val: float,
    net_bal: float,
) -> str:
    """আপনার দেখানো হুবহু SMS ফরম্যাট"""
    amt_str = f"{int(amount_val)}" if float(amount_val).is_integer() else f"{amount_val:.2f}"
    return (
        f"Cash Deposit to A/C {to_account} with TxnAmount: {amt_str}, "
        f"TxnID: {txn_id}, FeeAmount: {fee_val:.1f}, NetBal: {net_bal:.2f}."
    )


def send_sms_notification(
    phone: str, message: str, api_url: str = "", api_key: str = "", sender_id: str = ""
) -> tuple[bool, str]:
    if api_url and api_key:
        try:
            payload = {
                "api_key": api_key,
                "senderid": sender_id,
                "number": phone,
                "message": message,
            }
            resp = requests.post(api_url, data=payload, timeout=10)
            if resp.status_code == 200:
                return True, f"নিবন্ধিত নম্বর ({phone})-এ SMS পাঠানো হয়েছে।"
            return False, f"SMS Gateway ত্রুটি (Status {resp.status_code}): {resp.text[:120]}"
        except Exception as e:
            return False, f"SMS পাঠাতে সমস্যা হয়েছে: {e}"

    return True, f"ডেমো মোড: নিবন্ধিত নম্বর ({phone})-এ SMS নোটিফিকেশন পাঠানো হয়েছে।"


def amount_to_words_bdt(amount_val: float) -> str:
    taka_part = int(amount_val)
    paisa_part = round((amount_val - taka_part) * 100)

    taka_words = num2words(taka_part, lang="en").replace("-", " ").title()
    if paisa_part > 0:
        paisa_words = num2words(paisa_part, lang="en").replace("-", " ").title()
        return f"{taka_words} Taka And {paisa_words} Paisa."
    return f"{taka_words} Taka."


def get_font(size: int, bold: bool = False):
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "arialbd.ttf",
            "Arial Bold.ttf",
            "DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "arial.ttf",
            "Arial.ttf",
            "DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except IOError:
            continue
    return ImageFont.load_default()


def draw_centered_text(draw, y, text, font, fill, canvas_width=900, underline=False):
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = (canvas_width - text_width) // 2
    draw.text((x, y), text, fill=fill, font=font)
    if underline:
        line_y = y + text_height + 6
        draw.line([(x, line_y), (x + text_width, line_y)], fill=fill, width=2)


def build_exact_slip_image(
    to_account: str,
    account_name: str,
    amount_val: float,
    fee_val: float,
    txn_id: str,
    txn_date_str: str,
    outlet_name: str = "DESH PHARMACY",
    outlet_code: str = "B51009",
    txn_type: str = "Cash Deposit at Agent Outlet",
    initiator: str = "01717190248",
    from_account: str = "701774*****94",
    mobile_no: str = "01719732134",
    outlet_address: str = "ALAMDANGA, CHUADANGA - 501101001",
) -> Image.Image:
    """ছবির স্লিপটির মতো হুবহু ১৫ লাইনের রসিদ তৈরি করে"""
    width, height = 900, 1260
    bg_color = (242, 244, 247)
    text_color = (52, 54, 58)
    muted_color = (110, 113, 118)

    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # সূক্ষ্ম কাগজের টেক্সচার
    rng = random.Random(int(txn_id))
    for _ in range(1500):
        nx = rng.randint(0, width - 1)
        ny = rng.randint(0, height - 1)
        delta = rng.randint(-4, 4)
        c = tuple(max(0, min(255, ch + delta)) for ch in bg_color)
        draw.point((nx, ny), fill=c)

    font_brand = get_font(26, bold=True)
    font_sub_brand = get_font(14, bold=True)
    font_heading = get_font(33, bold=False)
    font_label = get_font(21, bold=True)
    font_value = get_font(21, bold=False)
    font_sig = get_font(21, bold=True)
    font_footer = get_font(19, bold=True)

    # DBBL লোগো মার্ক
    logo_x, logo_y = 222, 66
    draw.arc([logo_x, logo_y, logo_x + 25, logo_y + 25], start=130, end=330, fill=(22, 120, 75), width=4)
    draw.arc([logo_x + 8, logo_y + 4, logo_x + 33, logo_y + 29], start=130, end=330, fill=(210, 45, 55), width=4)

    # হেডার
    draw_centered_text(draw, 65, "DUTCH-BANGLA BANK", font_brand, text_color, width)
    draw_centered_text(draw, 98, "AGENT BANKING", font_sub_brand, muted_color, width)

    draw_centered_text(draw, 165, "Transaction Summary", font_heading, text_color, width)
    draw_centered_text(draw, 210, "Customer Copy", font_heading, text_color, width, underline=True)

    formatted_amount = f"{amount_val:,.1f}"
    amount_in_word = amount_to_words_bdt(amount_val)

    # ছবির সাথে মিলিয়ে বোল্ড ভ্যালু ও রেগুলার ভ্যালুর বিন্যাস
    bold_value_labels = {"Outlet Name", "Outlet Code", "Transaction Type"}

    rows = [
        ("Outlet Name", outlet_name),
        ("Outlet Code", outlet_code),
        ("Transaction Type", txn_type),
        ("Transaction ID", txn_id),
        ("Transaction Date", txn_date_str),
        ("Initiator", initiator),
        ("From Account", from_account),
        ("To Account", to_account),
        ("Account Name", account_name),
        ("Amount", formatted_amount),
        ("Amount In Word", amount_in_word),
        ("Fee", f"{fee_val:.1f}"),
        ("Depositor Name", account_name),
        ("Mobile No.", mobile_no),
        ("Outlet Address", outlet_address),
    ]

    y = 300
    label_x = 76
    colon_x = 342
    val_x = 360
    line_gap = 46

    for label, value in rows:
        draw.text((label_x, y), label, fill=text_color, font=font_label)
        draw.text((colon_x, y), ":", fill=text_color, font=font_label)
        val_font = font_label if label in bold_value_labels else font_value
        draw.text((val_x, y), str(value), fill=text_color, font=val_font)
        y += line_gap

    # স্বাক্ষর ও ফুটার
    sig_y = 1040
    draw.text((92, sig_y), "Teller Signature", fill=text_color, font=font_sig)
    draw.text((488, sig_y), "Customer Signature", fill=text_color, font=font_sig)

    draw_centered_text(
        draw,
        1135,
        "SYSTEM GENERATED REPORT OF DUTCH-BANGLA BANK",
        font_footer,
        text_color,
        width,
    )

    return img


def build_receipt_pdf(receipt_img: Image.Image) -> bytes:
    tmp_img_path = "_temp_slip_for_pdf.png"
    receipt_img.save(tmp_img_path, format="PNG")
    try:
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.add_page()
        pdf.image(tmp_img_path, x=30, y=15, w=150)
        return bytes(pdf.output())
    finally:
        if os.path.exists(tmp_img_path):
            os.remove(tmp_img_path)


# ---------------- UI ----------------
st.title("DBBL Agent Banking Slip & Real-Time SMS")

if "accounts_db" not in st.session_state:
    st.session_state["accounts_db"] = load_accounts()

col_left, col_right = st.columns([1, 1.25])

with col_left:
    st.subheader("১. লেনদেনের তথ্য দিন")

    to_account = st.text_input(
        "To Account Number",
        value="7017511802593",
        placeholder="যেমন: 7017511802593",
    ).strip()

    if to_account:
        acc_info, is_new = get_or_generate_account(to_account, st.session_state["accounts_db"])
        auto_name = acc_info["name"]
        current_bal = float(acc_info.get("balance", 0.0))
        registered_phone = st.text_input("নিবন্ধিত ফোন নম্বর (SMS Alert)", value=acc_info["phone"]).strip()

        if is_new:
            st.info(f"নতুন অ্যাকাউন্ট তৈরি হয়েছে: **{auto_name}** | ফোন: **{registered_phone}** | ব্যালেন্স: **{current_bal:,.2f}**")
        else:
            st.success(f"Account Name: **{auto_name}** | ফোন: **{registered_phone}** | বর্তমান ব্যালেন্স: **{current_bal:,.2f}**")
    else:
        auto_name = ""
        current_bal = 0.0
        registered_phone = ""
        st.warning("অ্যাকাউন্ট নম্বর দিন।")

    amount_val = st.number_input(
        "TxnAmount (BDT)",
        min_value=1.0,
        value=22000.0,
        step=500.0,
        format="%.1f",
    )

    fee_val = st.number_input(
        "FeeAmount (BDT)",
        min_value=0.0,
        value=0.0,
        step=1.0,
        format="%.1f",
    )

    preview_net_bal = current_bal + amount_val - fee_val
    st.caption(f"কনফার্ম করলে SMS-এ NetBal যাবে: **{preview_net_bal:.2f}**")

    send_sms_enabled = st.checkbox("কনফার্ম করলে নিবন্ধিত ফোন নম্বরে SMS পাঠান", value=True)

    with st.expander("SMS Gateway সেটিংস (ঐচ্ছিক - লাইভ SMS পাঠাতে চাইলে)"):
        sms_api_url = st.text_input("SMS API Endpoint URL", placeholder="https://bulksmsbd.net/api/smsapi")
        sms_api_key = st.text_input("SMS API Key", type="password")
        sms_sender_id = st.text_input("Sender ID", placeholder="8809617...")

    with st.expander("অতিরিক্ত স্লিপ তথ্য (ঐচ্ছিক)"):
        outlet_name = st.text_input("Outlet Name", value="DESH PHARMACY")
        outlet_code = st.text_input("Outlet Code", value="B51009")
        txn_type = st.text_input("Transaction Type", value="Cash Deposit at Agent Outlet")
        initiator = st.text_input("Initiator", value="01717190248")
        from_account = st.text_input("From Account", value="701774*****94")
        outlet_address = st.text_input("Outlet Address", value="ALAMDANGA, CHUADANGA - 501101001")

    confirm_clicked = st.button("কনফার্ম করুন (স্লিপ ও SMS তৈরি হবে)", type="primary", use_container_width=True)

with col_right:
    st.subheader("২. জেনারেটেড স্লিপ ও SMS নোটিফিকেশন")

    if confirm_clicked:
        if not to_account or not auto_name:
            st.error("দয়া করে একটি সঠিক To Account Number দিন।")
        else:
            now = datetime.now()
            real_time_str = now.strftime("%d-%b-%Y %I:%M:%S %p").upper()
            new_txn_id = str(random.randint(100000000, 999999999))
            new_net_bal = round(current_bal + amount_val - fee_val, 2)

            st.session_state["accounts_db"][to_account] = {
                "name": auto_name,
                "phone": registered_phone or "01719732134",
                "balance": new_net_bal,
            }
            save_accounts(st.session_state["accounts_db"])

            sms_text = format_exact_sms(
                to_account=to_account,
                amount_val=amount_val,
                txn_id=new_txn_id,
                fee_val=fee_val,
                net_bal=new_net_bal,
            )

            sms_status_msg = ""
            if send_sms_enabled and registered_phone:
                _, sms_status_msg = send_sms_notification(
                    phone=registered_phone,
                    message=sms_text,
                    api_url=sms_api_url.strip(),
                    api_key=sms_api_key.strip(),
                    sender_id=sms_sender_id.strip(),
                )

            slip_img = build_exact_slip_image(
                to_account=to_account,
                account_name=auto_name,
                amount_val=amount_val,
                fee_val=fee_val,
                txn_id=new_txn_id,
                txn_date_str=real_time_str,
                outlet_name=outlet_name,
                outlet_code=outlet_code,
                txn_type=txn_type,
                initiator=initiator,
                from_account=from_account,
                mobile_no=registered_phone or "01719732134",
                outlet_address=outlet_address,
            )

            pdf_bytes = build_receipt_pdf(slip_img)

            st.session_state["last_slip"] = slip_img
            st.session_state["last_pdf"] = pdf_bytes
            st.session_state["last_txn_id"] = new_txn_id
            st.session_state["last_dt"] = real_time_str
            st.session_state["last_sms_phone"] = registered_phone
            st.session_state["last_sms_text"] = sms_text if send_sms_enabled else ""
            st.session_state["last_sms_status"] = sms_status_msg

    if "last_slip" in st.session_state:
        st.caption(
            f"Transaction ID: **{st.session_state['last_txn_id']}** | Transaction Date: **{st.session_state['last_dt']}**"
        )

        if st.session_state.get("last_sms_text"):
            st.success(st.session_state["last_sms_status"])
            st.code(
                f"To: {st.session_state['last_sms_phone']}\n{st.session_state['last_sms_text']}",
                language="text",
            )

        st.image(st.session_state["last_slip"], use_container_width=True)

        dl_col1, dl_col2 = st.columns(2)
        png_buf = io.BytesIO()
        st.session_state["last_slip"].save(png_buf, format="PNG")

        with dl_col1:
            st.download_button(
                label="স্লিপ ডাউনলোড করুন (PNG)",
                data=png_buf.getvalue(),
                file_name=f"slip_{st.session_state['last_txn_id']}.png",
                mime="image/png",
                use_container_width=True,
            )

        with dl_col2:
            st.download_button(
                label="স্লিপ ডাউনলোড করুন (PDF)",
                data=st.session_state["last_pdf"],
                file_name=f"slip_{st.session_state['last_txn_id']}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
    else:
        st.info("বাম পাশ থেকে তথ্য দিয়ে **কনফার্ম করুন** বাটনে ক্লিক করুন।")
          
