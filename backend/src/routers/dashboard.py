import uuid
import json
from typing import List, Optional
from fastapi import APIRouter, HTTPException
import psycopg
from src.database import get_db_connection
from src.schemas import (
    CommonIssueResponse,
    FumanDetailResponse,
    ResolutionIdeaResponse,
    IdeaCreateRequest,
    AssignLeaderRequest,
    MapPointResponse
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard & Analytics"])

@router.get("/issues", response_model=List[CommonIssueResponse])
def get_common_issues(status: Optional[str] = None):
    """
    共通課題の一覧を取得します。優先度スコアの高い順、および最終更新日時の新しい順でソートします。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                query = """
                    SELECT id, title, priority_score, symptoms_summary, 
                           root_cause_analysis, suggested_actions, status, 
                           leader_user_id, leader_name, updated_at
                    FROM common_issues
                """
                params = []
                if status:
                    query += " WHERE status = %s"
                    params.append(status)
                
                query += " ORDER BY priority_score DESC, updated_at DESC"
                
                cur.execute(query, params)
                rows = cur.fetchall()
                
                issues = []
                for r in rows:
                    issues.append(
                        CommonIssueResponse(
                            id=r[0],
                            title=r[1],
                            priority_score=r[2],
                            symptoms_summary=r[3],
                            root_cause_analysis=r[4] if isinstance(r[4], dict) else json.loads(r[4]),
                            suggested_actions=r[5] if isinstance(r[5], list) else json.loads(r[5]),
                            status=r[6],
                            leader_user_id=r[7],
                            leader_name=r[8],
                            updated_at=r[9]
                        )
                    )
                return issues
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"共通課題一覧の取得中にエラーが発生しました: {e}"
        )

@router.get("/issues/{issue_id}", response_model=CommonIssueResponse)
def get_common_issue_detail(issue_id: str):
    """
    指定された共通課題の詳細情報と、紐づく不満リスト、および解決アイデア一覧を返します（ドリルダウン機能）。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # 1. 共通課題サマリーの取得
                cur.execute(
                    """
                    SELECT id, title, priority_score, symptoms_summary, 
                           root_cause_analysis, suggested_actions, status, 
                           leader_user_id, leader_name, updated_at
                    FROM common_issues
                    WHERE id = %s;
                    """,
                    (issue_id,)
                )
                issue_row = cur.fetchone()
                if not issue_row:
                    raise HTTPException(
                        status_code=404,
                        detail=f"共通課題 ID '{issue_id}' は見つかりません。"
                    )
                
                # 2. 紐づく個々の不満リストを取得（ロケーション情報も JOIN）
                cur.execute(
                    """
                    SELECT f.id, f.user_id, f.location_id, f.source_type, f.raw_text, 
                           f.symptoms, f.cluster_status, f.business_category, f.submitted_at,
                           l.facility_name, l.floor, l.area_name, l.equipment_name,
                           f.resolution_text, f.execution_result
                    FROM fuman_submissions f
                    LEFT JOIN locations l ON f.location_id = l.id
                    WHERE f.common_issue_id = %s
                    ORDER BY f.submitted_at DESC;
                    """,
                    (issue_id,)
                )
                fuman_rows = cur.fetchall()
                fuman_list = []
                for f in fuman_rows:
                    fuman_list.append(
                        FumanDetailResponse(
                            id=f[0],
                            user_id=f[1],
                            location_id=f[2],
                            source_type=f[3],
                            raw_text=f[4],
                            symptoms=f[5] if isinstance(f[5], dict) else json.loads(f[5]),
                            cluster_status=f[6],
                            business_category=f[7],
                            submitted_at=f[8],
                            facility_name=f[9],
                            floor=f[10],
                            area_name=f[11],
                            equipment_name=f[12],
                            resolution_text=f[13],
                            execution_result=f[14]
                        )
                    )
                
                # 3. 解決アイデア一覧を取得
                cur.execute(
                    """
                    SELECT id, issue_id, idea_text, proposer_name, 
                           leader_user_id, leader_name, status, created_at
                    FROM resolution_ideas
                    WHERE issue_id = %s
                    ORDER BY created_at DESC;
                    """,
                    (issue_id,)
                )
                idea_rows = cur.fetchall()
                idea_list = []
                for i in idea_rows:
                    idea_list.append(
                        ResolutionIdeaResponse(
                            id=i[0],
                            issue_id=i[1],
                            idea_text=i[2],
                            proposer_name=i[3],
                            leader_user_id=i[4],
                            leader_name=i[5],
                            status=i[6],
                            created_at=i[7]
                        )
                    )
                
                return CommonIssueResponse(
                    id=issue_row[0],
                    title=issue_row[1],
                    priority_score=issue_row[2],
                    symptoms_summary=issue_row[3],
                    root_cause_analysis=issue_row[4] if isinstance(issue_row[4], dict) else json.loads(issue_row[4]),
                    suggested_actions=issue_row[5] if isinstance(issue_row[5], list) else json.loads(issue_row[5]),
                    status=issue_row[6],
                    leader_user_id=issue_row[7],
                    leader_name=issue_row[8],
                    updated_at=issue_row[9],
                    fuman_submissions=fuman_list,
                    ideas=idea_list
                )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"共通課題詳細の取得中にエラーが発生しました: {e}"
        )

