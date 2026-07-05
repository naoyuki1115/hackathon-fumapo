import uuid
import json
from typing import Dict, Optional
from fastapi import APIRouter, HTTPException
import psycopg
from src.database import get_db_connection
from src.schemas import (
    QuestionRequest, 
    QuestionResponse, 
    FumanSubmitRequest, 
    FumanSubmitResponse
)
from src.services.ai import generate_clarifying_question, generate_embedding

router = APIRouter(prefix="/api/fuman", tags=["Fuman Submissions"])

def _fetch_location_info(location_id: Optional[str]) -> Optional[Dict]:
    """Helper to fetch location info from DB for AI context."""
    if not location_id:
        return None
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT facility_name, floor, area_name, equipment_name 
                    FROM locations 
                    WHERE id = %s;
                    """,
                    (location_id,)
                )
                row = cur.fetchone()
                if row:
                    return {
                        "facility_name": row[0],
                        "floor": row[1],
                        "area_name": row[2],
                        "equipment_name": row[3]
                    }
    except Exception:
        # Ignore DB exceptions for location helper, fall back to no location info for AI
        pass
    return None

@router.post("/questions", response_model=QuestionResponse)
def ask_clarifying_questions(req: QuestionRequest):
    """
    Analyze the raw complaint and generate a context-specific clarifying question 
    and 4 potential choices to narrow down the issue.
    """
    location_info = _fetch_location_info(req.location_id)
    try:
        ai_response = generate_clarifying_question(req.raw_text, location_info)
        return QuestionResponse(
            question=ai_response["question"],
            options=ai_response["options"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate clarifying questions: {e}"
        )

@router.post("/submit", response_model=FumanSubmitResponse)
def submit_complaint(req: FumanSubmitRequest):
    """
    Finalize and save the complaint submission, including raw text, 
    location metadata, user answers to clarifying questions, and optional embedding.
    """
    submission_id = str(uuid.uuid4())
    symptoms_json = json.dumps({
        "question": req.question,
        "answer": req.selected_option
    })
    
    # Generate embedding vector (handles mock vs real Titan G1 automatically)
    embedding_vector = generate_embedding(req.raw_text)
    # Format vector as string for PostgreSQL pgvector insertion (e.g. '[0.1,0.2,...]')
    vector_str = f"[{','.join(map(str, embedding_vector))}]"
    
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Check if the DB has vector extension. If not, we insert NULL for vector
                has_vector = True
                try:
                    cur.execute("SELECT 'vector'::regtype;")
                except Exception:
                    conn.rollback()
                    has_vector = False
                
                if has_vector:
                    cur.execute(
                        """
                        INSERT INTO fuman_submissions (
                            id, user_id, location_id, source_type, raw_text, 
                            symptoms, vector, cluster_status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s::vector, %s);
                        """,
                        (
                            submission_id,
                            req.user_id,
                            req.location_id,
                            req.source_type,
                            req.raw_text,
                            symptoms_json,
                            vector_str,
                            "PENDING"
                        )
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO fuman_submissions (
                            id, user_id, location_id, source_type, raw_text, 
                            symptoms, cluster_status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s);
                        """,
                        (
                            submission_id,
                            req.user_id,
                            req.location_id,
                            req.source_type,
                            req.raw_text,
                            symptoms_json,
                            "PENDING"
                        )
                    )
                conn.commit()
                
        return FumanSubmitResponse(
            status="success",
            id=submission_id,
            message="Complaint registered and saved successfully."
        )
    except psycopg.Error as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database error while saving submission: {e}"
        )
