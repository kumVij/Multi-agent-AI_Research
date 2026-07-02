# tests/test_api/test_research.py
import pytest
from unittest.mock import patch

def test_run_research_auth_missing(test_client):
    """Test that missing API key blocks access with 403."""
    response = test_client.post("/api/v1/research", json={"topic": "Quantum computing"})
    assert response.status_code == 403
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "FORBIDDEN"

def test_run_research_auth_invalid(test_client):
    """Test that incorrect API key blocks access with 403."""
    headers = {"X-API-Key": "wrong_key"}
    response = test_client.post("/api/v1/research", json={"topic": "Quantum computing"}, headers=headers)
    assert response.status_code == 403
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "FORBIDDEN"

def test_run_research_success(test_client):
    """Test that a valid request successfully starts a research job."""
    headers = {"X-API-Key": "test_secret_key"}
    req_body = {
        "topic": "Superconductors",
        "language": "English",
        "user_id": "user123",
        "webhook_url": "https://api.test.com/webhook"
    }
    
    # We mock background tasks so it doesn't try to actually execute the crew
    with patch("fastapi.BackgroundTasks.add_task") as mock_add_task:
        response = test_client.post("/api/v1/research", json=req_body, headers=headers)
        assert response.status_code == 200
        payload = response.json()
        assert payload["success"] is True
        
        data = payload["data"]
        assert "job_id" in data
        assert data["status"] == "PENDING"
        
        mock_add_task.assert_called_once()

def test_run_research_validation_error_topic(test_client):
    """Test that invalid topic length yields 422 validation error."""
    headers = {"X-API-Key": "test_secret_key"}
    
    # Topic too short
    response = test_client.post("/api/v1/research", json={"topic": "A"}, headers=headers)
    assert response.status_code == 422
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "VALIDATION_ERROR"
    
    # Topic too long
    long_topic = "A" * 1000
    response = test_client.post("/api/v1/research", json={"topic": long_topic}, headers=headers)
    assert response.status_code == 422

def test_run_research_validation_error_language(test_client):
    """Test that invalid language format yields 422 validation error."""
    headers = {"X-API-Key": "test_secret_key"}
    response = test_client.post("/api/v1/research", json={"topic": "Quantum", "language": "English123"}, headers=headers)
    assert response.status_code == 422
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "VALIDATION_ERROR"

def test_get_research_status_not_found(test_client):
    """Test that querying a non-existent job returns 404."""
    response = test_client.get("/api/v1/research/status/non-existent-id")
    assert response.status_code == 404
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "NOT_FOUND"

def test_get_research_status_success(test_client):
    """Test retrieving status for a valid, created job."""
    headers = {"X-API-Key": "test_secret_key"}
    
    with patch("fastapi.BackgroundTasks.add_task"):
        # First, create a job
        res_post = test_client.post("/api/v1/research", json={"topic": "Fusion"}, headers=headers)
        job_id = res_post.json()["data"]["job_id"]
        
        # Query status
        response = test_client.get(f"/api/v1/research/status/{job_id}")
        assert response.status_code == 200
        payload = response.json()
        assert payload["success"] is True
        assert payload["data"]["job_id"] == job_id
        assert payload["data"]["topic"] == "Fusion"
        assert payload["data"]["status"] == "PENDING"