@router.post("/issues/{issue_id}/ideas", response_model=ResolutionIdeaResponse)
def propose_resolution_idea(issue_id: str, req: IdeaCreateRequest):
    """
    共通課題に対する上位の解決アイデアを提案・登録します。
    """
    idea_id = str(uuid.uuid4())
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # 共通課題の存在確認
                cur.execute("SELECT id FROM common_issues WHERE id = %s;", (issue_id,))
                if not cur.fetchone():
                    raise HTTPException(
                        status_code=404,
                        detail=f"共通課題 ID '{issue_id}' は見つかりません。"
                    )
                
                cur.execute(
                    """
                    INSERT INTO resolution_ideas (
                        id, issue_id, idea_text, proposer_name, status
                    ) VALUES (%s, %s, %s, %s, 'PROPOSED')
                    RETURNING id, issue_id, idea_text, proposer_name, 
                              leader_user_id, leader_name, status, created_at;
                    """,
                    (idea_id, issue_id, req.idea_text, req.proposer_name)
                )
                r = cur.fetchone()
                conn.commit()
                
                return ResolutionIdeaResponse(
                    id=r[0],
                    issue_id=r[1],
                    idea_text=r[2],
                    proposer_name=r[3],
                    leader_user_id=r[4],
                    leader_name=r[5],
                    status=r[6],
                    created_at=r[7]
                )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"解決アイデアの提案中にエラーが発生しました: {e}"
        )

