# app/api/routes.py
from fastapi import APIRouter, HTTPException, Query 
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

from app.services.email_topic_inference import EmailTopicInferenceService
from app.dataclasses import Email

# Student added functions; created utils dir
from app.utils.topic_store import add_topic, load_topic_map
from app.utils.email_store import add_email, load_emails  

from app.features.factory import FeatureGeneratorFactory

router = APIRouter()

class TopicCreate(BaseModel):
    name: str
    description: Optional[str] = None

class EmailRequest(BaseModel):
    subject: str
    body: str

class EmailWithTopicRequest(BaseModel):
    subject: str
    body: str
    topic: Optional[str] = None  # optional ground-truth

class EmailClassificationResponse(BaseModel):
    predicted_topic: str
    topic_scores: Dict[str, float]
    features: Dict[str, Any]
    available_topics: List[str]

class EmailAddResponse(BaseModel):
    message: str
    email_id: int

#Helper function AI suggested to get a scalar from features
def _embedding_scalar_from_features(features: Dict[str, Any]) -> float:
    # Matches your model’s key: email_embeddings_average_embedding
    return float(features.get("email_embeddings_average_embedding", 0.0))

def _nearest_email_topic_by_scalar(target_scalar: float) -> Optional[str]:
    """Nearest labeled email by absolute distance on a simple scalar.
    Minimal version: use stored email body length as a proxy scalar.
    """
    emails = load_emails()
    labeled = [e for e in emails if e.get("ground_truth")]
    if not labeled:
        return None

    best = None
    best_dist = float("inf")
    for e in labeled:
        emb = float(len(e.get("body", "")))  
        dist = abs(target_scalar - emb)
        if dist < best_dist:
            best_dist, best = dist, e
    return best.get("ground_truth") if best else None


@router.post("/emails/classify", response_model=EmailClassificationResponse)
async def classify_email(request: EmailRequest, mode: str = Query("topic", pattern="^(topic|similarity|auto)$")):
    try:
        inference_service = EmailTopicInferenceService()
        email = Email(subject=request.subject, body=request.body)
        result = inference_service.classify_email(email)

        if mode in ("similarity", "auto"):
            target = _embedding_scalar_from_features(result["features"])
            sim_topic = _nearest_email_topic_by_scalar(target)
            if sim_topic:
                # For 'auto', you could add a confidence rule; keeping it minimal:
                result["predicted_topic"] = sim_topic

        return EmailClassificationResponse(
            predicted_topic=result["predicted_topic"],
            topic_scores=result["topic_scores"],
            features=result["features"],
            available_topics=result["available_topics"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/topics")
async def list_topics():
    topics = load_topic_map()
    return {"topics": list(topics.keys())}

@router.get("/pipeline/info")
async def pipeline_info():
    inference_service = EmailTopicInferenceService()
    return inference_service.get_pipeline_info()

# Added endpoint to add topics dynamically
@router.post("/topics/add")
async def create_topic(payload: TopicCreate):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Topic name is required")
    desc = payload.description or f"User-defined topic: {name}"
    topics = add_topic(name, desc)  # no-op if exists (case-insensitive)
    return {"message": f"Topic '{name}' added.", "topics": list(topics.keys())}

# Added endpoint to store emails with optional ground-truth topic
@router.post("/emails", response_model=EmailAddResponse)
async def store_email(payload: EmailWithTopicRequest):
    subject = (payload.subject or "").strip()
    body = (payload.body or "").strip()
    if not subject or not body:
        raise HTTPException(status_code=400, detail="subject and body are required")

    # If a ground-truth topic is provided, ensure it exists in topic_keywords.json
    if payload.topic and payload.topic.strip():
        add_topic(payload.topic.strip(), "")  # safe no-op if already present

    rec = add_email(subject, body, payload.topic)
    return EmailAddResponse(message="Email stored.", email_id=rec["id"])
