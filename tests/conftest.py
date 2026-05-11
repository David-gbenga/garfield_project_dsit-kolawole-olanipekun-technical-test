"""Pytest fixtures and configuration."""

import pytest

from src.clients.sqlite_client import SQLiteClient
from src.workflows.simple_query import create_simple_workflow


@pytest.fixture
def athena_client():
    """Provide a SQLite client for testing."""
    return SQLiteClient()


@pytest.fixture
def simple_workflow(athena_client):
    """Provide a compiled simple query workflow."""
    return create_simple_workflow(athena_client)


@pytest.fixture
def sample_query_result():
    """Sample query result for testing."""
    return {
        "columns": ["customer_name", "total_revenue"],
        "rows": [
            ["Assembly Line Systems", 1245277.50],
            ["TechVision Corp", 1061342.58],
            ["Industrial Solutions", 1033438.63],
            ["Global Bank Group", 770632.15],
            ["CloudFirst Solutions", 534439.70],
        ],
    }


@pytest.fixture
def sample_questions():
    """Sample questions for testing."""
    return {
        "simple": [
            "What was the total revenue in Q1 2024?",
            "Who are the top 5 customers?",
            "Show me revenue by region",
        ],
        "complex": [
            "Compare Q1 revenue across all regions and identify which products drove growth",
            "Show me customers who spent more than the average in the last quarter",
            "What's the conversion rate for our top 3 products?",
        ],
    }