@router.post("/ideas/{idea_id}/assign", response_model=ResolutionIdeaResponse)
def assign_leader_to_idea(idea_id: str, req: AssignLeaderRequest):
    """
    解決アイデアに対して、実行リーダーが立候補します。
    これに伴い、共通課題のステータスも自動的に 'IN_PROGRESS' に更新されます。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # アイデアの存在および属する共通課題IDを取得
                cur.execute(
                    "SELECT issue_id, status FROM resolution_ideas WHERE id = %s;",
                    (idea_id,)
                )
                row = cur.fetchone()
                if not row:
                    raise HTTPException(
                        status_code=404,
                        detail=f"解決アイデア ID '{idea_id}' は見つかりません。"
                    )
                issue_id, current_status = row
                
                # アイデアのリーダーおよびステータスを更新
                cur.execute(
                    """
                    UPDATE resolution_ideas
                    SET leader_user_id = %s,
                        leader_name = %s,
                        status = 'ASSIGNED'
                    WHERE id = %s
                    RETURNING id, issue_id, idea_text, proposer_name, 
                              leader_user_id, leader_name, status, created_at;
                    """,
                    (req.leader_user_id, req.leader_name, idea_id)
                )
                r = cur.fetchone()
                
                # 紐づく共通課題のステータスを IN_PROGRESS に更新（OPENの場合のみ）
                cur.execute(
                    """
                    UPDATE common_issues
                    SET status = 'IN_PROGRESS',
                        leader_user_id = %s,
                        leader_name = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s AND status = 'OPEN';
                    """,
                    (req.leader_user_id, req.leader_name, issue_id)
                )
                conn.commit()
                
                return ResolutionIdeaResponse(
                    id=r[0],
                    issue_id=r[1],
                    idea_text=r[2],
                    proposer_name=r[3],
                    leader_user_id=r[4],
                    leader_name=r[5],
                    status=r[6],
                    created_at=r[7]
                )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"立候補の処理中にエラーが発生しました: {e}"
        )

@router.post("/ideas/{idea_id}/complete", response_model=ResolutionIdeaResponse)
def complete_idea(idea_id: str):
    """
    解決アイデアの実装完了を登録します。
    紐づく共通課題に属するすべての解決アイデアが完了（COMPLETED）した場合、共通課題も 'RESOLVED' に移行します。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # アイデアの存在および属する共通課題IDを取得
                cur.execute(
                    "SELECT issue_id FROM resolution_ideas WHERE id = %s;",
                    (idea_id,)
                )
                row = cur.fetchone()
                if not row:
                    raise HTTPException(
                        status_code=404,
                        detail=f"解決アイデア ID '{idea_id}' は見つかりません。"
                    )
                issue_id = row[0]
                
                # アイデアステータスを COMPLETED に更新
                cur.execute(
                    """
                    UPDATE resolution_ideas
                    SET status = 'COMPLETED'
                    WHERE id = %s
                    RETURNING id, issue_id, idea_text, proposer_name, 
                              leader_user_id, leader_name, status, created_at;
                    """,
                    (idea_id,)
                )
                r = cur.fetchone()
                
                # 同一の共通課題に紐づくすべてのアイデアのステータスを確認
                cur.execute(
                    """
                    SELECT COUNT(*) FROM resolution_ideas
                    WHERE issue_id = %s AND status != 'COMPLETED';
                    """,
                    (issue_id,)
                )
                incomplete_count = cur.fetchone()[0]
                
                # 未完了のアイデアが0件の場合、共通課題を RESOLVED に更新
                if incomplete_count == 0:
                    cur.execute(
                        """
                        UPDATE common_issues
                        SET status = 'RESOLVED',
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s;
                        """,
                        (issue_id,)
                    )
                conn.commit()
                
                return ResolutionIdeaResponse(
                    id=r[0],
                    issue_id=r[1],
                    idea_text=r[2],
                    proposer_name=r[3],
                    leader_user_id=r[4],
                    leader_name=r[5],
                    status=r[6],
                    created_at=r[7]
                )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"解決完了処理中にエラーが発生しました: {e}"
        )

@router.get("/map-points", response_model=List[MapPointResponse])
def get_map_points():
    """
    地図上にプロットするための各拠点（ロケーション）ごとの共通課題と不満の件数を集約して取得します。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # 各ロケーションごとの基本情報、共通課題数、不満件数を取得
                cur.execute(
                    """
                    SELECT 
                        l.id, l.facility_name, l.floor, l.area_name, l.equipment_name, 
                        COALESCE(l.latitude, 0.0), COALESCE(l.longitude, 0.0),
                        COUNT(DISTINCT f.common_issue_id) FILTER (WHERE f.common_issue_id IS NOT NULL) AS issue_count,
                        COUNT(f.id) AS complaint_count
                    FROM locations l
                    LEFT JOIN fuman_submissions f ON l.id = f.location_id
                    GROUP BY l.id, l.facility_name, l.floor, l.area_name, l.equipment_name, l.latitude, l.longitude;
                    """
                )
                loc_rows = cur.fetchall()
                
                map_points = []
                for loc in loc_rows:
                    loc_id = loc[0]
                    
                    # このロケーションに紐づく共通課題のリスト（IDとタイトル）を取得
                    cur.execute(
                        """
                        SELECT DISTINCT c.id, c.title, c.status
                        FROM common_issues c
                        JOIN fuman_submissions f ON c.id = f.common_issue_id
                        WHERE f.location_id = %s;
                        """,
                        (loc_id,)
                    )
                    issue_rows = cur.fetchall()
                    issue_list = [{"id": row[0], "title": row[1], "status": row[2]} for row in issue_rows]
                    
                    map_points.append(
                        MapPointResponse(
                            location_id=loc_id,
                            facility_name=loc[1],
                            floor=loc[2],
                            area_name=loc[3],
                            equipment_name=loc[4],
                            latitude=float(loc[5]),
                            longitude=float(loc[6]),
                            issue_count=loc[7],
                            complaint_count=loc[8],
                            issues=issue_list
                        )
                    )
                return map_points
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"地図集約データの取得中にエラーが発生しました: {e}"
        )
