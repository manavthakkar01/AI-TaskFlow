
import os
import json
import sqlite3
from pathlib import Path

import requests
import pandas as pd
from dotenv import load_dotenv

# Load API key from the project's .env file
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DB_PATH = BASE_DIR / "tickets.db"

# Gemini model
GEMINI_MODEL = "gemini-3.5-flash-lite"

# =====================================================
# 1. LOCAL FALLBACK ANALYSIS
# =====================================================

def _fallback_analysis(subject, message):

    text = (subject + " " + message).lower()

    rules = {
        "Billing": [
            "payment", "refund", "invoice",
            "charged", "billing", "transaction",
            "money deducted"
        ],
        "Account": [
            "login", "password", "account",
            "sign in", "verification"
        ],
        "Technical": [
            "error", "bug", "crash",
            "not working", "issue", "slow", "failed"
        ],
        "Shipping": [
            "delivery", "shipping", "order",
            "tracking", "courier"
        ]
    }

    category = next(
        (
            name for name, words in rules.items()
            if any(word in text for word in words)
        ),
        "General"
    )

    urgent_words = [
        "urgent", "immediately", "blocked",
        "cannot access", "money deducted", "fraud"
    ]

    priority = (
        "High"
        if any(word in text for word in urgent_words)
        else ("Medium" if category != "General" else "Low")
    )

    negative_words = [
        "angry", "bad", "terrible",
        "frustrated", "disappointed", "unacceptable"
    ]

    positive_words = [
        "happy", "thank you", "excellent",
        "great", "satisfied"
    ]

    if any(word in text for word in negative_words):
        sentiment = "Negative"
    elif any(word in text for word in positive_words):
        sentiment = "Positive"
    else:
        sentiment = "Neutral"

    summary = (
        f"Customer needs help with a {category.lower()} issue: "
        f"{message[:180].strip()}"
    )

    reply = (
        "Thank you for contacting our support team. "
        "We understand your concern and apologize for the inconvenience. "
        "Our team will review your issue and share an update as soon as possible. "
        "Please let us know if you have any additional details."
    )

    return {
        "category": category,
        "priority": priority,
        "sentiment": sentiment,
        "summary": summary,
        "reply": reply
    }


# =====================================================
# 2. GEMINI AI ANALYSIS
# =====================================================

def _gemini_analysis(subject, message, api_key):

    prompt = f"""
You are an intelligent customer support assistant.

Analyze the following customer support ticket.

Return ONLY valid JSON with these five keys:

1. category
2. priority
3. sentiment
4. summary
5. reply

Rules:

Category must be one of:
Billing, Account, Technical, Shipping, General.

Priority must be one of:
Low, Medium, High.

Sentiment must be one of:
Positive, Neutral, Negative.

Summary:
Write a short and meaningful summary of the issue.

Reply:
Generate a personalized, professional and polite customer support response.
Acknowledge the customer's concern.
Do not claim that the issue has already been resolved.
The response must be suitable for review by a human support agent.

Customer ticket:

Subject: {subject}

Message: {message}

Return JSON only. Do not include Markdown code fences.
"""

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json"
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=60
    )

    # Show actual API errors
    if not response.ok:
        raise RuntimeError(
            f"Gemini HTTP {response.status_code}: {response.text[:1500]}"
        )

    response_data = response.json()

    candidates = response_data.get("candidates", [])

    if not candidates:
        raise RuntimeError(
            "Gemini returned no response. Check API access or safety filtering."
        )

    parts = candidates[0].get("content", {}).get("parts", [])

    raw = "".join(
        part.get("text", "")
        for part in parts
    ).strip()

    if not raw:
        raise RuntimeError("Gemini returned an empty response.")

    # Parse generated JSON
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"Gemini returned invalid JSON: {raw[:500]}"
        ) from e

    required = [
        "category",
        "priority",
        "sentiment",
        "summary",
        "reply"
    ]

    for field in required:
        if field not in data or not str(data[field]).strip():
            raise RuntimeError(
                f"Gemini response is missing field: {field}"
            )

    # Validate model output
    if data["category"] not in [
        "Billing", "Account", "Technical",
        "Shipping", "General"
    ]:
        raise RuntimeError("Invalid category returned by Gemini.")

    if data["priority"] not in ["Low", "Medium", "High"]:
        raise RuntimeError("Invalid priority returned by Gemini.")

    if data["sentiment"] not in [
        "Positive", "Neutral", "Negative"
    ]:
        raise RuntimeError("Invalid sentiment returned by Gemini.")

    return {
        field: str(data[field]).strip()
        for field in required
    }


# =====================================================
# 3. MAIN TICKET ANALYSIS
# =====================================================

def analyze_ticket(subject, message):

    key = os.getenv("GEMINI_API_KEY", "").strip()

    # Use local fallback only when API key is absent
    if not key:
        print("Using local fallback analysis.")
        return _fallback_analysis(subject, message)

    try:
        result = _gemini_analysis(subject, message, key)

        print("SUCCESS: Gemini generated the response.")

        return result

    except Exception as e:

        print(f"Gemini API Error: {e}")

        # Do not silently hide API failures
        raise RuntimeError(
            f"Gemini API failed: {e}"
        ) from e


# =====================================================
# 4. SQLITE DATABASE CONNECTION
# =====================================================

def _connect():

    con = sqlite3.connect(DB_PATH)

    con.execute("""
        CREATE TABLE IF NOT EXISTS tickets (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            customer TEXT,

            subject TEXT,

            message TEXT,

            category TEXT,

            priority TEXT,

            sentiment TEXT,

            summary TEXT,

            reply TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    con.commit()

    return con


# =====================================================
# 5. SAVE TICKET
# =====================================================

def save_ticket(customer, subject, message, result):

    con = _connect()

    cur = con.execute("""
        INSERT INTO tickets
        (
            customer,
            subject,
            message,
            category,
            priority,
            sentiment,
            summary,
            reply
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        customer,
        subject,
        message,
        result["category"],
        result["priority"],
        result["sentiment"],
        result["summary"],
        result["reply"]
    ))

    con.commit()

    ticket_id = cur.lastrowid

    con.close()

    return ticket_id


# =====================================================
# 6. GET TICKET HISTORY
# =====================================================

def get_tickets():

    con = _connect()

    rows = con.execute("""
        SELECT
            id,
            customer,
            subject,
            message,
            category,
            priority,
            sentiment,
            summary,
            reply,
            created_at
        FROM tickets
        ORDER BY id DESC
    """).fetchall()

    con.close()

    return rows


# =====================================================
# 7. BULK CSV ANALYSIS
# =====================================================

def analyze_csv(df):

    records = []

    for _, row in df.iterrows():

        result = analyze_ticket(
            str(row["subject"]),
            str(row["message"])
        )

        records.append({
            "subject": row["subject"],
            "message": row["message"],
            **result
        })

    return pd.DataFrame(records)
