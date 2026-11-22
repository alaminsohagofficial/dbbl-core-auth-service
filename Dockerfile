FROM python:3.11-slim

# পাইথনের বাফারিং বন্ধ রাখা এবং .pyc ফাইল তৈরি না করা
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# প্রয়োজনীয় সিস্টেম ডিপেন্ডেন্সি (যেমন psycopg2 বা gcc লাগলে)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Render বা অন্যান্য প্ল্যাটফর্মের $PORT ভেরিয়েবল সমর্থনসহ uvicorn চালু করা
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
