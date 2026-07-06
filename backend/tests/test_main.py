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
    mock_cur.fetchall.return_value = []  # 類似投稿なし
    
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
    mock_cur.fetchall.return_value = []  # 類似投稿なし
    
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

# --- Dashboard & Analytics API Tests ---

@patch("src.routers.dashboard.get_db_connection")
def test_get_common_issues(mock_get_db):
    """
    共通課題一覧の取得APIをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    # モックデータ：(id, title, priority_score, symptoms_summary, root_cause_analysis, suggested_actions, status, leader_user_id, leader_name, updated_at)
    import datetime
    mock_cur.fetchall.return_value = [
        (
            "issue-1", "複合機の頻繁な紙詰まり", 5, "4F複合機で紙が詰まり印刷が停止する", 
            {"why1": "ローラー老朽化"}, ["ローラーの清掃"], "OPEN", None, None, 
            datetime.datetime.now()
        )
    ]
    
    response = client.get("/api/dashboard/issues")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "issue-1"
    assert data[0]["title"] == "複合機の頻繁な紙詰まり"

@patch("src.routers.dashboard.get_db_connection")
def test_get_common_issue_detail(mock_get_db):
    """
    共通課題詳細の取得APIをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    import datetime
    # 1. 共通課題サマリー
    mock_cur.fetchone.return_value = (
        "issue-1", "複合機の頻繁な紙詰まり", 5, "4F複合機で紙が詰まる", 
        {"why1": "ローラーの汚れ"}, ["ローラー清掃"], "OPEN", None, None, 
        datetime.datetime.now()
    )
    
    # 2. 紐づく不満リスト, 3. 解決アイデアリスト
    # fetchall() が複数回呼ばれるため、side_effect を使って異なる結果を返す
    mock_cur.fetchall.side_effect = [
        # 不満リスト
        [
            ("fuman-1", "worker-1", "LOC-001", "FUMAPO", "コピー機で紙が詰まった", 
             {"question": "状態は？", "answer": "紙詰まり"}, "CLUSTERED", "コピー業務", 
             datetime.datetime.now(), "本社", "4F", "ワークスペース", "複合機", None, None)
        ],
        # アイデアリスト
        [
            ("idea-1", "issue-1", "清掃キットの常備", "総務部", None, None, "PROPOSED", datetime.datetime.now())
        ]
    ]
    
    response = client.get("/api/dashboard/issues/issue-1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "issue-1"
    assert len(data["fuman_submissions"]) == 1
    assert len(data["ideas"]) == 1
    assert data["ideas"][0]["idea_text"] == "清掃キットの常備"

@patch("src.routers.dashboard.get_db_connection")
def test_propose_resolution_idea(mock_get_db):
    """
    解決アイデア提案の登録APIをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    # 共通課題の存在確認でレコードが見つかるように設定
    mock_cur.fetchone.side_effect = [
        ("issue-1",), # 存在確認
        ("idea-1", "issue-1", "自動補充システムの導入", "開発部", None, None, "PROPOSED", datetime.datetime.now()) # INSERT結果
    ]
    
    payload = {
        "idea_text": "自動補充システムの導入",
        "proposer_name": "開発部"
    }
    
    response = client.post("/api/dashboard/issues/issue-1/ideas", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["idea_text"] == "自動補充システムの導入"
    assert data["status"] == "PROPOSED"

@patch("src.routers.dashboard.get_db_connection")
def test_get_map_points(mock_get_db):
    """
    地図用集約データの取得APIをテストします。
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    # ロケーションごとの集計
    mock_cur.fetchall.side_effect = [
        # ロケーション集計結果
        [
            ("LOC-001", "HQ Main Office", "4F", "Workplace Area A", "Main Copier/Scanner", 35.6812, 139.7671, 1, 2)
        ],
        # そのロケーションに紐づく共通課題リスト
        [
            ("issue-1", "複合機の頻繁な紙詰まり", "OPEN")
        ]
    ]
    
    response = client.get("/api/dashboard/map-points")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["location_id"] == "LOC-001"
    assert data[0]["issue_count"] == 1
    assert data[0]["complaint_count"] == 2
    assert len(data[0]["issues"]) == 1
    assert data[0]["issues"][0]["title"] == "複合機の頻繁な紙詰まり"
