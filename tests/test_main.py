from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_read_root():
    """
    Test that the root endpoint returns 200 OK and expected welcome message.
    """
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to Fumapo API"}

def test_health_check_response():
    """
    Test the structure of the health check endpoint response.
    It can return 200 or 500 depending on database availability.
    """
    response = client.get("/health")
    assert response.status_code in (200, 500)
    
    if response.status_code == 200:
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"
    else:
        data = response.json()
        assert "detail" in data
        assert "Database connection failure" in data["detail"]
