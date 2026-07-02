# tests/test_api/test_health.py
import pytest

def test_health_endpoint(test_client):
    """Test that the health endpoint returns 200 and structured health details."""
    response = test_client.get("/api/v1/health")
    assert response.status_code == 200
    
    payload = response.json()
    assert payload["success"] is True
    assert "data" in payload
    assert "request_id" in payload
    assert "timestamp" in payload
    
    data = payload["data"]
    assert "status" in data
    assert "version" in data
    assert "checks" in data
    assert "uptime_seconds" in data
    
    checks = data["checks"]
    assert "redis" in checks
    assert "database" in checks
    assert "chromadb" in checks
    assert "groq_api" in checks
