from fastapi import APIRouter, HTTPException
import psycopg
from src.database import get_db_connection
from src.schemas import LocationResponse

router = APIRouter(prefix="/api/locations", tags=["Locations"])

@router.get("/{location_id}", response_model=LocationResponse)
def get_location_details(location_id: str):
    """
    ロケーションIDに基づいて、ロケーション詳細（施設名、階数、エリア、対象設備名）を取得します。
    ユーザーが物理的なQRコードを読み取った際、または簡易マップから場所を選択した際に、
    不満投稿用フォームに初期設定（プレフィル）するために使用されます。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, facility_name, floor, area_name, equipment_name 
                    FROM locations 
                    WHERE id = %s;
                    """,
                    (location_id,)
                )
                row = cur.fetchone()
                
                if not row:
                    raise HTTPException(
                        status_code=404, 
                        detail=f"ロケーションID '{location_id}' は見つかりません。"
                    )
                
                return LocationResponse(
                    id=row[0],
                    facility_name=row[1],
                    floor=row[2],
                    area_name=row[3],
                    equipment_name=row[4]
                )
    except psycopg.Error as e:
        raise HTTPException(
            status_code=500,
            detail=f"ロケーション取得のクエリ実行中にデータベースエラーが発生しました: {e}"
        )
