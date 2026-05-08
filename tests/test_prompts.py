"""Tests for prompt templates."""

from src.prompts.templates import generate_sql_prompt, format_answer_prompt


def test_generate_sql_total_revenue():
    """Test SQL generation for total revenue question."""
    sql = generate_sql_prompt("What was the total revenue in Q1 2024?")

    assert "SUM(revenue)" in sql
    assert "Q1-2024" in sql or "Q1 2024" in sql


def test_generate_sql_top_customers():
    """Test SQL generation for top customers question."""
    sql = generate_sql_prompt("Who are the top 5 customers?")

    assert "customer_name" in sql
    assert "LIMIT 5" in sql
    assert "ORDER BY" in sql


def test_generate_sql_revenue_by_region():
    """Test SQL generation for revenue by region question."""
    sql = generate_sql_prompt("Show me revenue by region")

    assert "region" in sql.lower()
    assert "revenue" in sql.lower()
    assert "GROUP BY" in sql


def test_format_answer_total_revenue():
    """Test answer formatting for total revenue."""
    results = {
        "columns": ["total_revenue"],
        "rows": [[2300000]]
    }

    answer = format_answer_prompt("What was the total revenue?", results)

    assert "$2,300,000" in answer or "2300000" in answer


def test_format_answer_top_customers():
    """Test answer formatting for top customers."""
    results = {
        "columns": ["customer_name", "total_revenue"],
        "rows": [
            ["Acme Corp", 450000],
            ["TechStart Inc", 380000],
        ]
    }

    answer = format_answer_prompt("Who are the top customers?", results)

    assert "Acme Corp" in answer
    assert "TechStart Inc" in answer


def test_format_answer_empty_results():
    """Test answer formatting with no results."""
    results = {
        "columns": ["col1"],
        "rows": []
    }

    answer = format_answer_prompt("Test question?", results)

    assert "couldn't find" in answer.lower() or "no data" in answer.lower()


def test_format_answer_with_comparison():
    """Test answer formatting for comparison data."""
    results = {
        "columns": ["region", "q1_2023_revenue", "q1_2024_revenue"],
        "rows": [
            ["North", 1000000, 1200000],
            ["South", 800000, 850000],
        ]
    }

    answer = format_answer_prompt("Compare revenue across regions", results)

    assert "North" in answer
    assert "South" in answer
    assert "growth" in answer.lower() or "vs" in answer.lower()
