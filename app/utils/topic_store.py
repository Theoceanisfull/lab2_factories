import os, json
from threading import Lock
from fastapi import HTTPException

# Adjust to point at lab2_factories/data/topic_keywords.json
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_FILE = os.path.join(BASE_DIR, "data", "topic_keywords.json")
_topics_lock = Lock()

def _ensure_data_file():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            f.write("{}")  # empty dict

def load_topic_map() -> dict:
    _ensure_data_file()
    with open(DATA_FILE, "r") as f:
        data = json.load(f)
        if not isinstance(data, dict):
            raise HTTPException(status_code=500, detail="topic_keywords.json must be a JSON object")
        return data

def save_topic_map(data: dict) -> None:
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def add_topic(name: str, description: str) -> dict:
    with _topics_lock:
        topics = load_topic_map()
        # case-insensitive duplicate check
        if any(k.lower() == name.lower() for k in topics.keys()):
            return topics
        topics[name] = {"description": description or f"User-defined topic: {name}"}
        save_topic_map(topics)
        return topics
