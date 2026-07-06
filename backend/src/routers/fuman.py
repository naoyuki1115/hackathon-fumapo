import uuid
import json
import logging
from typing import Dict, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
import psycopg
from src.database import get_db_connection
from src.schemas import (
    QuestionRequest, 
    QuestionResponse, 
    FumanSubmitRequest, 
    FumanSubmitResponse
)
from src.services.ai import generate_clarifying_question, generate_embedding

logger = logging.getLogger("fumapo.routers.fuman")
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

def update_common_issue_task(issue_id: str):
    """
    共通課題に紐づく不満テキスト群をAIに渡し、ラベリング・真因解析を実行して
    common_issues テーブルを更新するバックグラウンドタスク。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # 1. 紐づくすべての不満テキストとロケーション情報を取得
                cur.execute(
                    """
                    SELECT f.raw_text, l.facility_name, l.floor, l.equipment_name
                    FROM fuman_submissions f
                    LEFT JOIN locations l ON f.location_id = l.id
                    WHERE f.common_issue_id = %s;
                    """,
                    (issue_id,)
                )
                rows = cur.fetchall()
                if not rows:
                    logger.warning(f"共通課題 ID '{issue_id}' に紐づく不満が見つかりません。")
                    return
                
                complaints = [row[0] for row in rows]
                
                # 代表的なロケーション名の組み立て
                locs = []
                for row in rows:
                    if row[1]:
                        locs.append(f"{row[1]} {row[2]} ({row[3]})")
                location_desc = locs[0] if locs else "不明な場所"
                
                # 2. AIラベリングを実行
                from src.services.ai import generate_gold_issue
                ai_data = generate_gold_issue(complaints, location_desc)
                
                # 3. DBを更新
                priority_score = len(complaints)
                cur.execute(
                    """
                    UPDATE common_issues
                    SET title = %s,
                        priority_score = %s,
                        symptoms_summary = %s,
                        root_cause_analysis = %s,
                        suggested_actions = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s;
                    """,
                    (
                        ai_data["title"],
                        priority_score,
                        ai_data["symptoms_summary"],
                        json.dumps(ai_data["root_cause_analysis"]),
                        json.dumps(ai_data["suggested_actions"]),
                        issue_id
                    )
                )
                conn.commit()
                logger.info(f"共通課題 ID '{issue_id}' のAI分析・ラベリングが完了しました。")
    except Exception as e:
        logger.error(f"非同期共通課題解析タスクでエラーが発生しました (issue_id={issue_id}): {e}")

@router.post("/submit", response_model=FumanSubmitResponse)
def submit_complaint(req: FumanSubmitRequest, background_tasks: BackgroundTasks):
    """
    不満投稿の最終登録を行い、生テキスト、ロケーション情報、逆質問への回答、
    および生成されたベクトル埋め込みをデータベースに保存します。
    また、リアルタイムに類似不満を検索し、共通課題（Gold層）へのクラスタリングを行います。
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
                # データベースに vector 型拡張が存在するか確認
                has_vector = True
                try:
                    cur.execute("SELECT 'vector'::regtype;")
                except Exception:
                    conn.rollback()
                    has_vector = False
                
                # 1. 類似度判定（Sim >= 0.70）の実行
                similar_issues = []
                if has_vector:
                    cur.execute(
                        """
                        SELECT id, common_issue_id, cluster_status FROM fuman_submissions
                        WHERE vector IS NOT NULL 
                          AND (1 - (vector <=> %s::vector)) >= 0.70
                        ORDER BY vector <=> %s::vector LIMIT 5;
                        """,
                        (vector_str, vector_str)
                    )
                    rows = cur.fetchall()
                    for r in rows:
                        similar_issues.append({
                            "id": r[0],
                            "common_issue_id": r[1],
                            "cluster_status": r[2]
                        })
                else:
                    # pgvectorが使えない場合のフォールバック（簡易ロジック）
                    # 今回は同じ location_id の直近投稿を類似とみなす
                    if req.location_id:
                        cur.execute(
                            """
                            SELECT id, common_issue_id, cluster_status FROM fuman_submissions
                            WHERE location_id = %s LIMIT 3;
                            """,
                            (req.location_id,)
                        )
                        rows = cur.fetchall()
                        for r in rows:
                            similar_issues.append({
                                "id": r[0],
                                "common_issue_id": r[1],
                                "cluster_status": r[2]
                            })

                # 2. クラスタ状態と common_issue_id の決定
                target_issue_id = None
                cluster_status = "ISOLATED"
                
                # 類似した不満が見つかった場合
                if similar_issues:
                    cluster_status = "CLUSTERED"
                    # 既に共通課題に紐づいている類似不満を探す
                    for issue in similar_issues:
                        if issue["common_issue_id"]:
                            target_issue_id = issue["common_issue_id"]
                            break
                    
                    if target_issue_id:
                        # すでに存在する共通課題に紐づける
                        # 共通課題が RESOLVED なら OPEN に差し戻す
                        cur.execute(
                            """
                            UPDATE common_issues
                            SET status = 'OPEN', updated_at = CURRENT_TIMESTAMP
                            WHERE id = %s AND status = 'RESOLVED';
                            """,
                            (target_issue_id,)
                        )
                    else:
                        # 類似不満はあるが共通課題がまだない場合、新規共通課題を作成
                        target_issue_id = str(uuid.uuid4())
                        cur.execute(
                            """
                            INSERT INTO common_issues (
                                id, title, priority_score, symptoms_summary, 
                                root_cause_analysis, suggested_actions, status
                            ) VALUES (%s, '分析中...', 1, '分析中...', '{}', '[]', 'OPEN');
                            """,
                            (target_issue_id,)
                        )
                        
                        # 検出された類似の ISOLATED 不満も新しい共通課題に紐付ける
                        isolated_ids = [issue["id"] for issue in similar_issues]
                        cur.execute(
                            """
                            UPDATE fuman_submissions
                            SET common_issue_id = %s, cluster_status = 'CLUSTERED'
                            WHERE id = ANY(%s);
                            """,
                            (target_issue_id, isolated_ids)
                        )
                
                # 3. 今回の不満のインサート
                if has_vector:
                    cur.execute(
                        """
                        INSERT INTO fuman_submissions (
                            id, user_id, location_id, common_issue_id, source_type, raw_text, 
                            symptoms, vector, cluster_status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector, %s);
                        """,
                        (
                            submission_id,
                            req.user_id,
                            req.location_id,
                            target_issue_id,
                            req.source_type,
                            req.raw_text,
                            symptoms_json,
                            vector_str,
                            cluster_status
                        )
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO fuman_submissions (
                            id, user_id, location_id, common_issue_id, source_type, raw_text, 
                            symptoms, cluster_status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                        """,
                        (
                            submission_id,
                            req.user_id,
                            req.location_id,
                            target_issue_id,
                            req.source_type,
                            req.raw_text,
                            symptoms_json,
                            cluster_status
                        )
                    )
                conn.commit()
                
                # 4. 非同期解析タスクのキック
                if target_issue_id:
                    background_tasks.add_task(update_common_issue_task, target_issue_id)
                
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
