from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
import psycopg

from src.main import app

client = TestClient(app)

def test_read_root():
    """
    Test that the root endpoint returns 200 OK and expected welcome message.
    """
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "Welcome to Fumapo API" in data["message"]
    assert "mock_mode" in data

@patch("src.main.get_db_connection")
def test_health_check_healthy(mock_get_db):
    """
    Test the health check endpoint returns 200 when database is available.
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
    Test the health check endpoint returns 500 when database connection fails.
    """
    mock_get_db.side_effect = Exception("Connection refused")
    
    response = client.get("/health")
    assert response.status_code == 500
    data = response.json()
    assert "Database connection failure" in data["detail"]

@patch("src.routers.locations.get_db_connection")
def test_get_location_success(mock_get_db):
    """
    Test location detail lookup returns matching location info.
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
    Test location detail lookup returns 404 when location is missing.
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    mock_cur.fetchone.return_value = None
    
    response = client.get("/api/locations/LOC-MISSING")
    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"]

@patch("src.routers.fuman._fetch_location_info")
def test_ask_clarifying_questions(mock_fetch_loc):
    """
    Test endpoint for generating clarifying question and options based on raw complaint text.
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
    Test final complaint submission saves raw text, answers, and location info correctly.
    """
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur
    mock_get_db.return_value.__enter__.return_value = mock_conn
    
    # Mock regtype query to return True (database has vector column type)
    mock_cur.execute.return_value = None
    
    payload = {
        "raw_text": "コピー機で印刷ができない",
        "location_id": "LOC-001",
        "user_id": "usr_test_123",
        "question": "What is the specific issue with the copier/printer?",
        "selected_option": "Paper is jammed inside the main tray or feeder",
        "source_type": "FUMAPO"
    }
    
    response = client.post("/api/fuman/submit", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "id" in data
    assert "registered and saved successfully" in data["message"]
    
    # Assert DB insert was attempted
    assert mock_cur.execute.called
