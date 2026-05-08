"""Tests for simple query workflow."""

import pytest
from src.workflows.state import QueryState


def test_simple_query_total_revenue(simple_workflow):
    """Test simple question about total revenue."""
    result = simple_workflow.invoke({
        "question": "What was the total revenue in Q1 2024?"
    })

    assert "sql_query" in result
    assert "results" in result
    assert "answer" in result
    assert "Q1-2024" in result["sql_query"] or "Q1 2024" in result["sql_query"]
    # Updated to match new seed data (~$2.87M in Q1 2024)
    assert "$2," in result["answer"] or "2," in result["answer"]


def test_simple_query_top_customers(simple_workflow):
    """Test simple question about top customers."""
    result = simple_workflow.invoke({
        "question": "Who are the top 5 customers?"
    })

    assert "sql_query" in result
    assert "results" in result
    assert "answer" in result
    assert "LIMIT 5" in result["sql_query"]
    # Updated to match new seed data (Assembly Line Systems, TechVision Corp, or Global Bank Group should be in top 5)
    assert any(customer in result["answer"] for customer in ["Assembly Line Systems", "TechVision Corp", "Global Bank Group"])


def test_simple_query_revenue_by_region(simple_workflow):
    """Test simple question about revenue by region."""
    result = simple_workflow.invoke({
        "question": "Show me revenue by region"
    })

    assert "sql_query" in result
    assert "region" in result["sql_query"].lower()
    assert "results" in result
    assert len(result["results"]["rows"]) > 0


def test_complex_query_not_supported(simple_workflow):
    """Test that complex queries don't work yet (expected limitation).

    This documents current behavior. After implementing multi-turn planning,
    this should be updated to test proper decomposition.
    """
    result = simple_workflow.invoke({
        "question": "Compare Q1 revenue across all regions and identify which products drove growth"
    })

    # Should not crash, but won't fully answer the question
    assert "sql_query" in result
    assert "answer" in result
    # The answer will be incomplete/incorrect, but the workflow shouldn't crash


def test_workflow_state_accumulation(simple_workflow):
    """Test that state accumulates correctly through nodes."""
    result = simple_workflow.invoke({
        "question": "What was the total revenue?"
    })

    # All fields should be present
    assert "question" in result
    assert "sql_query" in result
    assert "results" in result
    assert "answer" in result


def test_workflow_handles_empty_results(athena_client):
    """Test workflow handles queries with no results gracefully."""
    from src.workflows.simple_query import SimpleQueryWorkflow

    workflow = SimpleQueryWorkflow(athena_client)

    # Simulate empty results
    state = {
        "question": "Test question",
        "results": {"columns": [], "rows": []}
    }

    result = workflow.generate_answer_node(state)

    assert "answer" in result
    assert "couldn't find any data" in result["answer"].lower()
