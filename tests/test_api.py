"""Tests for FastAPI application."""

import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Garfield"
    assert data["status"] == "healthy"
    assert "environment" in data


def test_chat_endpoint_simple_question():
    """Test chat endpoint with simple question."""
    response = client.post(
        "/chat",
        json={"question": "What was the total revenue in Q1 2024?"}
    )

    assert response.status_code == 200
    data = response.json()

    assert "answer" in data
    assert "sql_query" in data
    assert "execution_time_ms" in data
    assert isinstance(data["execution_time_ms"], int)
    assert data["execution_time_ms"] > 0


def test_chat_endpoint_empty_question():
    """Test chat endpoint with empty question."""
    response = client.post(
        "/chat",
        json={"question": ""}
    )

    assert response.status_code == 422  # Validation error


def test_chat_endpoint_missing_question():
    """Test chat endpoint without question field."""
    response = client.post(
        "/chat",
        json={}
    )

    assert response.status_code == 422  # Validation error


def test_chat_endpoint_returns_metadata():
    """Test that chat endpoint returns proper response structure."""
    response = client.post(
        "/chat",
        json={"question": "Test question"}
    )

    assert response.status_code == 200
    data = response.json()

    # Check response schema
    assert isinstance(data["answer"], str)
    assert data["sql_query"] is None or isinstance(data["sql_query"], str)
    assert isinstance(data["execution_time_ms"], int)


def test_openapi_docs():
    """Test that OpenAPI docs are accessible."""
    response = client.get("/docs")
    assert response.status_code == 200

    response = client.get("/redoc")
    assert response.status_code == 200
