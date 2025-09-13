# app/utils/email_store.py
import os, json
from threading import Lock
from typing import Optional, Dict, Any

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EMAILS_FILE = os.path.join(BASE_DIR, "data", "emails.json")
_lock = Lock()

def _ensure_file():
    os.makedirs(os.path.dirname(EMAILS_FILE), exist_ok=True)
    if not os.path.exists(EMAILS_FILE):
        with open(EMAILS_FILE, "w") as f:
            f.write("[]")  # list

def load_emails() -> list[dict]:
    _ensure_file()
    with open(EMAILS_FILE, "r") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("emails.json must be a JSON array")
    return data

def add_email(subject: str, body: str, ground_truth: Optional[str] = None) -> Dict[str, Any]:
    with _lock:
        emails = load_emails()
        new_id = (emails[-1]["id"] + 1) if emails else 1
        rec = {
            "id": new_id,
            "subject": subject,
            "body": body,
            "ground_truth": (ground_truth.strip() if ground_truth else None),
        }
        emails.append(rec)
        with open(EMAILS_FILE, "w") as f:
            json.dump(emails, f, indent=2)
        return rec
