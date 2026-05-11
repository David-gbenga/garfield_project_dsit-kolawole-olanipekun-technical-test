"""Tests for Athena client."""

import pytest

from src.clients.base import QueryResult
from src.clients.sqlite_client import SQLiteClient


def test_athena_client_total_revenue():
    """Test querying total revenue."""
    client = SQLiteClient()

    result = client.execute(
        "SELECT SUM(revenue) as total_revenue FROM sales WHERE quarter = 'Q1-2024'"
    )

    assert isinstance(result, QueryResult)
    assert result.columns == ["total_revenue"]
    # Updated to match new seed data (~$2.87M)
    assert len(result.rows) == 1
    assert result.rows[0][0] > 2800000  # Should be around 2.87M


def test_athena_client_top_customers():
    """Test querying top customers."""
    client = SQLiteClient()

    result = client.execute(
        "SELECT customer_name, SUM(revenue) as total FROM sales "
        "GROUP BY customer_name ORDER BY total DESC LIMIT 5"
    )

    assert isinstance(result, QueryResult)
    assert result.columns == ["customer_name", "total"]
    assert len(result.rows) == 5
    # Updated to match new seed data (Assembly Line Systems, TechVision Corp, or Industrial Solutions should be top)
    top_customer_names = [row[0] for row in result.rows]
    assert any(
        customer in top_customer_names
        for customer in ["Assembly Line Systems", "TechVision Corp", "Industrial Solutions"]
    )


def test_athena_client_revenue_by_region():
    """Test querying revenue by region."""
    client = SQLiteClient()

    result = client.execute("SELECT region, SUM(revenue) FROM sales GROUP BY region")

    assert isinstance(result, QueryResult)
    assert "region" in result.columns
    assert len(result.rows) > 0


def test_athena_client_fallback():
    """Test error handling for invalid queries."""
    from src.utils.exceptions import QueryExecutionError

    client = SQLiteClient()

    # Should raise QueryExecutionError for non-existent table
    with pytest.raises(QueryExecutionError) as exc_info:
        client.execute("SELECT * FROM unknown_table")

    assert "SQLite error" in str(exc_info.value)
    assert not exc_info.value.retriable  # Non-retriable error


def test_athena_client_validate_query():
    """Test query validation."""
    client = SQLiteClient()

    # Valid queries
    assert client.validate_query("SELECT * FROM sales")
    assert client.validate_query(
        "SELECT customer_name FROM customers WHERE customer_id = 'CUST001'"
    )

    # Invalid queries
    assert not client.validate_query("DELETE FROM sales")  # No SELECT
    assert not client.validate_query("DROP TABLE customers")  # No SELECT/FROM


def test_query_result_to_dict():
    """Test QueryResult to_dict conversion."""
    result = QueryResult(columns=["col1", "col2"], rows=[[1, 2], [3, 4]])

    result_dict = result.to_dict()

    assert result_dict["columns"] == ["col1", "col2"]
    assert result_dict["rows"] == [[1, 2], [3, 4]]
