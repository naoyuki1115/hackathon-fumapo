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
    """AIプロンプトのコンテキスト用に、DBからロケーション情報を取得するヘルパー関数。"""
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
        # AIコンテキスト向けのロケーション取得処理におけるDB例外は無視し、ロケーション情報なしで続行します。
        pass
    return None

@router.post("/questions", response_model=QuestionResponse)
def ask_clarifying_questions(req: QuestionRequest):
    """
    入力された不満の生テキストを分析し、文脈に応じた逆質問（深掘り質問）と
    絞り込みのための4つの選択肢を動的に生成します。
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
            detail=f"逆質問の生成に失敗しました: {e}"
        )

@router.post("/submit", response_model=FumanSubmitResponse)
def submit_complaint(req: FumanSubmitRequest):
    """
    不満投稿の最終登録を行い、生テキスト、ロケーション情報、逆質問への回答、
    および生成されたベクトル埋め込みをデータベースに保存します。
    """
    submission_id = str(uuid.uuid4())
    symptoms_json = json.dumps({
        "question": req.question,
        "answer": req.selected_option
    })
    
    # 埋め込みベクトルの生成（モックモードと実際のTitan G1モデルを自動判定）
    embedding_vector = generate_embedding(req.raw_text)
    # PostgreSQL の pgvector 挿入用フォーマット（例: '[0.1,0.2,...]'）に変換
    vector_str = f"[{','.join(map(str, embedding_vector))}]"
    
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # データベースに vector 型拡張が存在するか確認。存在しない場合は vector に NULL を挿入します。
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
            message="不満の登録および保存が正常に完了しました。"
        )
    except psycopg.Error as e:
        raise HTTPException(
            status_code=500,
            detail=f"登録データの保存中にデータベースエラーが発生しました: {e}"
        )
