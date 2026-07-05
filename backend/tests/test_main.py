from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
import psycopg

from src.main import app

client = TestClient(app)

def test_read_root():
    """
    ルートエンドポイントが 200 OK と期待されるウェルカムメッセージを返すことをテストします。
    """
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "Welcome to Fumapo API" in data["message"]
    assert "mock_mode" in data

@patch("src.main.get_db_connection")
def test_health_check_healthy(mock_get_db):
    """
    データベース接続が確立されている場合に、ヘルスチェックが 200 を返すことをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"

@patch("src.main.get_db_connection")
def test_health_check_unhealthy(mock_get_db):
    """
    データベース接続が失敗した場合に、ヘルスチェックが 500 エラーを返すことをテストします。
    """
    mock_get_db.side_effect = Exception("Connection refused")
    
    response = client.get("/health")
    assert response.status_code == 500
    data = response.json()
    assert "データベース接続エラー" in data["detail"]

@patch("src.routers.locations.get_db_connection")
def test_get_location_success(mock_get_db):
    """
    ロケーション詳細取得が正しいロケーション情報を返すことをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    mock_cur.fetchone.return_value = (
        "LOC-999", "Test Facility", "10F", "North Area", "Test Device"
    )
    
    response = client.get("/api/locations/LOC-999")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "LOC-999"
    assert data["facility_name"] == "Test Facility"
    assert data["floor"] == "10F"
    assert data["area_name"] == "North Area"
    assert data["equipment_name"] == "Test Device"

@patch("src.routers.locations.get_db_connection")
def test_get_location_not_found(mock_get_db):
    """
    ロケーションが存在しない場合に 404 エラーを返すことをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    mock_cur.fetchone.return_value = None
    
    response = client.get("/api/locations/LOC-MISSING")
    assert response.status_code == 404
    data = response.json()
    assert "見つかりません" in data["detail"]

@patch("src.routers.fuman._fetch_location_info")
def test_ask_clarifying_questions(mock_fetch_loc):
    """
    不満の生テキストから逆質問と選択肢を生成するエンドポイントをテストします。
    """
    mock_fetch_loc.return_value = {
        "facility_name": "HQ Main Office",
        "floor": "4F",
        "area_name": "Workplace Area A",
        "equipment_name": "Main Copier/Scanner"
    }
    
    payload = {
        "raw_text": "コピー機で印刷ができない",
        "location_id": "LOC-001"
    }
    
    response = client.post("/api/fuman/questions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "question" in data
    assert "options" in data
    assert len(data["options"]) == 4

@patch("src.routers.fuman.get_db_connection")
def test_submit_complaint_success(mock_get_db):
    """
    不満の最終投稿が正常に登録・保存されることをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    # DBに vector カラムタイプが存在する状態をモック
    mock_cur.execute.return_value = None
    
    payload = {
        "raw_text": "コピー機で印刷ができない",
        "location_id": "LOC-001",
        "user_id": "usr_test_123",
        "question": "コピー機・プリンターの不具合について、具体的な状態はどうなっていますか？",
        "selected_option": "用紙が内部で詰まっている（エラー表示あり）",
        "source_type": "FUMAPO"
    }
    
    response = client.post("/api/fuman/submit", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "id" in data
    assert "正常に完了しました" in data["message"]
    
    # データベースへの INSERT が実行されたことを検証
    assert mock_cur.execute.called

@patch("src.routers.fuman._fetch_location_info")
def test_ask_clarifying_questions_skipped(mock_fetch_loc):
    """
    不満テキストが十分に長い/詳細な場合に逆質問生成がスキップされることをテストします。
    """
    mock_fetch_loc.return_value = {
        "facility_name": "HQ Main Office",
        "floor": "4F",
        "area_name": "Workplace Area A",
        "equipment_name": "Main Copier/Scanner"
    }
    
    # 40文字以上の詳細なテキストを送信
    payload = {
        "raw_text": "本社4階のメイン複合機において、用紙をセットしたにもかかわらず用紙切れエラーが解消されず印刷が開始できません。原因を調査してください。",
        "location_id": "LOC-001"
    }
    
    response = client.post("/api/fuman/questions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["question"] is None
    assert data["options"] == []

@patch("src.routers.fuman.get_db_connection")
def test_submit_complaint_no_clarification(mock_get_db):
    """
    逆質問を伴わずに（question/selected_optionを省略して）不満が投稿できることをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    mock_cur.execute.return_value = None
    
    payload = {
        "raw_text": "エアコンの冷えが悪い気がする",
        "location_id": "LOC-004",
        "user_id": "usr_test_456",
        # question と selected_option は省略
        "source_type": "FUMAPO"
    }
    
    response = client.post("/api/fuman/submit", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "id" in data
    assert "正常に完了しました" in data["message"]
    assert mock_cur.execute.called
